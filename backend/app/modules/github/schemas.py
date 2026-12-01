"""Pydantic DTOs for GitHub Portfolio Intelligence & Repository Analysis."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class GitHubAnalyzeRequest(BaseModel):
    """Input payload to connect and inspect a public GitHub user or repository URL."""

    github_target: str = Field(min_length=1, max_length=320)
    profile_id: uuid.UUID | None = None
    selected_repos: list[str] = Field(default_factory=list, max_length=15)
    max_repos: int = Field(default=8, ge=1, le=15)


class GitHubRepoSelectionUpdateRequest(BaseModel):
    selected_for_report: bool


class RepoEvidenceItemOut(BaseModel):
    claim: str
    category: str
    confidence_tier: Literal["verified_repository", "inferred_experience"]
    file_path: str
    source_url: str
    snippet: str


class InspectedFileMetaOut(BaseModel):
    path: str
    size_bytes: int
    html_url: str
    injection_flagged: bool = False


class GitHubRepositoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    connection_id: uuid.UUID
    repo_full_name: str
    repo_name: str
    html_url: str
    homepage_url: str
    description: str
    primary_language: str
    languages_json: dict[str, int]
    topics: list[str]
    license_spdx: str
    is_fork: bool
    is_private: bool
    stars_count: int
    forks_count: int
    has_readme: bool
    has_tests: bool
    has_ci: bool
    has_docker: bool
    readme_excerpt: str
    inspected_files_json: list[dict[str, Any]]
    detected_stack_json: dict[str, list[str]]
    architecture_notes_json: list[str]
    security_hygiene_json: list[str]
    documentation_summary_json: dict[str, Any]
    evidence_items_json: list[dict[str, Any]]
    injection_flagged: bool
    selected_for_report: bool
    pushed_at: str | None
    analyzed_at: datetime


class GitHubConnectionSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    profile_id: uuid.UUID | None
    github_username: str
    input_target: str
    profile_url: str
    display_name: str
    bio: str
    avatar_url: str
    public_repos_count: int
    followers_count: int
    following_count: int
    profile_metadata_json: dict[str, Any]
    repo_count: int = 0
    last_synced_at: datetime
    created_at: datetime


class GitHubConnectionDetailOut(GitHubConnectionSummaryOut):
    repositories: list[GitHubRepositoryOut] = Field(default_factory=list)
    repo_notice: str = (
        "Public repository evidence reflects inspected files only; stars and follower counts "
        "are not treated as proof of engineering mastery."
    )


class PortfolioReportGenerateRequest(BaseModel):
    """Input to generate an explainable GitHub Portfolio Readiness report."""

    target_role: str = Field(default="Software Engineer", min_length=2, max_length=160)
    profile_id: uuid.UUID | None = None
    use_ai: bool = True


class PortfolioReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    connection_id: uuid.UUID
    profile_id: uuid.UUID | None
    target_role: str
    readiness_score: int
    category_scores_json: dict[str, int]
    strongest_projects_json: list[dict[str, Any]]
    missing_evidence_json: list[str]
    recommendations_json: dict[str, Any]
    resume_project_suggestions_json: list[dict[str, Any]]
    evidence_breakdown_json: dict[str, list[str]]
    ai_review_summary: str
    generation_mode: str
    score_disclaimer: str
    created_at: datetime


class ApprovedPortfolioProjectInput(BaseModel):
    repo_full_name: str
    project_name: str = Field(min_length=1, max_length=160)
    url: str = Field(default="", max_length=500)
    tech_stack: list[str] = Field(default_factory=list)
    bullets_md: str = Field(default="", max_length=2500)


class PortfolioImportRequest(BaseModel):
    """User-approved repository evidence selected to add into Master Career Profile."""

    profile_id: uuid.UUID
    approved_projects: list[ApprovedPortfolioProjectInput] = Field(default_factory=list)
    approved_skills: list[str] = Field(default_factory=list)


class PortfolioImportResultOut(BaseModel):
    profile_id: uuid.UUID
    added_projects: int
    added_skills: int
    skipped_duplicates: int
    message: str
