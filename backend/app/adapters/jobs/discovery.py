"""Modular public job board adapters (Remotive, Arbeitnow, Greenhouse, Lever) with caching."""

from __future__ import annotations

import asyncio
import json
import time
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Protocol

import httpx
import redis.asyncio as aioredis
from lxml import html as lxml_html

from app.adapters.documents.parser import sanitize_untrusted_text
from app.modules.jobs.decoder import compute_job_dedupe_hash, infer_job_classification

# Verified active public engineering boards via Greenhouse v1 / Lever v0 (editable by user).
DEFAULT_GREENHOUSE_BOARDS: tuple[str, ...] = ("stripe", "databricks", "cloudflare", "gitlab")
DEFAULT_LEVER_SITES: tuple[str, ...] = ("spotify", "palantir")

# Module-level public-feed TTL cache (contains zero private user data).
_MEMORY_JOB_CACHE: dict[str, tuple[float, list[dict[str, Any]]]] = {}


@dataclass(frozen=True)
class DiscoveredJobDTO:
    """Normalized public job vacancy returned by any discovery adapter."""

    source: str
    source_attribution: str
    external_id: str
    dedupe_hash: str
    title: str
    company: str
    location: str
    work_mode: str
    employment_type: str
    experience_level: str
    is_india_friendly: bool
    is_fresher_friendly: bool
    description: str
    apply_url: str
    source_url: str
    posted_at: datetime | None
    freshness_label: str
    tags: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class ProviderFetchStatus:
    provider: str
    status: str  # "ok" | "cached" | "unavailable"
    count: int
    detail: str = ""


class JobDiscoveryAdapter(Protocol):
    name: str

    async def fetch_jobs(
        self, *, query: str, client: httpx.AsyncClient
    ) -> tuple[list[DiscoveredJobDTO], ProviderFetchStatus]: ...


def _strip_html(raw: str) -> str:
    if not raw:
        return ""
    if "<" not in raw:
        return sanitize_untrusted_text(raw)[:15_000]
    try:
        node = lxml_html.fromstring(raw)
        lines = [" ".join(line.split()) for line in str(node.text_content()).splitlines()]
        return sanitize_untrusted_text("\n".join(line for line in lines if line))[:15_000]
    except Exception:
        return sanitize_untrusted_text(raw)[:15_000]


def _parse_iso_dt(value: Any) -> datetime | None:
    if not value:
        return None
    if isinstance(value, (int, float)):
        ts = float(value) / 1000.0 if value > 10_000_000_000 else float(value)
        return datetime.fromtimestamp(ts, tz=UTC)
    text = str(value).strip()
    if not text:
        return None
    try:
        dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=UTC)
    except ValueError:
        return None


def compute_freshness_label(posted_at: datetime | None, *, from_cache: bool = False) -> str:
    base = "Live feed"
    if posted_at is not None:
        days = max(0, (datetime.now(UTC) - posted_at).days)
        if days == 0:
            base = "Posted today"
        elif days == 1:
            base = "1d ago"
        elif days <= 30:
            base = f"{days}d ago"
        else:
            base = f"{days // 30}mo ago"
    return f"{base} · cached" if from_cache else base


def _build_dto(
    *,
    source: str,
    attribution: str,
    external_id: str,
    title: str,
    company: str,
    location: str,
    description: str,
    apply_url: str,
    source_url: str,
    posted_at: datetime | None,
    employment_type: str = "full_time",
    work_mode: str = "unknown",
    tags: list[str] | None = None,
) -> DiscoveredJobDTO:
    india_ok, fresher_ok, det_mode, det_type, exp_level = infer_job_classification(
        title=title,
        location=location,
        description=description,
        employment_type=employment_type,
        work_mode=work_mode,
    )
    return DiscoveredJobDTO(
        source=source,
        source_attribution=attribution,
        external_id=external_id[:240],
        dedupe_hash=compute_job_dedupe_hash(
            title=title, company=company, location=location, external_id=external_id
        ),
        title=title[:240],
        company=company[:180],
        location=location[:180],
        work_mode=det_mode,
        employment_type=det_type,
        experience_level=exp_level,
        is_india_friendly=india_ok,
        is_fresher_friendly=fresher_ok,
        description=description[:18_000],
        apply_url=apply_url[:500],
        source_url=source_url[:500],
        posted_at=posted_at,
        freshness_label=compute_freshness_label(posted_at),
        tags=list(tags or [])[:12],
    )


