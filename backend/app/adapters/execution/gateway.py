"""CodeExecutionGateway — strict sidecar boundary for isolated code execution.

Security invariants:
- Never executes user code via host Python `exec`/`eval` or host `subprocess`.
- Enforces source size, stdin size, stdout truncation, network-off, CPU/memory/wall/process limits,
  per-user sliding-window rate limits, and conservative concurrency queue caps.
- When `code_execution_enabled` is False or the isolated worker is unreachable/incompatible
  (e.g., Windows Docker Desktop WSL2 cgroup v2 without a dedicated cgroup-v1 Linux/microVM worker),
  honestly marks runtimes unverified/unavailable and raises HTTP 503 rather than mocking success.
"""

from __future__ import annotations

import asyncio
import base64
import time
import uuid
from dataclasses import dataclass
from typing import Literal, Protocol

import httpx

from app.ai.gateway import redact_secrets
from app.ai.rate_limiter import AIRateLimiter
from app.core.config import Settings
from app.core.exceptions import AppError, RateLimitError, ServiceUnavailableError
from app.core.telemetry import get_logger

_logger = get_logger("careerpilot.execution.gateway")

ExecutionLanguage = Literal["python", "javascript", "typescript", "java", "c", "cpp"]
ExecutionStatus = Literal[
    "queued",
    "running",
    "accepted",
    "wrong_answer",
    "compilation_error",
    "runtime_error",
    "time_limit_exceeded",
    "memory_limit_exceeded",
    "output_limit_exceeded",
    "internal_execution_error",
    "cancelled",
]


@dataclass(frozen=True)
class RuntimeSpec:
    """Verified runtime metadata surfaced cleanly to client workspaces."""

    language: ExecutionLanguage
    display_name: str
    monaco_language: str
    judge0_language_id: int
    version_label: str
    is_available: bool = False
    is_verified: bool = False
    unavailable_reason: str = ""


DEFAULT_RUNTIME_SPECS: tuple[RuntimeSpec, ...] = (
    RuntimeSpec(
        language="python",
        display_name="Python 3",
        monaco_language="python",
        judge0_language_id=71,
        version_label="Python 3.x (Judge0 ID 71)",
    ),
    RuntimeSpec(
        language="javascript",
        display_name="JavaScript (Node.js)",
        monaco_language="javascript",
        judge0_language_id=63,
        version_label="Node.js (Judge0 ID 63)",
    ),
    RuntimeSpec(
        language="typescript",
        display_name="TypeScript",
        monaco_language="typescript",
        judge0_language_id=74,
        version_label="TypeScript (Judge0 ID 74)",
    ),
    RuntimeSpec(
        language="java",
        display_name="Java (OpenJDK)",
        monaco_language="java",
        judge0_language_id=62,
        version_label="OpenJDK (Judge0 ID 62)",
    ),
    RuntimeSpec(
        language="c",
        display_name="C (GCC)",
        monaco_language="c",
        judge0_language_id=50,
        version_label="GCC C (Judge0 ID 50)",
    ),
    RuntimeSpec(
        language="cpp",
        display_name="C++ (G++)",
        monaco_language="cpp",
        judge0_language_id=54,
        version_label="GCC C++ (Judge0 ID 54)",
    ),
)

_RUNTIME_BY_LANG: dict[str, RuntimeSpec] = {r.language: r for r in DEFAULT_RUNTIME_SPECS}


@dataclass(frozen=True)
class ExecutionRequest:
    """Bounded, normalized execution request sent across CodeExecutionGateway."""

    user_id: uuid.UUID
    language: ExecutionLanguage
    source_code: str
    stdin: str = ""
    cpu_time_limit_s: float | None = None
    wall_time_limit_s: float | None = None
    memory_limit_kb: int | None = None


@dataclass(frozen=True)
class ExecutionResult:
    """Sanitized execution verdict returned from isolated worker."""

    status: ExecutionStatus
    stdout: str
    stderr: str
    compile_output: str
    exit_code: int | None
    runtime_ms: float | None
    memory_kb: int | None
    worker_provider: str
    external_token: str = ""
    truncated_output: bool = False


@dataclass(frozen=True)
class WorkerHealthStatus:
    """Honest, secret-free sandbox worker health summary."""

    execution_enabled: bool
    worker_configured: bool
    worker_reachable: bool
    worker_provider: str
    sandbox_isolation_mode: str
    max_concurrent: int
    pending_jobs: int
    available_languages: list[str]
    blocker_reason: str


