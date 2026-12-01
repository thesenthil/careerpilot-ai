"""User-scoped repository for profiles and nested evidence entities (zero IDOR)."""

import uuid
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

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


class ProfileRepository:
    """Every method filters explicitly by user_id to guarantee tenant isolation."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_profiles(self, user_id: uuid.UUID) -> list[Profile]:
        """List all profiles owned by user_id."""
        stmt = (
            select(Profile)
            .where(Profile.user_id == user_id)
            .order_by(Profile.is_default.desc(), Profile.created_at.asc())
        )
        result = await self._session.scalars(stmt)
        return list(result.all())

    async def get_profile(self, *, user_id: uuid.UUID, profile_id: uuid.UUID) -> Profile | None:
        """Fetch a single profile with all nested relations, scoped by user_id."""
        stmt = (
            select(Profile)
            .where(Profile.id == profile_id, Profile.user_id == user_id)
            .options(
                selectinload(Profile.skills),
                selectinload(Profile.experiences),
                selectinload(Profile.projects),
                selectinload(Profile.educations),
                selectinload(Profile.certifications),
                selectinload(Profile.achievements),
                selectinload(Profile.languages),
            )
        )
        return await self._session.scalar(stmt)

    async def create_profile(
        self,
        *,
        user_id: uuid.UUID,
        name: str,
        is_default: bool,
        headline: str,
        summary: str,
        contact_json: dict[str, Any],
        career_preferences_json: dict[str, Any] | None = None,
        target_roles: list[str],
        experience_level: str,
    ) -> Profile:
        """Create a profile owned by user_id."""
        if is_default:
            await self._clear_default_flag(user_id)

        profile = Profile(
            user_id=user_id,
            name=name.strip(),
            is_default=is_default,
            headline=headline.strip(),
            summary=summary.strip(),
            contact_json=contact_json,
            career_preferences_json=career_preferences_json or {},
            target_roles=target_roles,
            experience_level=experience_level,
        )
        self._session.add(profile)
        await self._session.flush()
        loaded = await self.get_profile(user_id=user_id, profile_id=profile.id)
        assert loaded is not None
        return loaded

    async def _clear_default_flag(self, user_id: uuid.UUID) -> None:
        stmt = update(Profile).where(Profile.user_id == user_id).values(is_default=False)
        await self._session.execute(stmt)

    async def delete_profile(self, profile: Profile) -> None:
        """Delete an owned profile."""
        await self._session.delete(profile)
        await self._session.flush()

    async def add_skill(
        self,
        *,
        profile_id: uuid.UUID,
        name: str,
        skill_type: str,
        category: str,
        proficiency: int,
    ) -> ProfileSkill:
        """Attach a skill to an already ownership-verified profile."""
        skill = ProfileSkill(
            profile_id=profile_id,
            name=name.strip(),
            skill_type=skill_type,
            category=category.strip(),
            proficiency=proficiency,
            evidence_source="manual",
            verified=False,
        )
        self._session.add(skill)
        await self._session.flush()
        return skill

    async def get_skill_for_user(
        self, *, user_id: uuid.UUID, profile_id: uuid.UUID, skill_id: uuid.UUID
    ) -> ProfileSkill | None:
        """Fetch a skill only if its parent profile belongs to user_id."""
        stmt = (
            select(ProfileSkill)
            .join(Profile, ProfileSkill.profile_id == Profile.id)
            .where(
                ProfileSkill.id == skill_id,
                ProfileSkill.profile_id == profile_id,
                Profile.user_id == user_id,
            )
        )
        return await self._session.scalar(stmt)

    async def add_experience(
        self,
        *,
        profile_id: uuid.UUID,
        payload: dict[str, object],
    ) -> Experience:
        """Add an experience entry to an ownership-verified profile."""
        exp = Experience(profile_id=profile_id, **payload)
        self._session.add(exp)
        await self._session.flush()
        return exp

    async def get_experience_for_user(
        self, *, user_id: uuid.UUID, profile_id: uuid.UUID, experience_id: uuid.UUID
    ) -> Experience | None:
        """Fetch an experience entry only if its parent profile belongs to user_id."""
        stmt = (
            select(Experience)
            .join(Profile, Experience.profile_id == Profile.id)
            .where(
                Experience.id == experience_id,
                Experience.profile_id == profile_id,
                Profile.user_id == user_id,
            )
        )
        return await self._session.scalar(stmt)

    async def add_project(self, *, profile_id: uuid.UUID, payload: dict[str, object]) -> Project:
        """Add a project entry to an ownership-verified profile."""
        project = Project(profile_id=profile_id, **payload)
        self._session.add(project)
        await self._session.flush()
        return project

    async def get_project_for_user(
        self, *, user_id: uuid.UUID, profile_id: uuid.UUID, project_id: uuid.UUID
    ) -> Project | None:
        """Fetch a project entry only if its parent profile belongs to user_id."""
        stmt = (
            select(Project)
            .join(Profile, Project.profile_id == Profile.id)
            .where(
                Project.id == project_id,
                Project.profile_id == profile_id,
                Profile.user_id == user_id,
            )
        )
        return await self._session.scalar(stmt)

    async def add_education(
        self, *, profile_id: uuid.UUID, payload: dict[str, object]
    ) -> Education:
        """Add an education entry to an ownership-verified profile."""
        education = Education(profile_id=profile_id, **payload)
        self._session.add(education)
        await self._session.flush()
        return education

    async def get_education_for_user(
        self, *, user_id: uuid.UUID, profile_id: uuid.UUID, education_id: uuid.UUID
    ) -> Education | None:
        """Fetch an education entry only if its parent profile belongs to user_id."""
        stmt = (
            select(Education)
            .join(Profile, Education.profile_id == Profile.id)
            .where(
                Education.id == education_id,
                Education.profile_id == profile_id,
                Profile.user_id == user_id,
            )
        )
        return await self._session.scalar(stmt)

    async def add_certification(
        self, *, profile_id: uuid.UUID, payload: dict[str, object]
    ) -> Certification:
        """Add a certification entry to an ownership-verified profile."""
        cert = Certification(profile_id=profile_id, **payload)
        self._session.add(cert)
        await self._session.flush()
        return cert

    async def get_certification_for_user(
        self, *, user_id: uuid.UUID, profile_id: uuid.UUID, certification_id: uuid.UUID
    ) -> Certification | None:
        """Fetch a certification entry only if its parent profile belongs to user_id."""
        stmt = (
            select(Certification)
            .join(Profile, Certification.profile_id == Profile.id)
            .where(
                Certification.id == certification_id,
                Certification.profile_id == profile_id,
                Profile.user_id == user_id,
            )
        )
        return await self._session.scalar(stmt)

    async def add_achievement(
        self, *, profile_id: uuid.UUID, payload: dict[str, object]
    ) -> Achievement:
        """Add an achievement entry to an ownership-verified profile."""
        item = Achievement(profile_id=profile_id, **payload)
        self._session.add(item)
        await self._session.flush()
        return item

    async def get_achievement_for_user(
        self, *, user_id: uuid.UUID, profile_id: uuid.UUID, achievement_id: uuid.UUID
    ) -> Achievement | None:
        """Fetch an achievement entry only if its parent profile belongs to user_id."""
        stmt = (
            select(Achievement)
            .join(Profile, Achievement.profile_id == Profile.id)
            .where(
                Achievement.id == achievement_id,
                Achievement.profile_id == profile_id,
                Profile.user_id == user_id,
            )
        )
        return await self._session.scalar(stmt)

    async def add_language(
        self, *, profile_id: uuid.UUID, name: str, proficiency: str
    ) -> ProfileLanguage:
        """Add a language entry to an ownership-verified profile."""
        lang = ProfileLanguage(profile_id=profile_id, name=name.strip(), proficiency=proficiency)
        self._session.add(lang)
        await self._session.flush()
        return lang

    async def get_language_for_user(
        self, *, user_id: uuid.UUID, profile_id: uuid.UUID, language_id: uuid.UUID
    ) -> ProfileLanguage | None:
        """Fetch a language entry only if its parent profile belongs to user_id."""
        stmt = (
            select(ProfileLanguage)
            .join(Profile, ProfileLanguage.profile_id == Profile.id)
            .where(
                ProfileLanguage.id == language_id,
                ProfileLanguage.profile_id == profile_id,
                Profile.user_id == user_id,
            )
        )
        return await self._session.scalar(stmt)

    async def delete_entity(self, entity: object) -> None:
        """Remove a verified sub-entity."""
        await self._session.delete(entity)
        await self._session.flush()