async def _cache_get(redis_url: str, key: str) -> list[dict[str, Any]] | None:
    if redis_url and not redis_url.startswith("memory://"):
        try:
            r = aioredis.from_url(redis_url, socket_connect_timeout=0.5, socket_timeout=0.5)
            try:
                raw = await r.get(key)
                if raw:
                    loaded = json.loads(raw)
                    if isinstance(loaded, list):
                        return loaded
            finally:
                await r.aclose()
        except Exception:
            pass
    entry = _MEMORY_JOB_CACHE.get(key)
    if entry and entry[0] > time.monotonic():
        return entry[1]
    return None


async def _cache_set(redis_url: str, key: str, items: list[dict[str, Any]], ttl_sec: int) -> None:
    _MEMORY_JOB_CACHE[key] = (time.monotonic() + ttl_sec, items)
    if redis_url and not redis_url.startswith("memory://"):
        try:
            r = aioredis.from_url(redis_url, socket_connect_timeout=0.5, socket_timeout=0.5)
            try:
                await r.set(key, json.dumps(items), ex=ttl_sec)
            finally:
                await r.aclose()
        except Exception:
            pass


async def _cache_dtos(redis_url: str, key: str, dtos: list[DiscoveredJobDTO], ttl: int) -> None:
    await _cache_set(redis_url, key, [_dto_to_cache_dict(x) for x in dtos], ttl)


def _dto_to_cache_dict(dto: DiscoveredJobDTO) -> dict[str, Any]:
    return {
        "source": dto.source,
        "source_attribution": dto.source_attribution,
        "external_id": dto.external_id,
        "dedupe_hash": dto.dedupe_hash,
        "title": dto.title,
        "company": dto.company,
        "location": dto.location,
        "work_mode": dto.work_mode,
        "employment_type": dto.employment_type,
        "experience_level": dto.experience_level,
        "is_india_friendly": dto.is_india_friendly,
        "is_fresher_friendly": dto.is_fresher_friendly,
        "description": dto.description,
        "apply_url": dto.apply_url,
        "source_url": dto.source_url,
        "posted_at": dto.posted_at.isoformat() if dto.posted_at else None,
        "tags": dto.tags,
    }


def _dto_from_cache_dict(d: dict[str, Any]) -> DiscoveredJobDTO:
    posted = _parse_iso_dt(d.get("posted_at"))
    return DiscoveredJobDTO(
        source=str(d["source"]),
        source_attribution=str(d["source_attribution"]),
        external_id=str(d["external_id"]),
        dedupe_hash=str(d["dedupe_hash"]),
        title=str(d["title"]),
        company=str(d["company"]),
        location=str(d["location"]),
        work_mode=str(d["work_mode"]),
        employment_type=str(d["employment_type"]),
        experience_level=str(d["experience_level"]),
        is_india_friendly=bool(d["is_india_friendly"]),
        is_fresher_friendly=bool(d["is_fresher_friendly"]),
        description=str(d["description"]),
        apply_url=str(d["apply_url"]),
        source_url=str(d["source_url"]),
        posted_at=posted,
        freshness_label=compute_freshness_label(posted, from_cache=True),
        tags=[str(t) for t in d.get("tags", [])],
    )