class CodeExecutionGateway(Protocol):
    """Domain-facing boundary implemented by Judge0ExecutionGateway and test fakes."""

    async def get_health(self) -> WorkerHealthStatus:
        """Inspect whether an isolated execution worker is currently verified and ready."""
        ...

    async def list_runtimes(self) -> list[RuntimeSpec]:
        """Return all configured runtimes with truthful verification availability flags."""
        ...

    async def execute(self, req: ExecutionRequest) -> ExecutionResult:
        """Compile and run bounded code inside an isolated non-host worker."""
        ...

    async def cancel(self, *, user_id: uuid.UUID, external_token: str) -> bool:
        """Request cancellation of a pending execution job when supported."""
        ...


def _b64_encode(text: str) -> str:
    return base64.b64encode(text.encode("utf-8")).decode("ascii")


def _b64_decode(raw: str | None) -> str:
    if not raw:
        return ""
    try:
        return base64.b64decode(raw.encode("ascii")).decode("utf-8", errors="replace")
    except Exception:
        return ""


def _map_judge0_status(status_id: int, stderr: str) -> ExecutionStatus:
    if status_id in {1, 2}:
        return "running"
    if status_id == 3:
        return "accepted"
    if status_id == 4:
        return "wrong_answer"
    if status_id == 5:
        return "time_limit_exceeded"
    if status_id == 6:
        return "compilation_error"
    if status_id == 13:
        return "internal_execution_error"
    low = stderr.lower()
    if "memoryerror" in low or "out of memory" in low or "bad_alloc" in low:
        return "memory_limit_exceeded"
    if 7 <= status_id <= 12 or status_id == 14:
        return "runtime_error"
    return "internal_execution_error"


