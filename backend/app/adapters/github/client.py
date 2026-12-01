"""SSRF-safe, rate-limit-aware GitHub REST API adapter with bounded file inspection."""

from __future__ import annotations

import base64
import re
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import urlparse

import httpx

from app.adapters.documents.parser import detect_injection_signals, sanitize_untrusted_text
from app.ai.gateway import redact_secrets
from app.core.config import Settings
from app.core.exceptions import AppError, ForbiddenError, NotFoundError, RateLimitError

_USERNAME_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?$")
_REPO_NAME_RE = re.compile(r"^[A-Za-z0-9._-]{1,100}$")
_PRIVATE_KEY_RE = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----"
)
_CRED_URL_RE = re.compile(r"(https?://)([^/\s:@]+):([^/\s@]+)@")
_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")

# Strict allowlist of high-signal non-executable metadata/doc files inspected per repo
_INSPECTABLE_BASENAMES: frozenset[str] = frozenset(
    {
        "readme.md",
        "readme.rst",
        "readme.txt",
        "package.json",
        "requirements.txt",
        "pyproject.toml",
        "go.mod",
        "cargo.toml",
        "pom.xml",
        "dockerfile",
        "docker-compose.yml",
        "docker-compose.yaml",
    }
)
_TEST_DIR_NAMES: frozenset[str] = frozenset({"tests", "test", "__tests__", "spec", "e2e"})
_RESERVED_PATHS: frozenset[str] = frozenset(
    {
        "features",
        "marketplace",
        "topics",
        "explore",
        "settings",
        "login",
        "signup",
        "orgs",
        "organizations",
        "enterprise",
        "sponsors",
        "pricing",
        "about",
    }
)


@dataclass(frozen=True)
class ParsedGitHubTarget:
    """Validated public GitHub username and optional explicit repository name."""

    username: str
    repo_name: str | None = None


@dataclass(frozen=True)
class InspectedRepoFile:
    """Bounded, secret-scrubbed inspected repository file snapshot."""

    path: str
    size_bytes: int
    html_url: str
    content: str
    injection_flagged: bool


@dataclass(frozen=True)
class GitHubUserSnapshot:
    username: str
    profile_url: str
    display_name: str
    bio: str
    company: str
    location: str
    blog_url: str
    avatar_url: str
    public_repos_count: int
    followers_count: int
    following_count: int


@dataclass(frozen=True)
class GitHubRepoSnapshot:
    repo_full_name: str
    repo_name: str
    html_url: str
    homepage_url: str
    description: str
    primary_language: str
    languages: dict[str, int]
    topics: list[str]
    license_spdx: str
    is_fork: bool
    is_private: bool
    stars_count: int
    forks_count: int
    pushed_at: str | None
    has_readme: bool
    has_tests: bool
    has_ci: bool
    has_docker: bool
    test_dirs: list[str] = field(default_factory=list)
    ci_files: list[str] = field(default_factory=list)
    tree_paths_sample: list[str] = field(default_factory=list)
    inspected_files: list[InspectedRepoFile] = field(default_factory=list)
    env_example_present: bool = False
    dotenv_committed: bool = False
    injection_flagged: bool = False


def parse_github_target(raw_input: str) -> ParsedGitHubTarget:
    """Validate and parse a GitHub username, public profile URL, or public repo URL."""
    cleaned = raw_input.strip()
    if not cleaned:
        raise AppError(
            status_code=400,
            title="Invalid GitHub Input",
            detail="Provide a valid GitHub username, profile URL, or public repository URL.",
        )

    if "://" in cleaned or cleaned.lower().startswith("github.com/"):
        normalized = cleaned if "://" in cleaned else f"https://{cleaned}"
        parsed = urlparse(normalized)
        if parsed.scheme not in ("http", "https"):
            raise AppError(
                status_code=400,
                title="Invalid GitHub URL",
                detail="Only HTTPS GitHub URLs are permitted.",
            )
        host = (parsed.hostname or "").lower()
        if host not in ("github.com", "www.github.com"):
            raise AppError(
                status_code=400,
                title="Unsupported GitHub Host",
                detail="Only github.com public profile and repository URLs are allowed.",
            )
        parts = [p for p in parsed.path.split("/") if p]
        if not parts:
            raise AppError(
                status_code=400,
                title="Missing GitHub Username",
                detail="GitHub URL must include a username path (e.g. https://github.com/octocat).",
            )
        owner = parts[0]
        if owner.lower() in _RESERVED_PATHS or not _USERNAME_RE.match(owner):
            raise AppError(
                status_code=400,
                title="Invalid GitHub Username",
                detail=f"'{owner}' is not a valid GitHub username.",
            )
        repo_name: str | None = None
        if len(parts) >= 2:
            candidate_repo = parts[1].removesuffix(".git")
            if candidate_repo not in ("", "repositories", "stars") and _REPO_NAME_RE.match(
                candidate_repo
            ):
                repo_name = candidate_repo
        return ParsedGitHubTarget(username=owner, repo_name=repo_name)

    handle = cleaned.lstrip("@")
    if not _USERNAME_RE.match(handle) or handle.lower() in _RESERVED_PATHS:
        raise AppError(
            status_code=400,
            title="Invalid GitHub Username",
            detail=f"'{cleaned}' is not a valid GitHub username.",
        )
    return ParsedGitHubTarget(username=handle, repo_name=None)


