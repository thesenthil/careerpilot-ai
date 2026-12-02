"""Pydantic schemas for Coding Runtimes, Worker Health, Catalog, Judging & Assessments."""

from __future__ import annotations

from pydantic import BaseModel


class RuntimeOut(BaseModel):
    language: str
    display_name: str
    monaco_language: str
    judge0_language_id: int
    version_label: str
    is_available: bool
    is_verified: bool
    unavailable_reason: str = ""


class WorkerHealthOut(BaseModel):
    execution_enabled: bool
    worker_configured: bool
    worker_reachable: bool
    worker_provider: str
    sandbox_isolation_mode: str
    max_concurrent: int
    pending_jobs: int
    available_languages: list[str]
    blocker_reason: str = ""
