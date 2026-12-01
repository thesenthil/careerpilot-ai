"""Business logic for candidate profiles and evidence entries."""

import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError
from app.modules.profile.models import (
    Achievement,
    Certification,
    Education,
    Experience,
    Profile,
    ProfileLanguage,
    ProfileSkill,
    Project,
)
from app.modules.profile.repository import ProfileRepository
from app.modules.profile.schemas import (
    AchievementCreate,
    CertificationCreate,
    EducationCreate,
    ExperienceCreate,
    LanguageCreate,
    ProfileCreate,
    ProfileUpdate,
    ProjectCreate,
    SkillCreate,
)


class ProfileService:
    """Coordinates user-owned profile and evidence mutations."""

    def __init__(self, session: AsyncSession) -> None:
        self._repo = ProfileRepository(session)
        self._session = session

    async def list_profiles(self, user_id: uuid.UUID) -> list[Profile]:
        return await self._repo.list_profiles(user_id)

    async def get_profile(self, *, user_id: uuid.UUID, profile_id: uuid.UUID) -> Profile:
        profile = await self._repo.get_profile(user_id=user_id, profile_id=profile_id)
        if profile is None:
            raise NotFoundError("Profile not found.")
        return profile

    async def create_profile(self, *, user_id: uuid.UUID, payload: ProfileCreate) -> Profile:
        existing = await self._repo.list_profiles(user_id)
        is_default = payload.is_default or len(existing) == 0
        return await self._repo.create_profile(
            user_id=user_id,
            name=payload.name,
            is_default=is_default,
            headline=payload.headline,
            summary=payload.summary,
            contact_json=payload.contact_json.model_dump(),
            career_preferences_json=payload.career_preferences_json.model_dump(),
            target_roles=payload.target_roles,
            experience_level=payload.experience_level,
        )

    async def update_profile(
        self, *, user_id: uuid.UUID, profile_id: uuid.UUID, payload: ProfileUpdate
    ) -> Profile:
        profile = await self.get_profile(user_id=user_id, profile_id=profile_id)
        if payload.is_default:
            await self._repo._clear_default_flag(user_id)
            profile.is_default = True
        elif payload.is_default is False:
            profile.is_default = False

        if payload.name is not None:
            profile.name = payload.name.strip()
        if payload.headline is not None:
            profile.headline = payload.headline.strip()
        if payload.summary is not None:
            profile.summary = payload.summary.strip()
        if payload.contact_json is not None:
            profile.contact_json = payload.contact_json.model_dump()
        if payload.career_preferences_json is not None:
            profile.career_preferences_json = payload.career_preferences_json.model_dump()
        if payload.target_roles is not None:
            profile.target_roles = payload.target_roles
        if payload.experience_level is not None:
            profile.experience_level = payload.experience_level

        await self._session.flush()
        return await self.get_profile(user_id=user_id, profile_id=profile.id)

    async def delete_profile(self, *, user_id: uuid.UUID, profile_id: uuid.UUID) -> None:
        profile = await self.get_profile(user_id=user_id, profile_id=profile_id)
        await self._repo.delete_profile(profile)

    async def add_skill(
        self, *, user_id: uuid.UUID, profile_id: uuid.UUID, payload: SkillCreate
    ) -> ProfileSkill:
        profile = await self.get_profile(user_id=user_id, profile_id=profile_id)
        try:
            return await self._repo.add_skill(
                profile_id=profile.id,
                name=payload.name,
                skill_type=payload.skill_type,
                category=payload.category,
                proficiency=payload.proficiency,
            )
        except IntegrityError as exc:
            raise ConflictError(f"Skill '{payload.name}' already exists on this profile.") from exc

    async def delete_skill(
        self, *, user_id: uuid.UUID, profile_id: uuid.UUID, skill_id: uuid.UUID
    ) -> None:
        skill = await self._repo.get_skill_for_user(
            user_id=user_id, profile_id=profile_id, skill_id=skill_id
        )
        if skill is None:
            raise NotFoundError("Skill not found.")
        await self._repo.delete_entity(skill)

    async def add_experience(
        self, *, user_id: uuid.UUID, profile_id: uuid.UUID, payload: ExperienceCreate
    ) -> Experience:
        profile = await self.get_profile(user_id=user_id, profile_id=profile_id)
        data = payload.model_dump()
        if data["entry_type"] == "internship":
            data["is_internship"] = True
        elif data["is_internship"]:
            data["entry_type"] = "internship"
        if data["entry_type"] == "volunteering":
            data["is_volunteering"] = True
        elif data["is_volunteering"]:
            data["entry_type"] = "volunteering"
        return await self._repo.add_experience(profile_id=profile.id, payload=data)

    async def delete_experience(
        self, *, user_id: uuid.UUID, profile_id: uuid.UUID, experience_id: uuid.UUID
    ) -> None:
        exp = await self._repo.get_experience_for_user(
            user_id=user_id, profile_id=profile_id, experience_id=experience_id
        )
        if exp is None:
            raise NotFoundError("Experience not found.")
        await self._repo.delete_entity(exp)

    async def add_project(
        self, *, user_id: uuid.UUID, profile_id: uuid.UUID, payload: ProjectCreate
    ) -> Project:
        profile = await self.get_profile(user_id=user_id, profile_id=profile_id)
        return await self._repo.add_project(
            profile_id=profile.id,
            payload=payload.model_dump(),
        )

    async def delete_project(
        self, *, user_id: uuid.UUID, profile_id: uuid.UUID, project_id: uuid.UUID
    ) -> None:
        project = await self._repo.get_project_for_user(
            user_id=user_id, profile_id=profile_id, project_id=project_id
        )
        if project is None:
            raise NotFoundError("Project not found.")
        await self._repo.delete_entity(project)

    async def add_education(
        self, *, user_id: uuid.UUID, profile_id: uuid.UUID, payload: EducationCreate
    ) -> Education:
        profile = await self.get_profile(user_id=user_id, profile_id=profile_id)
        return await self._repo.add_education(
            profile_id=profile.id,
            payload=payload.model_dump(),
        )

    async def delete_education(
        self, *, user_id: uuid.UUID, profile_id: uuid.UUID, education_id: uuid.UUID
    ) -> None:
        edu = await self._repo.get_education_for_user(
            user_id=user_id, profile_id=profile_id, education_id=education_id
        )
        if edu is None:
            raise NotFoundError("Education not found.")
        await self._repo.delete_entity(edu)

    async def add_certification(
        self, *, user_id: uuid.UUID, profile_id: uuid.UUID, payload: CertificationCreate
    ) -> Certification:
        profile = await self.get_profile(user_id=user_id, profile_id=profile_id)
        return await self._repo.add_certification(
            profile_id=profile.id,
            payload=payload.model_dump(),
        )

    async def delete_certification(
        self, *, user_id: uuid.UUID, profile_id: uuid.UUID, certification_id: uuid.UUID
    ) -> None:
        cert = await self._repo.get_certification_for_user(
            user_id=user_id, profile_id=profile_id, certification_id=certification_id
        )
        if cert is None:
            raise NotFoundError("Certification not found.")
        await self._repo.delete_entity(cert)

    async def add_achievement(
        self, *, user_id: uuid.UUID, profile_id: uuid.UUID, payload: AchievementCreate
    ) -> Achievement:
        profile = await self.get_profile(user_id=user_id, profile_id=profile_id)
        return await self._repo.add_achievement(
            profile_id=profile.id,
            payload=payload.model_dump(),
        )

    async def delete_achievement(
        self, *, user_id: uuid.UUID, profile_id: uuid.UUID, achievement_id: uuid.UUID
    ) -> None:
        item = await self._repo.get_achievement_for_user(
            user_id=user_id, profile_id=profile_id, achievement_id=achievement_id
        )
        if item is None:
            raise NotFoundError("Achievement not found.")
        await self._repo.delete_entity(item)

    async def add_language(
        self, *, user_id: uuid.UUID, profile_id: uuid.UUID, payload: LanguageCreate
    ) -> ProfileLanguage:
        profile = await self.get_profile(user_id=user_id, profile_id=profile_id)
        try:
            return await self._repo.add_language(
                profile_id=profile.id,
                name=payload.name,
                proficiency=payload.proficiency,
            )
        except IntegrityError as exc:
            raise ConflictError(
                f"Language '{payload.name}' already exists on this profile."
            ) from exc

    async def delete_language(
        self, *, user_id: uuid.UUID, profile_id: uuid.UUID, language_id: uuid.UUID
    ) -> None:
        lang = await self._repo.get_language_for_user(
            user_id=user_id, profile_id=profile_id, language_id=language_id
        )
        if lang is None:
            raise NotFoundError("Language not found.")
        await self._repo.delete_entity(lang)
