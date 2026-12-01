"""Health and readiness endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.gateway import AIGateway
from app.core.config import Settings, get_settings
from app.core.db import check_db_health, get_db_session

router = APIRouter(tags=["health"])


class HealthOut(BaseModel):
    """Service liveness and dependency readiness status."""

    status: str
    app_name: str
    environment: str
    database: str
    ai_provider: str
    ai_configured: bool


@router.get("/health", response_model=HealthOut)
async def health_check(
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> HealthOut:
    """Return service and database connectivity status."""
    db_ok = await check_db_health(session)
    gw_status = AIGateway(settings).status()
    return HealthOut(
        status="ok" if db_ok else "degraded",
        app_name=settings.app_name,
        environment=settings.app_env,
        database="connected" if db_ok else "disconnected",
        ai_provider=gw_status.provider,
        ai_configured=gw_status.configured,
    )