class RemotiveAdapter:
    """Remotive Public Remote Jobs API adapter (cached per ToS, with backlink attribution)."""

    name = "remotive"

    def __init__(self, *, redis_url: str = "") -> None:
        self._redis_url = redis_url

    async def fetch_jobs(
        self, *, query: str, client: httpx.AsyncClient
    ) -> tuple[list[DiscoveredJobDTO], ProviderFetchStatus]:
        cache_key = f"cp:jobs:remotive:{query.strip().lower()[:40]}"
        cached = await _cache_get(self._redis_url, cache_key)
        if cached is not None:
            cached_dtos = [_dto_from_cache_dict(item) for item in cached]
            return cached_dtos, ProviderFetchStatus(
                provider=self.name,
                status="cached",
                count=len(cached_dtos),
                detail="Served from cache",
            )

        params = {"search": query.strip()} if query.strip() else {"category": "software-dev"}
        try:
            resp = await client.get("https://remotive.com/api/remote-jobs", params=params)
            resp.raise_for_status()
            payload = resp.json()
            raw_jobs = payload.get("jobs", [])[:35]
            dtos: list[DiscoveredJobDTO] = []
            for j in raw_jobs:
                title = str(j.get("title", "")).strip()
                if not title:
                    continue
                url = str(j.get("url", "")).strip()
                dtos.append(
                    _build_dto(
                        source="remotive",
                        attribution="Remotive (remotive.com)",
                        external_id=str(j.get("id", url)),
                        title=title,
                        company=str(j.get("company_name", "")).strip(),
                        location=str(j.get("candidate_required_location", "Remote")).strip(),
                        description=_strip_html(str(j.get("description", ""))),
                        apply_url=url,
                        source_url=url,
                        posted_at=_parse_iso_dt(j.get("publication_date")),
                        employment_type=str(j.get("job_type", "full_time") or "full_time"),
                        work_mode="remote",
                        tags=[str(t) for t in (j.get("tags") or [])],
                    )
                )
            await _cache_dtos(self._redis_url, cache_key, dtos, 3600)
            return dtos, ProviderFetchStatus(provider=self.name, status="ok", count=len(dtos))
        except Exception as exc:
            return [], ProviderFetchStatus(
                provider=self.name, status="unavailable", count=0, detail=type(exc).__name__
            )


class ArbeitnowAdapter:
    """Arbeitnow free public job-board JSON API adapter."""

    name = "arbeitnow"

    def __init__(self, *, redis_url: str = "") -> None:
        self._redis_url = redis_url

    async def fetch_jobs(
        self, *, query: str, client: httpx.AsyncClient
    ) -> tuple[list[DiscoveredJobDTO], ProviderFetchStatus]:
        del query
        cache_key = "cp:jobs:arbeitnow:latest"
        cached = await _cache_get(self._redis_url, cache_key)
        if cached is not None:
            cached_dtos = [_dto_from_cache_dict(item) for item in cached]
            return cached_dtos, ProviderFetchStatus(
                provider=self.name,
                status="cached",
                count=len(cached_dtos),
                detail="Served from cache",
            )
        try:
            resp = await client.get("https://www.arbeitnow.com/api/job-board-api")
            resp.raise_for_status()
            raw_jobs = resp.json().get("data", [])[:35]
            dtos: list[DiscoveredJobDTO] = []
            for j in raw_jobs:
                title = str(j.get("title", "")).strip()
                if not title:
                    continue
                url = str(j.get("url", "")).strip()
                remote = bool(j.get("remote", False))
                dtos.append(
                    _build_dto(
                        source="arbeitnow",
                        attribution="Arbeitnow (arbeitnow.com)",
                        external_id=str(j.get("slug", url)),
                        title=title,
                        company=str(j.get("company_name", "")).strip(),
                        location=str(j.get("location", "Remote" if remote else "")).strip(),
                        description=_strip_html(str(j.get("description", ""))),
                        apply_url=url,
                        source_url=url,
                        posted_at=_parse_iso_dt(j.get("created_at")),
                        work_mode="remote" if remote else "unknown",
                        tags=[str(t) for t in (j.get("tags") or [])],
                    )
                )
            await _cache_dtos(self._redis_url, cache_key, dtos, 1800)
            return dtos, ProviderFetchStatus(provider=self.name, status="ok", count=len(dtos))
        except Exception as exc:
            return [], ProviderFetchStatus(
                provider=self.name, status="unavailable", count=0, detail=type(exc).__name__
            )


