"""Jobs ingestion, SSRF-safe URL import, and JD Decoder API endpoints."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.jobs.discovery import DEFAULT_GREENHOUSE_BOARDS, DEFAULT_LEVER_SITES
from app.ai.gateway import AIGateway
from app.core.config import Settings, get_settings
from app.core.db import get_db_session
from app.core.security import get_current_user
from app.modules.auth.models import User
from app.modules.jobs.schemas import (
    IngestDiscoveredJobRequest,
    JDDecodingOut,
    JobCompareItemOut,
    JobCompareRequest,
    JobDecodeRequest,
    JobDiscoverRequest,
    JobDiscoverResponse,
    JobMatchOut,
    JobMatchRequest,
    JobPostingCreateRequest,
    JobPostingDetailOut,
    JobPostingSummaryOut,
    JobRecommendationItemOut,
    JobURLImportRequest,
)
from app.modules.jobs.service import JobsService

router = APIRouter(prefix="/jobs", tags=["jobs"])


def get_ai_gateway(settings: Annotated[Settings, Depends(get_settings)]) -> AIGateway:
    """Dependency-injectable AIGateway (overridden in offline tests)."""
    return AIGateway(settings)


class ToggleSaveRequest(BaseModel):
    is_saved: bool


@router.get("", response_model=list[JobPostingSummaryOut])
async def list_jobs(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    q: str = Query(default=""),
    saved_only: bool = Query(default=False),
    work_mode: str = Query(default=""),
    employment_type: str = Query(default=""),
    india_friendly: bool = Query(default=False),
    fresher_friendly: bool = Query(default=False),
) -> list[JobPostingSummaryOut]:
    jobs = await JobsService(session, settings).list_jobs(
        user_id=current_user.id,
        q=q,
        saved_only=saved_only,
        work_mode=work_mode,
        employment_type=employment_type,
        india_friendly=india_friendly,
        fresher_friendly=fresher_friendly,
    )
    return [JobPostingSummaryOut.model_validate(j) for j in jobs]


@router.post("", response_model=JobPostingDetailOut, status_code=status.HTTP_201_CREATED)
async def create_job(
    payload: JobPostingCreateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    gateway: Annotated[AIGateway, Depends(get_ai_gateway)],
) -> JobPostingDetailOut:
    created = await JobsService(session, settings).create_manual_job(
        user_id=current_user.id, payload=payload, gateway=gateway
    )
    return JobPostingDetailOut.model_validate(created)


@router.post(
    "/import-url", response_model=JobPostingDetailOut, status_code=status.HTTP_201_CREATED
)
async def import_job_url(
    payload: JobURLImportRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    gateway: Annotated[AIGateway, Depends(get_ai_gateway)],
) -> JobPostingDetailOut:
    imported = await JobsService(session, settings).import_from_url(
        user_id=current_user.id, payload=payload, gateway=gateway
    )
    return JobPostingDetailOut.model_validate(imported)


@router.get("/connectors")
async def list_job_connectors(
    current_user: Annotated[User, Depends(get_current_user)],
) -> dict[str, object]:
    """List supported free/public job connectors and default public boards."""
    del current_user
    return {
        "connectors": [
            {
                "id": "remotive",
                "name": "Remotive Public API",
                "auth_required": False,
                "focus": "Global & APAC/India-friendly remote roles",
            },
            {
                "id": "arbeitnow",
                "name": "Arbeitnow Public Job Board API",
                "auth_required": False,
                "focus": "Remote startup, entry-level, and internship postings",
            },
            {
                "id": "greenhouse",
                "name": "Greenhouse Public Job Boards (v1)",
                "auth_required": False,
                "default_boards": list(DEFAULT_GREENHOUSE_BOARDS),
            },
            {
                "id": "lever",
                "name": "Lever Public Postings API (v0)",
                "auth_required": False,
                "default_boards": list(DEFAULT_LEVER_SITES),
            },
        ]
    }


@router.post("/discover", response_model=JobDiscoverResponse)
async def discover_jobs(
    payload: JobDiscoverRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> JobDiscoverResponse:
    """Discover real public job postings across enabled adapters without inventing jobs."""
    return await JobsService(session, settings).discover_jobs(
        user_id=current_user.id, payload=payload
    )


@router.post(
    "/ingest-discovered",
    response_model=JobPostingDetailOut,
    status_code=status.HTTP_201_CREATED,
)
async def ingest_discovered_job(
    payload: IngestDiscoveredJobRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> JobPostingDetailOut:
    """Save and decode a user-selected vacancy from live discovery results."""
    saved = await JobsService(session, settings).ingest_discovered_job(
        user_id=current_user.id, payload=payload
    )
    return JobPostingDetailOut.model_validate(saved)


@router.get("/recommendations", response_model=list[JobRecommendationItemOut])
async def get_job_recommendations(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    profile_id: Annotated[uuid.UUID | None, Query()] = None,
    resume_id: Annotated[uuid.UUID | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
) -> list[JobRecommendationItemOut]:
    """Rank ingested jobs against candidate profile/resume using hybrid + pgvector scoring."""
    return await JobsService(session, settings).recommend_jobs(
        user_id=current_user.id, profile_id=profile_id, resume_id=resume_id, limit=limit
    )


@router.post("/compare", response_model=list[JobCompareItemOut])
async def compare_jobs(
    payload: JobCompareRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> list[JobCompareItemOut]:
    """Side-by-side comparison of 2-4 saved postings."""
    return await JobsService(session, settings).compare_jobs(
        user_id=current_user.id,
        job_ids=payload.job_ids,
        profile_id=payload.profile_id,
        resume_id=payload.resume_id,
    )


@router.post("/{job_id}/match", response_model=JobMatchOut)
async def match_job_posting(
    job_id: uuid.UUID,
    payload: JobMatchRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> JobMatchOut:
    """Compute explainable hybrid compatibility score for one job posting."""
    return await JobsService(session, settings).match_job(
        user_id=current_user.id,
        job_id=job_id,
        profile_id=payload.profile_id,
        resume_id=payload.resume_id,
    )


@router.get("/{job_id}", response_model=JobPostingDetailOut)
async def get_job(
    job_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    track_view: bool = Query(default=True),
) -> JobPostingDetailOut:
    job = await JobsService(session, settings).get_job(
        user_id=current_user.id, job_id=job_id, mark_viewed=track_view
    )
    return JobPostingDetailOut.model_validate(job)


@router.patch("/{job_id}/save", response_model=JobPostingSummaryOut)
async def toggle_save_job(
    job_id: uuid.UUID,
    payload: ToggleSaveRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> JobPostingSummaryOut:
    updated = await JobsService(session, settings).toggle_save(
        user_id=current_user.id, job_id=job_id, is_saved=payload.is_saved
    )
    return JobPostingSummaryOut.model_validate(updated)


@router.post("/{job_id}/decode", response_model=JDDecodingOut)
async def decode_job_posting(
    job_id: uuid.UUID,
    payload: JobDecodeRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    gateway: Annotated[AIGateway, Depends(get_ai_gateway)],
) -> JDDecodingOut:
    decoded = await JobsService(session, settings).decode_job(
        user_id=current_user.id, job_id=job_id, use_ai=payload.use_ai, gateway=gateway
    )
    return JDDecodingOut.model_validate(decoded)


@router.delete("/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_job(
    job_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> None:
    await JobsService(session, settings).delete_job(user_id=current_user.id, job_id=job_id)
