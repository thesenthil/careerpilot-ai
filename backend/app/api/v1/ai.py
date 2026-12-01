"""AI configuration status endpoint (exposes zero secrets)."""

from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.gateway import AIGateway
from app.core.config import Settings, get_settings
from app.core.db import get_db_session
from app.core.security import get_current_user
from app.modules.auth.models import User
from app.modules.auth.repository import AuthRepository

router = APIRouter(prefix="/ai", tags=["ai"])


class AIStatusOut(BaseModel):
    provider: str
    configured: bool
    fast_model: str
    reasoning_model: str
    ai_consent_granted: bool


@router.get("/status", response_model=AIStatusOut)
async def get_ai_status(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> AIStatusOut:
    """Return active AI provider, models, key readiness, and user consent state."""
    gw = AIGateway(settings).status()
    consents = await AuthRepository(session).list_consents(current_user.id)
    ai_consent = next((c.granted for c in consents if c.consent_type == "ai_processing"), False)
    return AIStatusOut(
        provider=gw.provider,
        configured=gw.configured,
        fast_model=gw.fast_model,
        reasoning_model=gw.reasoning_model,
        ai_consent_granted=ai_consent,
    )