class GreenhouseBoardAdapter:
    """Greenhouse Public Job Board API v1 adapter (unauthenticated published boards)."""

    def __init__(self, *, board_token: str, redis_url: str = "") -> None:
        self._token = board_token.strip().lower()
        self.name = f"greenhouse:{self._token}"
        self._redis_url = redis_url

    async def fetch_jobs(
        self, *, query: str, client: httpx.AsyncClient
    ) -> tuple[list[DiscoveredJobDTO], ProviderFetchStatus]:
        del query
        cache_key = f"cp:jobs:gh:{self._token}"
        cached = await _cache_get(self._redis_url, cache_key)
        if cached is not None:
            cached_dtos = [_dto_from_cache_dict(item) for item in cached]
            return cached_dtos, ProviderFetchStatus(
                provider=self.name,
                status="cached",
                count=len(cached_dtos),
                detail="Served from cache",
            )
        url = f"https://boards-api.greenhouse.io/v1/boards/{self._token}/jobs?content=true"
        try:
            resp = await client.get(url)
            resp.raise_for_status()
            raw_jobs = resp.json().get("jobs", [])[:40]
            dtos: list[DiscoveredJobDTO] = []
            for j in raw_jobs:
                title = str(j.get("title", "")).strip()
                if not title:
                    continue
                loc_obj = j.get("location") or {}
                location = str(loc_obj.get("name", "")) if isinstance(loc_obj, dict) else ""
                abs_url = str(j.get("absolute_url", "")).strip()
                dtos.append(
                    _build_dto(
                        source="greenhouse",
                        attribution=f"Greenhouse ({self._token})",
                        external_id=str(j.get("id", abs_url)),
                        title=title,
                        company=self._token.replace("-", " ").title(),
                        location=location,
                        description=_strip_html(str(j.get("content", ""))),
                        apply_url=abs_url,
                        source_url=abs_url,
                        posted_at=_parse_iso_dt(j.get("updated_at")),
                    )
                )
            await _cache_dtos(self._redis_url, cache_key, dtos, 1800)
            return dtos, ProviderFetchStatus(provider=self.name, status="ok", count=len(dtos))
        except Exception as exc:
            return [], ProviderFetchStatus(
                provider=self.name, status="unavailable", count=0, detail=type(exc).__name__
            )


class LeverBoardAdapter:
    """Lever Public Postings API v0 adapter (?mode=json)."""

    def __init__(self, *, site: str, redis_url: str = "") -> None:
        self._site = site.strip().lower()
        self.name = f"lever:{self._site}"
        self._redis_url = redis_url

    async def fetch_jobs(
        self, *, query: str, client: httpx.AsyncClient
    ) -> tuple[list[DiscoveredJobDTO], ProviderFetchStatus]:
        del query
        cache_key = f"cp:jobs:lever:{self._site}"
        cached = await _cache_get(self._redis_url, cache_key)
        if cached is not None:
            cached_dtos = [_dto_from_cache_dict(item) for item in cached]
            return cached_dtos, ProviderFetchStatus(
                provider=self.name,
                status="cached",
                count=len(cached_dtos),
                detail="Served from cache",
            )
        url = f"https://api.lever.co/v0/postings/{self._site}?mode=json"
        try:
            resp = await client.get(url)
            resp.raise_for_status()
            raw_jobs = resp.json()
            if not isinstance(raw_jobs, list):
                raw_jobs = []
            dtos: list[DiscoveredJobDTO] = []
            for j in raw_jobs[:40]:
                title = str(j.get("text", "")).strip()
                if not title:
                    continue
                cats = j.get("categories") or {}
                location = str(cats.get("location", "")) if isinstance(cats, dict) else ""
                commitment = str(cats.get("commitment", "")) if isinstance(cats, dict) else ""
                hosted_url = str(j.get("hostedUrl", "")).strip()
                apply_url = str(j.get("applyUrl", hosted_url)).strip()
                desc_html = str(j.get("descriptionPlain") or j.get("description") or "")
                dtos.append(
                    _build_dto(
                        source="lever",
                        attribution=f"Lever ({self._site})",
                        external_id=str(j.get("id", hosted_url)),
                        title=title,
                        company=self._site.replace("-", " ").title(),
                        location=location,
                        description=_strip_html(desc_html),
                        apply_url=apply_url,
                        source_url=hosted_url,
                        posted_at=_parse_iso_dt(j.get("createdAt")),
                        employment_type=commitment.lower() or "full_time",
                        work_mode=str(j.get("workplaceType", "unknown")).lower(),
                    )
                )
            await _cache_dtos(self._redis_url, cache_key, dtos, 1800)
            return dtos, ProviderFetchStatus(provider=self.name, status="ok", count=len(dtos))
        except Exception as exc:
            return [], ProviderFetchStatus(
                provider=self.name, status="unavailable", count=0, detail=type(exc).__name__
            )


