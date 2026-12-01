"""API endpoints for Hybrid ATS Resume Analyzer, history, compare, and safe apply."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.gateway import AIGateway
from app.core.config import Settings, get_settings
from app.core.db import get_db_session
from app.core.security import get_current_user
from app.modules.ats.schemas import (
    ATSAnalyzeRequest,
    ATSApplyActionsRequest,
    ATSApplyResponse,
    ATSComparisonOut,
    ATSReportOut,
    ATSReportSummaryOut,
)
from app.modules.ats.service import ATSService
from app.modules.auth.models import User

router = APIRouter(prefix="/ats", tags=["ats"])


def get_ai_gateway(settings: Annotated[Settings, Depends(get_settings)]) -> AIGateway:
    """Dependency-injectable AIGateway (overridden in offline tests)."""
    return AIGateway(settings)


@router.get("/reports", response_model=list[ATSReportSummaryOut])
async def list_ats_reports(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> list[ATSReportSummaryOut]:
    reports = await ATSService(session, settings).list_reports(current_user.id)
    return [ATSReportSummaryOut.model_validate(r) for r in reports]


@router.get("/compare", response_model=ATSComparisonOut)
async def compare_ats_reports(
    before_id: Annotated[uuid.UUID, Query()],
    after_id: Annotated[uuid.UUID, Query()],
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> ATSComparisonOut:
    return await ATSService(session, settings).compare_reports(
        user_id=current_user.id, before_id=before_id, after_id=after_id
    )


@router.get("/reports/{report_id}", response_model=ATSReportOut)
async def get_ats_report(
    report_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> ATSReportOut:
    report = await ATSService(session, settings).get_report(
        user_id=current_user.id, report_id=report_id
    )
    return ATSReportOut.model_validate(report)


@router.delete("/reports/{report_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_ats_report(
    report_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> None:
    await ATSService(session, settings).delete_report(
        user_id=current_user.id, report_id=report_id
    )


@router.post("/analyze", response_model=ATSReportOut, status_code=status.HTTP_201_CREATED)
async def analyze_resume(
    payload: ATSAnalyzeRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    gateway: Annotated[AIGateway, Depends(get_ai_gateway)],
) -> ATSReportOut:
    report = await ATSService(session, settings).analyze(
        user_id=current_user.id, payload=payload, gateway=gateway
    )
    return ATSReportOut.model_validate(report)


@router.post(
    "/analyze-upload",
    response_model=ATSReportOut,
    status_code=status.HTTP_201_CREATED,
)
async def analyze_uploaded_resume_file(
    file: Annotated[UploadFile, File()],
    job_title: Annotated[str, Form(min_length=2, max_length=160)],
    job_description: Annotated[str, Form(min_length=20, max_length=15000)],
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    gateway: Annotated[AIGateway, Depends(get_ai_gateway)],
    company_name: Annotated[str, Form(max_length=160)] = "",
    use_ai: Annotated[bool, Form()] = True,
) -> ATSReportOut:
    raw = await file.read()
    report = await ATSService(session, settings).analyze_direct_upload(
        user_id=current_user.id,
        filename=file.filename or "resume.pdf",
        raw_bytes=raw,
        job_title=job_title,
        company_name=company_name,
        job_description=job_description,
        use_ai=use_ai,
        gateway=gateway,
    )
    return ATSReportOut.model_validate(report)


@router.post("/reports/{report_id}/apply", response_model=ATSApplyResponse)
async def apply_ats_suggestions(
    report_id: uuid.UUID,
    payload: ATSApplyActionsRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    gateway: Annotated[AIGateway, Depends(get_ai_gateway)],
) -> ATSApplyResponse:
    return await ATSService(session, settings).apply_suggestions(
        user_id=current_user.id, report_id=report_id, payload=payload, gateway=gateway
    )