def scrub_repo_text(raw: str, *, max_chars: int = 40_000) -> str:
    """Scrub secrets, private keys, credential URLs, and emails from untrusted repo text."""
    text = sanitize_untrusted_text(raw)[:max_chars]
    text = redact_secrets(text)
    text = _PRIVATE_KEY_RE.sub("[REDACTED_PRIVATE_KEY]", text)
    text = _CRED_URL_RE.sub(r"\1[REDACTED_CREDS]@", text)
    text = _EMAIL_RE.sub("[REDACTED_EMAIL]", text)
    return text


def _is_inspectable_path(path: str) -> bool:
    parts = [p for p in path.split("/") if p]
    if not parts or len(parts) > 3:
        return False
    low = path.lower()
    base = parts[-1].lower()
    if len(parts) <= 2 and base in _INSPECTABLE_BASENAMES:
        return True
    if low.startswith(".github/workflows/") and (low.endswith(".yml") or low.endswith(".yaml")):
        return True
    return False


class GitHubClient:
    """Async GitHub REST API v3 client using bounded requests and strict public-only rules."""

    def __init__(
        self, settings: Settings, *, client: httpx.AsyncClient | None = None
    ) -> None:
        self._settings = settings
        self._base_url = settings.github_api_base_url.rstrip("/")
        self._injected_client = client

    def _headers(self) -> dict[str, str]:
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "CareerPilot-AI/1.0 (+https://careerpilot.ai)",
        }
        token = self._settings.github_api_token.strip()
        if token:
            headers["Authorization"] = f"Bearer {token}"
        return headers

    def _raise_for_github_response(self, res: httpx.Response, context_label: str) -> None:
        if res.status_code == 404:
            raise NotFoundError(f"GitHub {context_label} was not found or is private.")
        if res.status_code == 401:
            raise AppError(
                status_code=503,
                title="GitHub Authentication Failed",
                detail="Configured backend GitHub API token was rejected.",
            )
        if res.status_code in (403, 429):
            rem = res.headers.get("x-ratelimit-remaining", "")
            reset_ts = res.headers.get("x-ratelimit-reset", "")
            if rem == "0" or res.status_code == 429:
                reset_note = f" (reset epoch {reset_ts})" if reset_ts else ""
                raise RateLimitError(
                    "GitHub API rate limit reached"
                    f"{reset_note}. Configure optional GITHUB_API_TOKEN or retry shortly."
                )
            raise ForbiddenError(f"GitHub refused access to {context_label}.")
        if res.status_code >= 500:
            raise AppError(
                status_code=503,
                title="GitHub API Unavailable",
                detail=f"GitHub API returned HTTP {res.status_code}. Please try again shortly.",
            )
        if res.status_code >= 400:
            raise AppError(
                status_code=400,
                title="GitHub API Error",
                detail=f"GitHub rejected request ({res.status_code}) for {context_label}.",
            )

    async def _get_json(self, client: httpx.AsyncClient, path: str, label: str) -> Any:
        try:
            res = await client.get(f"{self._base_url}{path}")
        except httpx.RequestError as exc:
            raise AppError(
                status_code=503,
                title="GitHub Network Error",
                detail=f"Could not reach GitHub API ({exc.__class__.__name__}).",
            ) from exc
        self._raise_for_github_response(res, label)
        return res.json()

    async def inspect_target(
        self,
        *,
        raw_target: str,
        selected_repos: list[str] | None = None,
        max_repos: int | None = None,
    ) -> tuple[GitHubUserSnapshot, list[GitHubRepoSnapshot]]:
        target = parse_github_target(raw_target)
        cap = max(1, min(max_repos or self._settings.github_max_repos, 15))
        selected_set = {
            r.strip().lower().split("/")[-1] for r in (selected_repos or []) if r.strip()
        }

        owns_client = self._injected_client is None
        http = self._injected_client or httpx.AsyncClient(
            timeout=15.0,
            headers=self._headers(),
            follow_redirects=False,
        )
        try:
            user_data = await self._get_json(
                http, f"/users/{target.username}", f"user '{target.username}'"
            )
            user_snap = GitHubUserSnapshot(
                username=str(user_data.get("login") or target.username),
                profile_url=str(
                    user_data.get("html_url") or f"https://github.com/{target.username}"
                ),
                display_name=str(
                    user_data.get("name") or user_data.get("login") or target.username
                ),
                bio=scrub_repo_text(str(user_data.get("bio") or ""), max_chars=500),
                company=str(user_data.get("company") or "")[:160],
                location=str(user_data.get("location") or "")[:160],
                blog_url=str(user_data.get("blog") or "")[:300],
                avatar_url=str(user_data.get("avatar_url") or "")[:400],
                public_repos_count=int(user_data.get("public_repos") or 0),
                followers_count=int(user_data.get("followers") or 0),
                following_count=int(user_data.get("following") or 0),
            )

            raw_repos: list[dict[str, Any]] = []
            if target.repo_name:
                one_repo = await self._get_json(
                    http,
                    f"/repos/{target.username}/{target.repo_name}",
                    f"repository '{target.username}/{target.repo_name}'",
                )
                if bool(one_repo.get("private", False)):
                    raise ForbiddenError(
                        "Private repository inspection requires explicit OAuth authorization."
                    )
                raw_repos = [one_repo]
            else:
                listed = await self._get_json(
                    http,
                    f"/users/{target.username}/repos?sort=updated&per_page=30&type=owner",
                    f"repositories for '{target.username}'",
                )
                for repo in listed if isinstance(listed, list) else []:
                    if bool(repo.get("private", False)):
                        continue
                    rname = str(repo.get("name") or "")
                    if selected_set and rname.lower() not in selected_set:
                        continue
                    raw_repos.append(repo)

            # Prioritize non-fork public repositories up to cap
            raw_repos.sort(
                key=lambda r: (
                    0 if bool(r.get("fork", False)) else 1,
                    str(r.get("pushed_at") or ""),
                ),
                reverse=True,
            )
            chosen_repos = raw_repos[:cap]

            repo_snaps: list[GitHubRepoSnapshot] = []
            for repo_meta in chosen_repos:
                snap = await self._inspect_single_repo(http, repo_meta)
                repo_snaps.append(snap)
            return user_snap, repo_snaps
        finally:
            if owns_client:
                await http.aclose()

    async def _inspect_single_repo(
        self, http: httpx.AsyncClient, repo_meta: dict[str, Any]
    ) -> GitHubRepoSnapshot:
        full_name = str(repo_meta.get("full_name") or "")
        repo_name = str(repo_meta.get("name") or full_name.split("/")[-1])
        html_url = str(repo_meta.get("html_url") or f"https://github.com/{full_name}")
        default_branch = str(repo_meta.get("default_branch") or "main")
        license_obj = repo_meta.get("license")
        license_spdx = (
            str(license_obj.get("spdx_id") or "")
            if isinstance(license_obj, dict) and license_obj.get("spdx_id") != "NOASSERTION"
            else ""
        )

        # 1. Languages distribution
        langs: dict[str, int] = {}
        try:
            lang_res = await http.get(f"{self._base_url}/repos/{full_name}/languages")
            if lang_res.status_code == 200 and isinstance(lang_res.json(), dict):
                langs = {str(k): int(v) for k, v in lang_res.json().items() if isinstance(v, int)}
        except httpx.RequestError:
            pass

        # 2. Bounded recursive tree scan (metadata only, depth <= 3)
        tree_paths: list[str] = []
        try:
            tree_res = await http.get(
                f"{self._base_url}/repos/{full_name}/git/trees/{default_branch}?recursive=1"
            )
            if tree_res.status_code == 200:
                entries = tree_res.json().get("tree", [])
                if isinstance(entries, list):
                    for entry in entries[:400]:
                        if isinstance(entry, dict) and entry.get("path"):
                            tree_paths.append(str(entry["path"]))
        except httpx.RequestError:
            pass

        # Fallback: root contents if tree unavailable (e.g. empty or mocked minimal tree)
        if not tree_paths:
            try:
                root_res = await http.get(f"{self._base_url}/repos/{full_name}/contents")
                if root_res.status_code == 200 and isinstance(root_res.json(), list):
                    for entry in root_res.json()[:60]:
                        if isinstance(entry, dict) and entry.get("path"):
                            tree_paths.append(str(entry["path"]))
            except httpx.RequestError:
                pass

        has_readme = any(p.lower().startswith("readme.") for p in tree_paths)
        ci_files = [
            p
            for p in tree_paths
            if p.lower().startswith(".github/workflows/")
            and (p.lower().endswith(".yml") or p.lower().endswith(".yaml"))
        ][:6]
        test_dirs = sorted(
            {
                p.split("/")[0]
                for p in tree_paths
                if any(seg in _TEST_DIR_NAMES for seg in p.lower().split("/")[:-1])
                or any(seg in _TEST_DIR_NAMES for seg in p.lower().split("/"))
            }
        )[:8]
        has_docker = any(
            p.lower().split("/")[-1] in ("dockerfile", "docker-compose.yml", "docker-compose.yaml")
            for p in tree_paths
        )
        env_example_present = any(p.lower().endswith(".env.example") for p in tree_paths)
        dotenv_committed = any(p.split("/")[-1] == ".env" for p in tree_paths)

        # 3. Inspect allowlisted files within strict count & byte caps
        candidate_files = [p for p in tree_paths if _is_inspectable_path(p)]
        # Sort so README & package manifests inspect first
        candidate_files.sort(key=lambda p: (0 if "readme" in p.lower() else 1, len(p)))

        inspected: list[InspectedRepoFile] = []
        total_bytes = 0
        max_files = self._settings.github_max_files_per_repo
        max_file_bytes = self._settings.github_max_file_bytes
        max_total_bytes = self._settings.github_max_total_bytes_per_repo

        for path in candidate_files[:max_files]:
            if total_bytes >= max_total_bytes:
                break
            try:
                f_res = await http.get(f"{self._base_url}/repos/{full_name}/contents/{path}")
            except httpx.RequestError:
                continue
            if f_res.status_code != 200 or not isinstance(f_res.json(), dict):
                continue
            f_data = f_res.json()
            declared_size = int(f_data.get("size") or 0)
            if declared_size <= 0 or declared_size > max_file_bytes:
                continue
            raw_content = ""
            if f_data.get("encoding") == "base64" and isinstance(f_data.get("content"), str):
                try:
                    decoded = base64.b64decode(f_data["content"]).decode("utf-8", errors="replace")
                    raw_content = decoded
                except Exception:
                    continue
            elif isinstance(f_data.get("content"), str):
                raw_content = f_data["content"]
            else:
                continue

            if len(raw_content.encode("utf-8", errors="ignore")) > max_file_bytes:
                continue
            total_bytes += len(raw_content)
            scrubbed = scrub_repo_text(raw_content, max_chars=max_file_bytes)
            flagged = bool(detect_injection_signals(scrubbed))
            file_html = str(f_data.get("html_url") or f"{html_url}/blob/{default_branch}/{path}")
            inspected.append(
                InspectedRepoFile(
                    path=path,
                    size_bytes=declared_size,
                    html_url=file_html,
                    content=scrubbed,
                    injection_flagged=flagged,
                )
            )

        has_tests = bool(test_dirs) or any(
            kw in " ".join(f.content.lower() for f in inspected)
            for kw in ('"pytest"', "pytest", '"vitest"', '"jest"', '"playwright"', "unittest")
        )
        raw_desc = scrub_repo_text(str(repo_meta.get("description") or ""), max_chars=400)
        any_injection = bool(detect_injection_signals(raw_desc)) or any(
            f.injection_flagged for f in inspected
        )

        return GitHubRepoSnapshot(
            repo_full_name=full_name,
            repo_name=repo_name,
            html_url=html_url,
            homepage_url=str(repo_meta.get("homepage") or "")[:300],
            description=raw_desc,
            primary_language=str(repo_meta.get("language") or ""),
            languages=langs,
            topics=[str(t) for t in (repo_meta.get("topics") or [])[:15]],
            license_spdx=license_spdx,
            is_fork=bool(repo_meta.get("fork", False)),
            is_private=bool(repo_meta.get("private", False)),
            stars_count=int(repo_meta.get("stargazers_count") or 0),
            forks_count=int(repo_meta.get("forks_count") or 0),
            pushed_at=str(repo_meta.get("pushed_at")) if repo_meta.get("pushed_at") else None,
            has_readme=has_readme,
            has_tests=has_tests,
            has_ci=bool(ci_files),
            has_docker=has_docker,
            test_dirs=test_dirs,
            ci_files=ci_files,
            tree_paths_sample=tree_paths[:35],
            inspected_files=inspected,
            env_example_present=env_example_present,
            dotenv_committed=dotenv_committed,
            injection_flagged=any_injection,
        )