class Judge0ExecutionGateway:
    """Production isolated Judge0 CE / isolate worker adapter (no host execution fallback)."""

    _DEFAULT_BLOCKER = (
        "Isolated execution sandbox is currently disabled/unconnected. Windows Docker Desktop "
        "runs WSL2 cgroup v2 whereas Judge0 isolate requires Linux cgroup v1; connect a "
        "dedicated cgroup-v1 Linux/microVM Judge0 worker via JUDGE0_BASE_URL to enable live runs."
    )

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._semaphore = asyncio.Semaphore(max(1, settings.execution_max_concurrent))
        self._pending_count = 0
        self._rate_limiter = AIRateLimiter(
            redis_url=settings.redis_url,
            max_per_minute=settings.execution_rate_limit_per_minute,
            key_prefix="cp:exec_rl",
            limit_label="Code execution",
        )
        self._cancelled_tokens: set[str] = set()

    def _validate_request_bounds(self, req: ExecutionRequest) -> RuntimeSpec:
        spec = _RUNTIME_BY_LANG.get(req.language)
        if spec is None:
            raise AppError(
                status_code=400,
                title="Unsupported Language",
                detail=f"Language '{req.language}' is not supported.",
            )
        if not req.source_code.strip():
            raise AppError(
                status_code=400,
                title="Empty Source Code",
                detail="Source code cannot be empty.",
            )
        src_bytes = len(req.source_code.encode("utf-8"))
        if src_bytes > self._settings.execution_max_source_bytes:
            raise AppError(
                status_code=400,
                title="Source Too Large",
                detail=(
                    f"Source exceeds max limit ({self._settings.execution_max_source_bytes} bytes)."
                ),
            )
        in_bytes = len(req.stdin.encode("utf-8"))
        if in_bytes > self._settings.execution_max_stdin_bytes:
            raise AppError(
                status_code=400,
                title="Input Too Large",
                detail=(
                    f"Stdin exceeds max limit ({self._settings.execution_max_stdin_bytes} bytes)."
                ),
            )
        return spec

    def _truncate_output(self, text: str) -> tuple[str, bool]:
        limit = self._settings.execution_max_stdout_bytes
        raw = text.encode("utf-8")
        if len(raw) <= limit:
            return text, False
        clipped = raw[:limit].decode("utf-8", errors="ignore")
        return f"{clipped}\n[OUTPUT TRUNCATED AT LIMIT]", True

    async def _probe_judge0_languages(self) -> dict[int, str] | None:
        base = self._settings.judge0_base_url.strip().rstrip("/")
        if not self._settings.code_execution_enabled or not base:
            return None
        headers: dict[str, str] = {}
        if self._settings.judge0_api_key.strip():
            headers["X-Auth-Token"] = self._settings.judge0_api_key.strip()
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                about = await client.get(f"{base}/about", headers=headers)
                if about.status_code >= 400:
                    return None
                langs = await client.get(f"{base}/languages", headers=headers)
                if langs.status_code >= 400:
                    return {}
                items = langs.json()
                return {
                    int(item["id"]): str(item.get("name", ""))
                    for item in items
                    if isinstance(item, dict) and "id" in item
                }
        except Exception:
            return None

    async def get_health(self) -> WorkerHealthStatus:
        base = self._settings.judge0_base_url.strip()
        configured = bool(base)
        if not self._settings.code_execution_enabled or not configured:
            return WorkerHealthStatus(
                execution_enabled=self._settings.code_execution_enabled,
                worker_configured=configured,
                worker_reachable=False,
                worker_provider="judge0_disabled",
                sandbox_isolation_mode="isolated_worker_required_disabled",
                max_concurrent=self._settings.execution_max_concurrent,
                pending_jobs=self._pending_count,
                available_languages=[],
                blocker_reason=self._DEFAULT_BLOCKER,
            )

        langs = await self._probe_judge0_languages()
        if langs is None:
            return WorkerHealthStatus(
                execution_enabled=True,
                worker_configured=True,
                worker_reachable=False,
                worker_provider="judge0_ce",
                sandbox_isolation_mode="external_judge0_isolate",
                max_concurrent=self._settings.execution_max_concurrent,
                pending_jobs=self._pending_count,
                available_languages=[],
                blocker_reason=(
                    "Configured Judge0 worker did not respond cleanly on /about. "
                    "Verify the isolated Linux cgroup-v1 worker is running."
                ),
            )

        verified_langs: list[str] = [
            spec.language for spec in DEFAULT_RUNTIME_SPECS if spec.judge0_language_id in langs
        ]
        return WorkerHealthStatus(
            execution_enabled=True,
            worker_configured=True,
            worker_reachable=True,
            worker_provider="judge0_ce",
            sandbox_isolation_mode="external_judge0_isolate_no_network",
            max_concurrent=self._settings.execution_max_concurrent,
            pending_jobs=self._pending_count,
            available_languages=verified_langs,
            blocker_reason="" if verified_langs else "Worker responded but reported 0 runtimes.",
        )

    async def list_runtimes(self) -> list[RuntimeSpec]:
        langs = await self._probe_judge0_languages()
        if langs is None:
            return [
                RuntimeSpec(
                    language=spec.language,
                    display_name=spec.display_name,
                    monaco_language=spec.monaco_language,
                    judge0_language_id=spec.judge0_language_id,
                    version_label=spec.version_label,
                    is_available=False,
                    is_verified=False,
                    unavailable_reason=self._DEFAULT_BLOCKER,
                )
                for spec in DEFAULT_RUNTIME_SPECS
            ]

        return [
            RuntimeSpec(
                language=spec.language,
                display_name=spec.display_name,
                monaco_language=spec.monaco_language,
                judge0_language_id=spec.judge0_language_id,
                version_label=langs.get(spec.judge0_language_id, spec.version_label),
                is_available=spec.judge0_language_id in langs,
                is_verified=spec.judge0_language_id in langs,
                unavailable_reason=(
                    ""
                    if spec.judge0_language_id in langs
                    else "Runtime image/compiler not reported by worker."
                ),
            )
            for spec in DEFAULT_RUNTIME_SPECS
        ]

    async def execute(self, req: ExecutionRequest) -> ExecutionResult:
        spec = self._validate_request_bounds(req)
        await self._rate_limiter.check_and_consume(req.user_id)

        if self._pending_count >= self._settings.execution_queue_max_pending:
            raise RateLimitError(
                "Execution queue is full. Please wait for active jobs to finish."
            )

        base = self._settings.judge0_base_url.strip().rstrip("/")
        if not self._settings.code_execution_enabled or not base:
            raise ServiceUnavailableError(self._DEFAULT_BLOCKER)

        self._pending_count += 1
        started = time.perf_counter()
        try:
            async with self._semaphore:
                return await self._submit_and_poll_judge0(base=base, spec=spec, req=req)
        finally:
            self._pending_count = max(0, self._pending_count - 1)
            elapsed_ms = round((time.perf_counter() - started) * 1000.0, 2)
            _logger.info(
                "execution.completed",
                user_id=str(req.user_id),
                language=req.language,
                elapsed_ms=elapsed_ms,
            )

    async def _submit_and_poll_judge0(
        self, *, base: str, spec: RuntimeSpec, req: ExecutionRequest
    ) -> ExecutionResult:
        cpu_limit = min(
            req.cpu_time_limit_s or self._settings.execution_cpu_time_limit_seconds,
            10.0,
        )
        wall_limit = min(
            req.wall_time_limit_s or self._settings.execution_wall_time_limit_seconds,
            15.0,
        )
        mem_kb = min(
            req.memory_limit_kb or self._settings.execution_memory_limit_kb,
            524_288,
        )
        headers: dict[str, str] = {"Content-Type": "application/json"}
        if self._settings.judge0_api_key.strip():
            headers["X-Auth-Token"] = self._settings.judge0_api_key.strip()

        payload = {
            "language_id": spec.judge0_language_id,
            "source_code": _b64_encode(req.source_code),
            "stdin": _b64_encode(req.stdin),
            "cpu_time_limit": cpu_limit,
            "cpu_extra_time": 0.5,
            "wall_time_limit": wall_limit,
            "memory_limit": mem_kb,
            "max_processes_and_or_threads": self._settings.execution_max_processes,
            "max_file_size": 1024,
            "enable_network": False,
            "redirect_stderr_to_stdout": False,
        }

        try:
            async with httpx.AsyncClient(timeout=wall_limit + 5.0) as client:
                create_res = await client.post(
                    f"{base}/submissions?base64_encoded=true&wait=false",
                    headers=headers,
                    json=payload,
                )
                if create_res.status_code >= 400:
                    raise ServiceUnavailableError(
                        f"Execution worker rejected submission (HTTP {create_res.status_code})."
                    )
                token = str(create_res.json().get("token", ""))
                if not token:
                    raise ServiceUnavailableError("Execution worker returned no job token.")

                deadline = time.monotonic() + wall_limit + 3.0
                while time.monotonic() < deadline:
                    if token in self._cancelled_tokens:
                        self._cancelled_tokens.discard(token)
                        return ExecutionResult(
                            status="cancelled",
                            stdout="",
                            stderr="Execution cancelled by user.",
                            compile_output="",
                            exit_code=None,
                            runtime_ms=None,
                            memory_kb=None,
                            worker_provider="judge0_ce",
                            external_token=token,
                        )
                    poll = await client.get(
                        f"{base}/submissions/{token}?base64_encoded=true",
                        headers=headers,
                    )
                    if poll.status_code >= 400:
                        await asyncio.sleep(0.25)
                        continue
                    data = poll.json()
                    status_id = int((data.get("status") or {}).get("id", 0))
                    if status_id in {1, 2}:
                        await asyncio.sleep(0.25)
                        continue

                    raw_out = _b64_decode(data.get("stdout"))
                    raw_err = _b64_decode(data.get("stderr"))
                    raw_cmp = _b64_decode(data.get("compile_output"))
                    out, out_trunc = self._truncate_output(redact_secrets(raw_out))
                    err, err_trunc = self._truncate_output(redact_secrets(raw_err))
                    cmp_out, _ = self._truncate_output(redact_secrets(raw_cmp))
                    mapped = _map_judge0_status(status_id, err)
                    if (out_trunc or err_trunc) and mapped == "accepted":
                        mapped = "output_limit_exceeded"

                    raw_time = data.get("time")
                    runtime_ms = (
                        round(float(raw_time) * 1000.0, 2) if raw_time is not None else None
                    )
                    raw_mem = data.get("memory")
                    mem_out = int(raw_mem) if raw_mem is not None else None
                    return ExecutionResult(
                        status=mapped,
                        stdout=out,
                        stderr=err,
                        compile_output=cmp_out,
                        exit_code=data.get("exit_code"),
                        runtime_ms=runtime_ms,
                        memory_kb=mem_out,
                        worker_provider="judge0_ce",
                        external_token=token,
                        truncated_output=out_trunc or err_trunc,
                    )

                return ExecutionResult(
                    status="time_limit_exceeded",
                    stdout="",
                    stderr="Execution exceeded wall-clock timeout.",
                    compile_output="",
                    exit_code=None,
                    runtime_ms=wall_limit * 1000.0,
                    memory_kb=None,
                    worker_provider="judge0_ce",
                    external_token=token,
                )
        except ServiceUnavailableError:
            raise
        except httpx.HTTPError as exc:
            _logger.warning("execution.worker_error", error=redact_secrets(str(exc)))
            raise ServiceUnavailableError(
                "Isolated execution worker became unreachable during execution."
            ) from exc

    async def cancel(self, *, user_id: uuid.UUID, external_token: str) -> bool:
        _ = user_id
        if not external_token:
            return False
        self._cancelled_tokens.add(external_token)
        return True
