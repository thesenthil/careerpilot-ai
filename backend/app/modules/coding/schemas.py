"""Pydantic schemas for Coding Runtimes, Catalog, Judging, Drafts & Submissions."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.adapters.execution.gateway import ExecutionLanguage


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


class CodingTopicOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    slug: str
    name: str
    category: str
    sort_order: int
    description: str
    total_problems: int = 0
    solved_problems: int = 0


class CodingProblemSummaryOut(BaseModel):
    id: uuid.UUID
    slug: str
    title: str
    difficulty: str
    primary_topic_slug: str
    topic_tags: list[str]
    expected_time_complexity: str
    expected_space_complexity: str
    source_type: str
    verification_status: str
    is_assessment_eligible: bool
    is_solved: bool = False


class ProblemListOut(BaseModel):
    items: list[CodingProblemSummaryOut]
    total: int
    limit: int
    offset: int


class PublicTestCaseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    sort_order: int
    input_data: str
    expected_output: str
    explanation: str


class DraftOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    language: str
    source_code: str
    custom_stdin: str
    updated_at: datetime


class CodingProblemDetailOut(BaseModel):
    id: uuid.UUID
    slug: str
    title: str
    difficulty: str
    primary_topic_slug: str
    topic_tags: list[str]
    statement_md: str
    input_format_md: str
    output_format_md: str
    constraints_md: str
    examples_json: list[dict[str, Any]]
    expected_time_complexity: str
    expected_space_complexity: str
    hints_level1_to_4: list[str]
    source_type: str
    verification_status: str
    is_assessment_eligible: bool
    current_version_number: int
    starters_by_language: dict[str, str]
    public_test_cases: list[PublicTestCaseOut]
    hidden_test_count: int
    drafts: list[DraftOut] = Field(default_factory=list)
    is_solved: bool = False


class RevealSolutionRequest(BaseModel):
    confirm_reveal: bool = True
    language: ExecutionLanguage = "python"
    assessment_attempt_id: uuid.UUID | None = None


class RevealSolutionOut(BaseModel):
    problem_id: uuid.UUID
    language: str
    source_code: str
    editorial_md: str
    full_hints: list[str]


class SaveDraftRequest(BaseModel):
    language: ExecutionLanguage
    source_code: str = Field(max_length=65_536)
    custom_stdin: str = Field(default="", max_length=32_768)


class RunCodeRequest(BaseModel):
    mode: Literal["public", "custom"] = "public"
    language: ExecutionLanguage
    source_code: str = Field(min_length=1, max_length=65_536)
    custom_stdin: str = Field(default="", max_length=32_768)


class SubmitSolutionRequest(BaseModel):
    language: ExecutionLanguage
    source_code: str = Field(min_length=1, max_length=65_536)
    assessment_attempt_id: uuid.UUID | None = None


class CodingSubmissionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    problem_id: uuid.UUID
    problem_version_number: int
    assessment_attempt_id: uuid.UUID | None
    language: str
    runtime_version: str
    source_code: str
    submission_kind: str
    status: str
    public_results_json: list[dict[str, Any]]
    hidden_passed_count: int
    hidden_total_count: int
    runtime_ms: float | None
    memory_kb: int | None
    stdout_excerpt: str
    stderr_excerpt: str
    compile_error: str
    summary_text: str = ""
    created_at: datetime