async def discover_real_jobs(
    *,
    query: str = "",
    sources: list[str] | None = None,
    greenhouse_boards: list[str] | None = None,
    lever_boards: list[str] | None = None,
    india_only: bool = False,
    fresher_only: bool = False,
    remote_only: bool = False,
    redis_url: str = "",
    client: httpx.AsyncClient | None = None,
) -> tuple[list[DiscoveredJobDTO], list[ProviderFetchStatus]]:
    """Query enabled public adapters concurrently, deduplicate, filter, and prioritize."""
    active_sources = set(sources or ["remotive", "arbeitnow", "greenhouse", "lever"])
    adapters: list[JobDiscoveryAdapter] = []
    if "remotive" in active_sources:
        adapters.append(RemotiveAdapter(redis_url=redis_url))
    if "arbeitnow" in active_sources:
        adapters.append(ArbeitnowAdapter(redis_url=redis_url))
    if "greenhouse" in active_sources:
        for token in (greenhouse_boards or list(DEFAULT_GREENHOUSE_BOARDS[:2])):
            adapters.append(GreenhouseBoardAdapter(board_token=token, redis_url=redis_url))
    if "lever" in active_sources:
        for site in (lever_boards or list(DEFAULT_LEVER_SITES[:2])):
            adapters.append(LeverBoardAdapter(site=site, redis_url=redis_url))

    owns_client = client is None
    http = client or httpx.AsyncClient(
        timeout=12.0,
        headers={
            "User-Agent": "CareerPilot-AI/1.0 (JobDiscovery; +https://github.com/careerpilot-ai)",
            "Accept": "application/json",
        },
        follow_redirects=True,
    )
    try:
        batches = await asyncio.gather(
            *[adp.fetch_jobs(query=query, client=http) for adp in adapters],
            return_exceptions=False,
        )
    finally:
        if owns_client:
            await http.aclose()

    seen_hashes: set[str] = set()
    seen_title_comp: set[str] = set()
    merged: list[DiscoveredJobDTO] = []
    statuses: list[ProviderFetchStatus] = []

    q_lower = query.strip().lower()
    for items, status_item in batches:
        statuses.append(status_item)
        for item in items:
            nat_key = f"{item.title.lower()}|{item.company.lower()}"
            if item.dedupe_hash in seen_hashes or nat_key in seen_title_comp:
                continue
            if india_only and not item.is_india_friendly:
                continue
            if fresher_only and not item.is_fresher_friendly:
                continue
            if remote_only and item.work_mode != "remote":
                continue
            searchable = (
                f"{item.title} {item.company} {item.location} "
                f"{' '.join(item.tags)} {item.description[:600]}"
            ).lower()
            if q_lower and q_lower not in searchable:
                continue
            seen_hashes.add(item.dedupe_hash)
            seen_title_comp.add(nat_key)
            merged.append(item)

    # Prioritize India-friendly, fresher/internship, remote, and freshest postings
    merged.sort(
        key=lambda j: (
            int(j.is_india_friendly),
            int(j.is_fresher_friendly),
            int(j.work_mode == "remote"),
            j.posted_at.timestamp() if j.posted_at else 0.0,
        ),
        reverse=True,
    )
    return merged[:60], statuses
