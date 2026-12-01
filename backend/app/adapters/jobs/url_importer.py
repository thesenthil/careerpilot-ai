"""SSRF-hardened job posting URL fetcher and clean HTML/JSON-LD extractor."""

from __future__ import annotations

import ipaddress
import json
import socket
from dataclasses import dataclass
from urllib.parse import urljoin, urlparse

import httpx
from lxml import html as lxml_html

from app.adapters.documents.parser import detect_injection_signals, sanitize_untrusted_text

_BLOCKED_HOSTNAMES = {
    "localhost",
    "localhost.localdomain",
    "metadata.google.internal",
    "metadata",
    "169.254.169.254",
}

_MAX_URL_BYTES = 1_500_000


class UnsafeURLError(ValueError):
    """Raised when a supplied job URL violates SSRF or transport safety rules."""


@dataclass(frozen=True)
class ImportedJobPage:
    """Extracted untrusted fields from a public job posting web page."""

    final_url: str
    title: str
    company: str
    location: str
    description: str
    injection_flagged: bool


def _is_forbidden_ip(ip_str: str) -> bool:
    ip = ipaddress.ip_address(ip_str)
    return (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    )


def validate_safe_public_url(raw_url: str) -> str:
    """Validate HTTP(S) URL and reject private/loopback/link-local DNS targets (anti-SSRF)."""
    trimmed = raw_url.strip()
    if not trimmed or len(trimmed) > 500:
        raise UnsafeURLError("Job URL must be between 1 and 500 characters.")

    parsed = urlparse(trimmed)
    if parsed.scheme not in ("http", "https"):
        raise UnsafeURLError("Only http:// and https:// URLs are permitted.")
    if not parsed.hostname:
        raise UnsafeURLError("Job URL must contain a valid hostname.")
    if parsed.username or parsed.password:
        raise UnsafeURLError("Embedded credentials in URLs are not allowed.")

    host = parsed.hostname.lower().rstrip(".")
    if host in _BLOCKED_HOSTNAMES or host.endswith((".local", ".internal", ".localhost")):
        raise UnsafeURLError("Internal or local network hostnames are blocked.")

    parsed_ip: ipaddress.IPv4Address | ipaddress.IPv6Address | None = None
    try:
        parsed_ip = ipaddress.ip_address(host)
    except ValueError:
        parsed_ip = None

    if parsed_ip is not None and _is_forbidden_ip(str(parsed_ip)):
        raise UnsafeURLError("Private, loopback, or metadata IP addresses are blocked.")

    try:
        target_port = parsed.port or (443 if parsed.scheme == "https" else 80)
        addr_infos = socket.getaddrinfo(host, target_port)
    except socket.gaierror as exc:
        raise UnsafeURLError(f"Could not resolve hostname '{host}'.") from exc

    if not addr_infos:
        raise UnsafeURLError(f"No network addresses resolved for '{host}'.")

    for info in addr_infos:
        sock_addr = info[4][0]
        if _is_forbidden_ip(str(sock_addr)):
            raise UnsafeURLError("Resolved host address is private, loopback, or link-local.")

    return trimmed


def _extract_jsonld_job(tree: lxml_html.HtmlElement) -> dict[str, str]:
    for script in tree.xpath("//script[@type='application/ld+json']"):
        raw = (script.text or "").strip()
        if not raw:
            continue
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            continue
        candidates = data if isinstance(data, list) else [data]
        for obj in candidates:
            if not isinstance(obj, dict):
                continue
            graph = obj.get("@graph")
            if isinstance(graph, list):
                candidates.extend([g for g in graph if isinstance(g, dict)])
            if obj.get("@type") == "JobPosting":
                org = obj.get("hiringOrganization")
                company = str(org.get("name", "")) if isinstance(org, dict) else ""
                loc_obj = obj.get("jobLocation")
                location = ""
                if isinstance(loc_obj, dict):
                    addr = loc_obj.get("address")
                    if isinstance(addr, dict):
                        parts = [
                            str(addr.get("addressLocality", "")),
                            str(addr.get("addressRegion", "")),
                            str(addr.get("addressCountry", "")),
                        ]
                        location = ", ".join(p for p in parts if p)
                desc_html = str(obj.get("description", ""))
                desc_txt = (
                    lxml_html.fromstring(desc_html).text_content()
                    if "<" in desc_html
                    else desc_html
                )
                return {
                    "title": str(obj.get("title", "")).strip(),
                    "company": company.strip(),
                    "location": location.strip(),
                    "description": desc_txt.strip(),
                }
    return {}


