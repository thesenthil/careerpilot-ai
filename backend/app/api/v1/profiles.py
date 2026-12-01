"""Candidate profile and evidence CRUD endpoints (strictly user-scoped)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db_session
from app.core.security import get_current_user
from app.modules.auth.models import User
from app.modules.profile.schemas import (
    AchievementCreate,
    AchievementOut,
    CertificationCreate,
    CertificationOut,
    EducationCreate,
    EducationOut,
    ExperienceCreate,
    ExperienceOut,
    LanguageCreate,
    LanguageOut,
    ProfileCreate,
    ProfileDetailOut,
    ProfileSummaryOut,
    ProfileUpdate,
    ProjectCreate,
    ProjectOut,
    SkillCreate,
    SkillOut,
)
from app.modules.profile.service import ProfileService

router = APIRouter(prefix="/profiles", tags=["profiles"])


@router.get("", response_model=list[ProfileSummaryOut])
async def list_profiles(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[ProfileSummaryOut]:
    """List all profiles owned by the current user."""
    profiles = await ProfileService(session).list_profiles(current_user.id)
    return [ProfileSummaryOut.model_validate(p) for p in profiles]


@router.post("", response_model=ProfileDetailOut, status_code=status.HTTP_201_CREATED)
async def create_profile(
    payload: ProfileCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ProfileDetailOut:
    """Create a new role-targeted profile."""
    profile = await ProfileService(session).create_profile(user_id=current_user.id, payload=payload)
    return ProfileDetailOut.model_validate(profile)


@router.get("/{profile_id}", response_model=ProfileDetailOut)
async def get_profile(
    profile_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ProfileDetailOut:
    """Fetch full details of an owned profile."""
    profile = await ProfileService(session).get_profile(
        user_id=current_user.id, profile_id=profile_id
    )
    return ProfileDetailOut.model_validate(profile)


@router.patch("/{profile_id}", response_model=ProfileDetailOut)
async def update_profile(
    profile_id: uuid.UUID,
    payload: ProfileUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ProfileDetailOut:
    """Update an owned profile."""
    profile = await ProfileService(session).update_profile(
        user_id=current_user.id, profile_id=profile_id, payload=payload
    )
    return ProfileDetailOut.model_validate(profile)


@router.delete("/{profile_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_profile(
    profile_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> None:
    """Delete an owned profile."""
    await ProfileService(session).delete_profile(user_id=current_user.id, profile_id=profile_id)


@router.post("/{profile_id}/skills", response_model=SkillOut, status_code=status.HTTP_201_CREATED)
async def add_skill(
    profile_id: uuid.UUID,
    payload: SkillCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> SkillOut:
    """Attach a technical or soft skill to an owned profile."""
    skill = await ProfileService(session).add_skill(
        user_id=current_user.id, profile_id=profile_id, payload=payload
    )
    return SkillOut.model_validate(skill)


@router.delete("/{profile_id}/skills/{skill_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_skill(
    profile_id: uuid.UUID,
    skill_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> None:
    """Remove a skill from an owned profile."""
    await ProfileService(session).delete_skill(
        user_id=current_user.id, profile_id=profile_id, skill_id=skill_id
    )


@router.post(
    "/{profile_id}/experiences",
    response_model=ExperienceOut,
    status_code=status.HTTP_201_CREATED,
)
async def add_experience(
    profile_id: uuid.UUID,
    payload: ExperienceCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ExperienceOut:
    """Add a work, internship, or volunteering experience entry to an owned profile."""
    exp = await ProfileService(session).add_experience(
        user_id=current_user.id, profile_id=profile_id, payload=payload
    )
    return ExperienceOut.model_validate(exp)


@router.delete("/{profile_id}/experiences/{experience_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_experience(
    profile_id: uuid.UUID,
    experience_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> None:
    """Delete an experience entry from an owned profile."""
    await ProfileService(session).delete_experience(
        user_id=current_user.id, profile_id=profile_id, experience_id=experience_id
    )


@router.post(
    "/{profile_id}/projects", response_model=ProjectOut, status_code=status.HTTP_201_CREATED
)
async def add_project(
    profile_id: uuid.UUID,
    payload: ProjectCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ProjectOut:
    """Add a project entry to an owned profile."""
    proj = await ProfileService(session).add_project(
        user_id=current_user.id, profile_id=profile_id, payload=payload
    )
    return ProjectOut.model_validate(proj)


@router.delete("/{profile_id}/projects/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(
    profile_id: uuid.UUID,
    project_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> None:
    """Delete a project entry from an owned profile."""
    await ProfileService(session).delete_project(
        user_id=current_user.id, profile_id=profile_id, project_id=project_id
    )


@router.post(
    "/{profile_id}/educations",
    response_model=EducationOut,
    status_code=status.HTTP_201_CREATED,
)
async def add_education(
    profile_id: uuid.UUID,
    payload: EducationCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> EducationOut:
    """Add an education entry to an owned profile."""
    edu = await ProfileService(session).add_education(
        user_id=current_user.id, profile_id=profile_id, payload=payload
    )
    return EducationOut.model_validate(edu)


@router.delete("/{profile_id}/educations/{education_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_education(
    profile_id: uuid.UUID,
    education_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> None:
    """Delete an education entry from an owned profile."""
    await ProfileService(session).delete_education(
        user_id=current_user.id, profile_id=profile_id, education_id=education_id
    )


@router.post(
    "/{profile_id}/certifications",
    response_model=CertificationOut,
    status_code=status.HTTP_201_CREATED,
)
async def add_certification(
    profile_id: uuid.UUID,
    payload: CertificationCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> CertificationOut:
    """Add a certification entry to an owned profile."""
    cert = await ProfileService(session).add_certification(
        user_id=current_user.id, profile_id=profile_id, payload=payload
    )
    return CertificationOut.model_validate(cert)


@router.delete(
    "/{profile_id}/certifications/{certification_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_certification(
    profile_id: uuid.UUID,
    certification_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> None:
    """Delete a certification entry from an owned profile."""
    await ProfileService(session).delete_certification(
        user_id=current_user.id, profile_id=profile_id, certification_id=certification_id
    )


@router.post(
    "/{profile_id}/achievements",
    response_model=AchievementOut,
    status_code=status.HTTP_201_CREATED,
)
async def add_achievement(
    profile_id: uuid.UUID,
    payload: AchievementCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> AchievementOut:
    """Add an achievement entry to an owned profile."""
    item = await ProfileService(session).add_achievement(
        user_id=current_user.id, profile_id=profile_id, payload=payload
    )
    return AchievementOut.model_validate(item)


@router.delete(
    "/{profile_id}/achievements/{achievement_id}", status_code=status.HTTP_204_NO_CONTENT
)
async def delete_achievement(
    profile_id: uuid.UUID,
    achievement_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> None:
    """Delete an achievement entry from an owned profile."""
    await ProfileService(session).delete_achievement(
        user_id=current_user.id, profile_id=profile_id, achievement_id=achievement_id
    )


@router.post(
    "/{profile_id}/languages",
    response_model=LanguageOut,
    status_code=status.HTTP_201_CREATED,
)
async def add_language(
    profile_id: uuid.UUID,
    payload: LanguageCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> LanguageOut:
    """Add a spoken/written language entry to an owned profile."""
    lang = await ProfileService(session).add_language(
        user_id=current_user.id, profile_id=profile_id, payload=payload
    )
    return LanguageOut.model_validate(lang)


@router.delete("/{profile_id}/languages/{language_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_language(
    profile_id: uuid.UUID,
    language_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> None:
    """Delete a language entry from an owned profile."""
    await ProfileService(session).delete_language(
        user_id=current_user.id, profile_id=profile_id, language_id=language_id
    )
