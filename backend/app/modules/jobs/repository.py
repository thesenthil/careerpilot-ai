"""User-scoped repository for JobPostings and JDDecodings."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import cast, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.modules.jobs.models import JDDecoding, JobPosting


class JobsRepository:
    """Enforces user_id scoping on every job & decoding query (zero IDOR)."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_jobs(
        self,
        *,
        user_id: uuid.UUID,
        q: str = "",
        saved_only: bool = False,
        work_mode: str = "",
        employment_type: str = "",
        india_friendly: bool = False,
        fresher_friendly: bool = False,
        with_decoding: bool = False,
    ) -> list[JobPosting]:
        stmt = (
            select(JobPosting)
            .where(JobPosting.user_id == user_id)
            .order_by(JobPosting.fetched_at.desc())
        )
        if with_decoding:
            stmt = stmt.options(selectinload(JobPosting.decoding))
        if saved_only:
            stmt = stmt.where(JobPosting.is_saved.is_(True))
        if work_mode:
            stmt = stmt.where(JobPosting.work_mode == work_mode)
        if employment_type:
            stmt = stmt.where(JobPosting.employment_type == employment_type)
        if india_friendly:
            stmt = stmt.where(JobPosting.is_india_friendly.is_(True))
        if fresher_friendly:
            stmt = stmt.where(JobPosting.is_fresher_friendly.is_(True))

        rows = list((await self._session.scalars(stmt)).all())
        if q.strip():
            needle = q.strip().lower()
            rows = [
                r
                for r in rows
                if needle in r.title.lower()
                or needle in r.company.lower()
                or needle in r.location.lower()
                or needle in r.raw_description.lower()
            ]
        return rows

    async def rank_by_pgvector(
        self, *, user_id: uuid.UUID, query_vector: list[float], limit: int = 20
    ) -> dict[uuid.UUID, float]:
        """Use PostgreSQL pgvector cosine_distance (<=>) when running on Postgres."""
        bind = self._session.get_bind()
        if bind.dialect.name != "postgresql":
            return {}
        distance_expr = cast(JobPosting.embedding, Vector(384)).cosine_distance(query_vector)
        stmt = (
            select(JobPosting.id, (1.0 - distance_expr).label("sim"))
            .where(JobPosting.user_id == user_id, JobPosting.embedding.is_not(None))
            .order_by(distance_expr.asc())
            .limit(limit)
        )
        res = await self._session.execute(stmt)
        return {row[0]: max(0.0, min(1.0, float(row[1] or 0.0))) for row in res.all()}

    async def get_jobs_by_ids(
        self, *, user_id: uuid.UUID, job_ids: list[uuid.UUID]
    ) -> list[JobPosting]:
        stmt = (
            select(JobPosting)
            .where(JobPosting.user_id == user_id, JobPosting.id.in_(job_ids))
            .options(selectinload(JobPosting.decoding))
        )
        return list((await self._session.scalars(stmt)).all())

    async def get_job(self, *, user_id: uuid.UUID, job_id: uuid.UUID) -> JobPosting | None:
        stmt = (
            select(JobPosting)
            .where(JobPosting.id == job_id, JobPosting.user_id == user_id)
            .options(selectinload(JobPosting.decoding))
            .execution_options(populate_existing=True)
        )
        return await self._session.scalar(stmt)

    async def get_by_dedupe_hash(
        self, *, user_id: uuid.UUID, dedupe_hash: str
    ) -> JobPosting | None:
        stmt = (
            select(JobPosting)
            .where(JobPosting.user_id == user_id, JobPosting.dedupe_hash == dedupe_hash)
            .options(selectinload(JobPosting.decoding))
        )
        return await self._session.scalar(stmt)

    async def upsert_job(self, job: JobPosting) -> JobPosting:
        existing = await self.get_by_dedupe_hash(
            user_id=job.user_id, dedupe_hash=job.dedupe_hash
        )
        if existing is not None:
            existing.fetched_at = datetime.now(UTC)
            if job.raw_description and len(job.raw_description) > len(existing.raw_description):
                existing.raw_description = job.raw_description
            if job.apply_url and not existing.apply_url:
                existing.apply_url = job.apply_url
            if job.embedding is not None:
                existing.embedding = job.embedding
            await self._session.flush()
            return existing
        self._session.add(job)
        await self._session.flush()
        return job

    async def upsert_decoding(self, decoding: JDDecoding) -> JDDecoding:
        stmt = select(JDDecoding).where(
            JDDecoding.job_posting_id == decoding.job_posting_id,
            JDDecoding.user_id == decoding.user_id,
        )
        existing = await self._session.scalar(stmt)
        if existing is not None:
            existing.required_skills = decoding.required_skills
            existing.preferred_skills = decoding.preferred_skills
            existing.experience_years_min = decoding.experience_years_min
            existing.experience_years_max = decoding.experience_years_max
            existing.seniority_label = decoding.seniority_label
            existing.eligibility_summary = decoding.eligibility_summary
            existing.education_requirements = decoding.education_requirements
            existing.salary_info = decoding.salary_info
            existing.responsibilities = decoding.responsibilities
            existing.terminology_explained = decoding.terminology_explained
            existing.interview_topics = decoding.interview_topics
            existing.red_flags = decoding.red_flags
            existing.decode_method = decoding.decode_method
            existing.ai_notice = decoding.ai_notice
            existing.decoded_at = datetime.now(UTC)
            await self._session.flush()
            return existing
        self._session.add(decoding)
        await self._session.flush()
        return decoding

    async def delete_job(self, job: JobPosting) -> None:
        await self._session.delete(job)
        await self._session.flush()