def parse_job_html(html_text: str, *, source_url: str) -> ImportedJobPage:
    """Extract job metadata & text from fetched HTML while defending against injection."""
    tree = lxml_html.fromstring(html_text or "<html></html>")
    for bad in tree.xpath("//script[not(@type='application/ld+json')]|//style|//noscript"):
        parent = bad.getparent()
        if parent is not None:
            parent.remove(bad)

    jsonld = _extract_jsonld_job(tree)
    title = jsonld.get("title", "")
    if not title:
        h1_nodes = tree.xpath("//h1")
        if h1_nodes:
            title = " ".join(str(h1_nodes[0].text_content()).split())[:200]
        else:
            title_nodes = tree.xpath("//title")
            if title_nodes:
                title = " ".join(str(title_nodes[0].text_content()).split())[:200]

    company = jsonld.get("company", "") or (urlparse(source_url).hostname or "")
    location = jsonld.get("location", "")
    raw_desc = jsonld.get("description", "")
    if not raw_desc:
        body_nodes = tree.xpath("//main|//article|//body")
        node = body_nodes[0] if body_nodes else tree
        lines = [" ".join(line.split()) for line in str(node.text_content()).splitlines()]
        raw_desc = "\n".join(line for line in lines if line)

    cleaned_desc = sanitize_untrusted_text(raw_desc)
    flagged = bool(detect_injection_signals(cleaned_desc))
    return ImportedJobPage(
        final_url=source_url,
        title=(title or "Imported Job Posting")[:220],
        company=company[:160],
        location=location[:160],
        description=cleaned_desc[:20_000],
        injection_flagged=flagged,
    )


async def fetch_and_extract_job_url(
    url: str,
    *,
    client: httpx.AsyncClient | None = None,
) -> ImportedJobPage:
    """Safely fetch a public job URL with SSRF DNS checks and manual redirect validation."""
    current = validate_safe_public_url(url)
    owns_client = client is None
    http = client or httpx.AsyncClient(
        timeout=10.0,
        headers={"User-Agent": "CareerPilot-AI-JobImporter/1.0"},
        follow_redirects=False,
    )
    try:
        resp: httpx.Response | None = None
        for _ in range(3):
            resp = await http.get(current)
            if resp.status_code in (301, 302, 303, 307, 308):
                loc = resp.headers.get("location", "")
                if not loc:
                    break
                current = validate_safe_public_url(urljoin(current, loc))
                continue
            break

        if resp is None or resp.status_code >= 400:
            code = resp.status_code if resp is not None else "no response"
            raise UnsafeURLError(f"Target job URL returned HTTP {code}.")
        content_type = resp.headers.get("content-type", "").lower()
        if content_type and not any(
            ct in content_type for ct in ("text/html", "application/json", "text/plain", "xhtml")
        ):
            raise UnsafeURLError(f"Unsupported content-type: {content_type[:60]}")
        if len(resp.content) > _MAX_URL_BYTES:
            raise UnsafeURLError("Target web page exceeds 1.5 MB safety limit.")

        if "application/json" in content_type:
            cleaned = sanitize_untrusted_text(resp.text)
            flagged = bool(detect_injection_signals(cleaned))
            return ImportedJobPage(
                final_url=current,
                title="Imported JSON Posting",
                company=urlparse(current).hostname or "",
                location="",
                description=cleaned[:20_000],
                injection_flagged=flagged,
            )
        return parse_job_html(resp.text, source_url=current)
    except httpx.HTTPError as exc:
        raise UnsafeURLError(f"Network error fetching job URL: {type(exc).__name__}") from exc
    finally:
        if owns_client:
            await http.aclose()
