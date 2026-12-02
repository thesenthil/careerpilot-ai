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


class RequestHintPayload(BaseModel):
    language: ExecutionLanguage = "python"
    hint_level: int = Field(default=1, ge=1, le=5)
    source_code: str = Field(default="", max_length=65_536)
    use_ai: bool = True
    assessment_attempt_id: uuid.UUID | None = None


class CodingHintOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    problem_id: uuid.UUID
    hint_level: int
    language: str
    hint_text: str
    generation_mode: str
    created_at: datetime


class RequestReviewPayload(BaseModel):
    review_kind: Literal["debug", "review"] = "review"
    language: ExecutionLanguage = "python"
    source_code: str = Field(min_length=1, max_length=65_536)
    submission_id: uuid.UUID | None = None
    use_ai: bool = True
    assessment_attempt_id: uuid.UUID | None = None


class CodingReviewIssueOut(BaseModel):
    severity: str
    title: str
    explanation: str
    line_hint: str = ""


class CodingReviewOut(BaseModel):
    id: uuid.UUID
    problem_id: uuid.UUID
    submission_id: uuid.UUID | None
    review_kind: str
    summary_md: str
    estimated_time_complexity: str = ""
    estimated_space_complexity: str = ""
    complexity_note: str = ""
    issues: list[CodingReviewIssueOut] = Field(default_factory=list)
    suggested_patch: str
    concepts_to_revise: list[str] = Field(default_factory=list)
    generation_mode: str
    created_at: datetime


class GenerateProblemPayload(BaseModel):
    topic_slug: str = Field(default="arrays", min_length=2, max_length=60)
    difficulty: Literal["easy", "medium", "hard"] = "medium"
    focus_concept: str = Field(default="", max_length=120)
    target_role: str = Field(default="", max_length=120)


class VerifyProblemOut(BaseModel):
    problem_id: uuid.UUID
    verification_status: str
    is_assessment_eligible: bool
    passed_tests: int
    total_tests: int
    worker_reachable: bool
    message: str


class SQLChallengeSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    slug: str
    title: str
    difficulty: str
    category: str
    dataset_key: str
    sort_order: int


class SQLChallengeDetailOut(BaseModel):
    id: uuid.UUID
    slug: str
    title: str
    difficulty: str
    category: str
    dataset_key: str
    schema_sql: str
    seed_preview_sql: str
    prompt_md: str
    expected_columns: list[str]
    order_matters: bool
    hint_text: str


class SQLExecuteRequest(BaseModel):
    query_sql: str = Field(min_length=1, max_length=8_192)


class SQLExecuteOut(BaseModel):
    challenge_id: uuid.UUID
    status: Literal["passed", "wrong_result", "sql_error", "security_blocked", "query_timeout"]
    passed: bool
    columns: list[str] = Field(default_factory=list)
    rows: list[list[Any]] = Field(default_factory=list)
    row_count: int = 0
    truncated: bool = False
    runtime_ms: float = 0.0
    feedback: str = ""


class SQLRevealOut(BaseModel):
    challenge_id: uuid.UUID
    expected_query_sql: str
    explanation_md: str


class PracticeQuestionOut(BaseModel):
    id: uuid.UUID
    topic: str
    question_type: str
    difficulty: str
    prompt_md: str
    code_snippet: str
    options: list[str]


class PracticeTrackOut(BaseModel):
    id: uuid.UUID
    slug: str
    title: str
    track_type: str
    description: str
    disclaimer: str
    question_count: int


class PracticeTrackDetailOut(PracticeTrackOut):
    questions: list[PracticeQuestionOut] = Field(default_factory=list)


class PlacementAnswerItem(BaseModel):
    question_id: uuid.UUID
    selected_index: int = Field(ge=0, le=10)


class PlacementEvaluateRequest(BaseModel):
    answers: list[PlacementAnswerItem] = Field(min_length=1, max_length=100)


class PlacementQuestionResultOut(BaseModel):
    question_id: uuid.UUID
    correct: bool
    selected_index: int
    correct_index: int
    explanation_md: str


class PlacementEvaluateOut(BaseModel):
    track_slug: str
    total_answered: int
    correct_count: int
    score_pct: float
    results: list[PlacementQuestionResultOut]


class AssessmentCreateRequest(BaseModel):
    title: str = Field(min_length=3, max_length=160)
    duration_minutes: int = Field(default=45, ge=10, le=180)
    problem_count: int = Field(default=3, ge=1, le=6)
    topics: list[str] = Field(default_factory=list, max_length=6)
    difficulties: list[Literal["easy", "medium", "hard"]] = Field(
        default_factory=list, max_length=3
    )
    allow_ai_hints: bool = False


class AssessmentDefinitionOut(BaseModel):
    id: uuid.UUID
    title: str
    mode: str
    duration_minutes: int
    allow_ai_hints: bool
    problem_count: int
    disclaimer: str
    is_custom: bool


class AssessmentAutosaveRequest(BaseModel):
    problem_id: uuid.UUID
    language: ExecutionLanguage
    source_code: str = Field(max_length=65_536)


class AssessmentAttemptOut(BaseModel):
    attempt_id: uuid.UUID
    assessment_id: uuid.UUID
    title: str
    status: str
    allow_ai_hints: bool
    started_at: datetime
    expires_at: datetime
    completed_at: datetime | None
    remaining_seconds: int
    score_pct: float
    assigned_problem_ids: list[str]
    accepted_problem_ids: list[str] = Field(default_factory=list)
    autosave_state_json: dict[str, str] = Field(default_factory=dict)
    disclaimer: str


class AdaptiveRecommendationItem(BaseModel):
    topic_slug: str
    problem_id: uuid.UUID | None = None
    problem_title: str = ""
    difficulty: str = ""
    priority: Literal["high", "medium", "low"]
    reason: str
    evidence_source: str


class AdaptiveRecommendationsOut(BaseModel):
    recommendations: list[AdaptiveRecommendationItem]
    linked_skill_gaps: list[str] = Field(default_factory=list)


class AddToRoadmapRequest(BaseModel):
    topic_slug: str = Field(min_length=2, max_length=60)
    title: str = Field(min_length=3, max_length=220)
    description: str = Field(default="", max_length=1000)
    estimated_minutes: int = Field(default=45, ge=10, le=300)
    roadmap_id: uuid.UUID | None = None


class AddToRoadmapOut(BaseModel):
    roadmap_id: uuid.UUID
    task_id: uuid.UUID
    title: str
    message: str


class TopicAnalyticsItem(BaseModel):
    slug: str
    name: str
    solved: int
    total: int
    accepted_submissions: int
    total_submissions: int
    readiness_estimate: float


class DifficultyBreakdownItem(BaseModel):
    difficulty: str
    solved: int
    total: int


class ActivityDayItem(BaseModel):
    date: str
    events: int
    accepted: int


class CodingAnalyticsOut(BaseModel):
    overall_readiness: float
    total_problems_solved: int
    total_curated_problems: int
    total_judged_submissions: int
    accepted_judged_submissions: int
    sql_solved_count: int
    placement_quizzes_taken: int
    assessments_completed: int
    language_counts: dict[str, int]
    difficulty_breakdown: list[DifficultyBreakdownItem]
    topic_mastery: list[TopicAnalyticsItem]
    activity_heatmap: list[ActivityDayItem]
    formula_explanation: str
