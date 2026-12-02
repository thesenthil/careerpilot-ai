"""Coding Interview Prep API endpoints (Phase 5A runtime & worker status baseline)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from app.adapters.execution import CodeExecutionGateway, Judge0ExecutionGateway
from app.core.config import Settings, get_settings
from app.core.security import get_current_user
from app.modules.auth.models import User
from app.modules.coding.schemas import RuntimeOut, WorkerHealthOut

router = APIRouter(prefix="/coding", tags=["coding"])

def get_execution_gateway(
    settings: Annotated[Settings, Depends(get_settings)],
) -> CodeExecutionGateway:
    """Dependency-injectable CodeExecutionGateway scoped safely by settings."""
    return Judge0ExecutionGateway(settings)


@router.get("/runtimes", response_model=list[RuntimeOut])
async def list_verified_coding_runtimes(
    _current_user: Annotated[User, Depends(get_current_user)],
    gateway: Annotated[CodeExecutionGateway, Depends(get_execution_gateway)],
) -> list[RuntimeOut]:
    """Return configured coding runtimes with truthful live verification availability."""
    specs = await gateway.list_runtimes()
    return [
        RuntimeOut(
            language=s.language,
            display_name=s.display_name,
            monaco_language=s.monaco_language,
            judge0_language_id=s.judge0_language_id,
            version_label=s.version_label,
            is_available=s.is_available,
            is_verified=s.is_verified,
            unavailable_reason=s.unavailable_reason,
        )
        for s in specs
    ]


@router.get("/worker-health", response_model=WorkerHealthOut)
async def get_execution_worker_health(
    _current_user: Annotated[User, Depends(get_current_user)],
    gateway: Annotated[CodeExecutionGateway, Depends(get_execution_gateway)],
) -> WorkerHealthOut:
    """Report isolated code-execution sandbox readiness without leaking credentials."""
    h = await gateway.get_health()
    return WorkerHealthOut(
        execution_enabled=h.execution_enabled,
        worker_configured=h.worker_configured,
        worker_reachable=h.worker_reachable,
        worker_provider=h.worker_provider,
        sandbox_isolation_mode=h.sandbox_isolation_mode,
        max_concurrent=h.max_concurrent,
        pending_jobs=h.pending_jobs,
        available_languages=h.available_languages,
        blocker_reason=h.blocker_reason,
    )
