"""Normalized Skill Taxonomy & Hybrid AI Skill Gap Analyzer endpoints."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.gateway import AIGateway
from app.core.config import Settings, get_settings
from app.core.db import get_db_session
from app.core.security import get_current_user
from app.modules.auth.models import User
from app.modules.skills.schemas import (
    SkillGapAnalyzeRequest,
    SkillGapReportOut,
    TaxonomyCatalogOut,
)
from app.modules.skills.service import SkillsService

router = APIRouter(prefix="/skills", tags=["skills"])


def get_ai_gateway(settings: Annotated[Settings, Depends(get_settings)]) -> AIGateway:
    """Dependency-injectable AIGateway (overridden in offline tests)."""
    return AIGateway(settings)


@router.get("/taxonomy", response_model=TaxonomyCatalogOut)
async def get_skill_taxonomy(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> TaxonomyCatalogOut:
    _ = current_user
    return SkillsService(session, settings).get_taxonomy_catalog()


@router.post("/gap-analysis", response_model=SkillGapReportOut, status_code=status.HTTP_201_CREATED)
async def analyze_skill_gaps(
    payload: SkillGapAnalyzeRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    gateway: Annotated[AIGateway, Depends(get_ai_gateway)],
) -> SkillGapReportOut:
    rep = await SkillsService(session, settings).analyze_gaps(
        user_id=current_user.id, payload=payload, gateway=gateway
    )
    return SkillGapReportOut.model_validate(rep)


@router.get("/reports", response_model=list[SkillGapReportOut])
async def list_skill_gap_reports(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> list[SkillGapReportOut]:
    rows = await SkillsService(session, settings).list_reports(user_id=current_user.id)
    return [SkillGapReportOut.model_validate(r) for r in rows]


@router.get("/reports/{report_id}", response_model=SkillGapReportOut)
async def get_skill_gap_report(
    report_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> SkillGapReportOut:
    rep = await SkillsService(session, settings).get_report(
        user_id=current_user.id, report_id=report_id
    )
    return SkillGapReportOut.model_validate(rep)


@router.delete("/reports/{report_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_skill_gap_report(
    report_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> None:
    await SkillsService(session, settings).delete_report(
        user_id=current_user.id, report_id=report_id
    )
