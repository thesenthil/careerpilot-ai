"""Deterministic test-only FakeCodeExecutionGateway (never imported by production code)."""

from __future__ import annotations

import uuid

from app.adapters.execution.gateway import (
    DEFAULT_RUNTIME_SPECS,
    ExecutionRequest,
    ExecutionResult,
    RuntimeSpec,
    WorkerHealthStatus,
)


class FakeCodeExecutionGateway:
    """In-memory deterministic execution stub used exclusively inside offline pytest suites."""

    def __init__(
        self,
        *,
        available_languages: set[str] | None = None,
        canned_results: list[ExecutionResult] | None = None,
        healthy: bool = True,
    ) -> None:
        self._available = available_languages or {r.language for r in DEFAULT_RUNTIME_SPECS}
        self._canned = list(canned_results or [])
        self._healthy = healthy
        self.calls: list[ExecutionRequest] = []

    async def get_health(self) -> WorkerHealthStatus:
        return WorkerHealthStatus(
            execution_enabled=True,
            worker_configured=True,
            worker_reachable=self._healthy,
            worker_provider="fake_test_gateway",
            sandbox_isolation_mode="test_suite_only",
            max_concurrent=2,
            pending_jobs=0,
            available_languages=sorted(self._available) if self._healthy else [],
            blocker_reason="" if self._healthy else "Simulated unhealthy test worker.",
        )

    async def list_runtimes(self) -> list[RuntimeSpec]:
        return [
            RuntimeSpec(
                language=r.language,
                display_name=r.display_name,
                monaco_language=r.monaco_language,
                judge0_language_id=r.judge0_language_id,
                version_label=f"{r.version_label} [test]",
                is_available=self._healthy and r.language in self._available,
                is_verified=self._healthy and r.language in self._available,
                unavailable_reason="" if self._healthy else "Test worker disabled",
            )
            for r in DEFAULT_RUNTIME_SPECS
        ]

    async def execute(self, req: ExecutionRequest) -> ExecutionResult:
        self.calls.append(req)
        if self._canned:
            return self._canned.pop(0)
        return ExecutionResult(
            status="accepted",
            stdout=req.stdin.strip() or "ok\n",
            stderr="",
            compile_output="",
            exit_code=0,
            runtime_ms=14.0,
            memory_kb=10_240,
            worker_provider="fake_test_gateway",
            external_token=f"fake-{uuid.uuid4().hex[:8]}",
        )

    async def cancel(self, *, user_id: uuid.UUID, external_token: str) -> bool:
        _ = (user_id, external_token)
        return True
