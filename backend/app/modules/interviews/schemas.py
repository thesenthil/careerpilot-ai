"""Pydantic v2 DTO schemas for Phase 6 Interview Preparation & Voice Interviewer."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

InterviewType = Literal[
    "hr",
    "behavioral",
    "technical",
    "coding_walkthrough",
    "system_design",
    "project_deep_dive",
    "resume_defense",
    "job_specific",
    "company_focused",
    "campus_placement",
    "internship",
    "full_stack",
    "backend",
    "frontend",
    "data_ml_ai",
    "sql_database",
    "communication_confidence",
    "panel_round",
]
InterviewMode = Literal["text", "voice", "hybrid"]
SessionMode = Literal["guided_practice", "timed_mock", "assessment", "flash_drill"]
FeedbackTiming = Literal["per_turn", "end_only"]
CommunicationStyle = Literal["supportive", "conversational", "concise", "formal", "challenging"]
ExperienceLevel = Literal["intern", "fresher", "entry", "mid", "senior"]
DifficultySetting = Literal["easy", "medium", "hard", "adaptive"]
InterviewLanguage = Literal["en", "hi", "ta"]
SessionStatus = Literal[
    "draft",
    "ready",
    "in_progress",
    "paused",
    "completed",
    "cancelled",
    "interrupted",
    "failed",
]
TurnAction = Literal["answer", "clarify", "skip", "end_early"]


class CategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    slug: str
    name: str
    group_name: str
    sort_order: int
    description: str
    question_count: int = 0


class PersonaOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    slug: str
    name: str
    role_title: str
    default_style: str
    tone_guidance: str
    description: str
    disclaimer: str


class RubricOut(BaseModel):
    id: uuid.UUID
    category_slug: str
    dimensions: list[str]
    hidden_answer_key_notes: str | None = None
    is_hidden_during_assessment: bool


class QuestionSummaryOut(BaseModel):
    id: uuid.UUID
    slug: str
    category_slug: str
    topic: str
    question_type: str
    difficulty: str
    experience_level: str
    relevant_roles: list[str]
    prompt_md: str
    source_label: str
    is_assessment_only: bool
    version_number: int


class QuestionDetailOut(BaseModel):
    id: uuid.UUID
    slug: str
    category_slug: str
    topic: str
    question_type: str
    difficulty: str
    experience_level: str
    relevant_roles: list[str]
    prompt_md: str
    follow_up_prompts: list[str]
    expected_concepts: list[str]
    common_mistakes: list[str]
    educational_explanation: str
    example_answer: str
    rubrics: list[RubricOut] = Field(default_factory=list)
    rubrics_redacted: bool = False
    source_label: str
    is_assessment_only: bool
    version_number: int
    created_at: datetime


class QuestionListOut(BaseModel):
    items: list[QuestionSummaryOut]
    total: int
    limit: int
    offset: int


class CustomQuestionCreateRequest(BaseModel):
    category_slug: str = Field(default="technical", min_length=2, max_length=60)
    topic: str = Field(min_length=2, max_length=120)
    question_type: str = Field(default="technical", min_length=2, max_length=40)
    difficulty: str = Field(default="medium", pattern="^(easy|medium|hard)$")
    experience_level: str = Field(default="entry", pattern="^(intern|fresher|entry|mid|senior)$")
    prompt_md: str = Field(min_length=12, max_length=4000)
    expected_concepts: list[str] = Field(default_factory=list, max_length=12)
    common_mistakes: list[str] = Field(default_factory=list, max_length=12)
    follow_up_prompts: list[str] = Field(default_factory=list, max_length=8)
    educational_explanation: str = Field(default="", max_length=4000)
    example_answer: str = Field(default="", max_length=4000)
    is_assessment_only: bool = False


class ContextPreviewRequest(BaseModel):
    profile_id: uuid.UUID | None = None
    resume_id: uuid.UUID | None = None
    job_posting_id: uuid.UUID | None = None
    application_id: uuid.UUID | None = None
    company_pack_slug: str = Field(default="", max_length=80)
    include_github: bool = True
    include_skill_gaps: bool = True
    use_interview_memory: bool = False


class GroundedContextOut(BaseModel):
    target_role: str
    experience_level: str
    verified_skills: list[str] = Field(default_factory=list)
    experience_highlights: list[str] = Field(default_factory=list)
    project_highlights: list[str] = Field(default_factory=list)
    github_repos: list[str] = Field(default_factory=list)
    resume_highlights: list[str] = Field(default_factory=list)
    job_context_summary: str = ""
    job_required_skills: list[str] = Field(default_factory=list)
    job_interview_topics: list[str] = Field(default_factory=list)
    skill_gaps: list[str] = Field(default_factory=list)
    recalled_memories: list[str] = Field(default_factory=list)
    source_citations: list[str] = Field(default_factory=list)
    consent_status: dict[str, bool] = Field(default_factory=dict)
    privacy_notices: list[str] = Field(default_factory=list)


class SessionCreateRequest(BaseModel):
    interview_type: InterviewType = "technical"
    mode: InterviewMode = "text"
    session_mode: SessionMode = "guided_practice"
    feedback_timing: FeedbackTiming = "per_turn"
    communication_style: CommunicationStyle = "supportive"
    persona_slug: str = Field(default="technical_interviewer", max_length=60)
    target_role: str = Field(default="Software Engineer", min_length=2, max_length=160)
    experience_level: ExperienceLevel = "entry"
    difficulty: DifficultySetting = "adaptive"
    language: InterviewLanguage = "en"
    bilingual_support: bool = True
    duration_minutes: int = Field(default=30, ge=5, le=90)
    question_count: int = Field(default=5, ge=1, le=15)
    categories: list[str] = Field(default_factory=list, max_length=12)
    profile_id: uuid.UUID | None = None
    resume_id: uuid.UUID | None = None
    job_posting_id: uuid.UUID | None = None
    application_id: uuid.UUID | None = None
    company_pack_slug: str = Field(default="", max_length=80)
    include_github: bool = True
    include_skill_gaps: bool = True
    use_interview_memory: bool = False
    record_audio_opt_in: bool = False
    external_speech_opt_in: bool = False
    context_approved: bool = True
    approved_context_overrides: dict[str, Any] | None = None
    auto_start: bool = True


class SessionTurnSubmitRequest(BaseModel):
    answer_text: str = Field(default="", max_length=12000)
    answer_source: Literal["text", "web_speech", "web_speech_edited", "manual_note"] = "text"
    action: TurnAction = "answer"
    client_turn_id: str | None = Field(default=None, max_length=80)
    response_latency_ms: int | None = Field(default=None, ge=0, le=3600000)
    duration_seconds: float | None = Field(default=None, ge=0.0, le=1800.0)
    pause_duration_ms: int | None = Field(default=None, ge=0, le=600000)
    transcript_edited: bool = False


class TurnBookmarkRequest(BaseModel):
    is_bookmarked: bool = True
    bookmark_note: str = Field(default="", max_length=240)


class AnswerEvaluationSummaryOut(BaseModel):
    overall_score_est: float
    dimension_scores: dict[str, float]
    strengths: list[str]
    missing_concepts: list[str]
    incorrect_statements: list[str]
    suggested_improvements: list[str]
    evaluation_mode: str
    disclaimer: str


class InterviewTurnOut(BaseModel):
    id: uuid.UUID
    session_id: uuid.UUID
    turn_index: int
    question_id: uuid.UUID | None
    question_category: str
    question_text: str
    difficulty_tier: int
    adaptive_action: str
    adaptive_reason: str
    candidate_answer_text: str
    answer_source: str
    is_skipped: bool
    is_clarification_request: bool
    is_bookmarked: bool
    bookmark_note: str
    asked_at: datetime
    answered_at: datetime | None
    response_latency_ms: int | None
    evaluation: AnswerEvaluationSummaryOut | None = None


class InterviewSessionOut(BaseModel):
    id: uuid.UUID
    interview_type: str
    mode: str
    session_mode: str
    feedback_timing: str
    communication_style: str
    persona_slug: str
    target_role: str
    experience_level: str
    difficulty: str
    current_difficulty_tier: int
    language: str
    duration_minutes: int
    question_count: int
    status: str
    context_approved: bool
    use_interview_memory: bool
    record_audio_opt_in: bool
    external_speech_opt_in: bool
    company_pack_slug: str
    job_posting_id: uuid.UUID | None
    application_id: uuid.UUID | None
    started_at: datetime | None
    paused_at: datetime | None
    ended_at: datetime | None
    elapsed_seconds: int
    bookmark_count: int
    metadata_json: dict[str, Any]
    context_snapshot_json: dict[str, Any]
    turns: list[InterviewTurnOut] = Field(default_factory=list)
    created_at: datetime


class InterviewSessionSummaryOut(BaseModel):
    id: uuid.UUID
    interview_type: str
    mode: str
    session_mode: str
    target_role: str
    experience_level: str
    difficulty: str
    language: str
    status: str
    question_count: int
    turns_count: int
    elapsed_seconds: int
    bookmark_count: int
    created_at: datetime


class TurnStepResultOut(BaseModel):
    session: InterviewSessionOut
    submitted_turn: InterviewTurnOut
    next_turn: InterviewTurnOut | None = None
    clarification_text: str | None = None
    completed: bool = False
    idempotent_replay: bool = False


class VoiceCapabilityStatusOut(BaseModel):
    stt_provider: str
    tts_provider: str
    gemini_live_enabled: bool
    gemini_live_reason: str
    local_stt_installed: bool
    local_stt_reason: str
    browser_web_speech_client_supported: bool
    supported_languages: list[str]
    vendor_cloud_disclosure: str
    max_audio_upload_bytes: int
    audio_retention_days: int
    user_consents: dict[str, bool] = Field(default_factory=dict)


class AudioArtifactOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    session_id: uuid.UUID
    turn_id: uuid.UUID | None
    mime_type: str
    byte_size: int
    duration_seconds: float | None
    retention_expires_at: datetime
    created_at: datetime


class AudioPurgeOut(BaseModel):
    deleted_count: int


class CompanyPackOut(BaseModel):
    id: uuid.UUID
    slug: str
    company_name: str
    company_type: str
    topics: list[str]
    format_guidance_md: str
    dsa_topics: list[str]
    fundamentals: list[str]
    hr_themes: list[str]
    behavioral_themes: list[str]
    checklist: list[str]
    source_urls: list[dict[str, str]]
    verified_date: str
    disclaimer: str


class StarCoachRequest(BaseModel):
    prompt: str = Field(default="Tell me about a challenging engineering problem.", max_length=400)
    situation: str = Field(default="", max_length=2500)
    task: str = Field(default="", max_length=2500)
    action: str = Field(default="", max_length=4000)
    result: str = Field(default="", max_length=2500)


class StarCoachOut(BaseModel):
    overall_star_score_est: float
    component_scores: dict[str, float]
    strengths: list[str]
    warnings: list[str]
    suggestions: list[str]
    requires_metric_confirmation: bool
    polished_outline: str


class SystemDesignScenarioOut(BaseModel):
    slug: str
    title: str
    difficulty: str
    target_scale: str
    prompt_md: str
    suggested_blocks: list[str]
    key_checklist: list[str]


class SystemDesignCheckRequest(BaseModel):
    scenario_slug: str = Field(min_length=2, max_length=80)
    components: list[str] = Field(default_factory=list, max_length=20)
    connections: list[str] = Field(default_factory=list, max_length=30)
    requirements_notes: str = Field(default="", max_length=3000)
    capacity_notes: str = Field(default="", max_length=2000)
    data_model_notes: str = Field(default="", max_length=3000)
    tradeoffs_notes: str = Field(default="", max_length=3000)


class SystemDesignCheckOut(BaseModel):
    scenario_slug: str
    scenario_title: str
    readiness_estimate: float
    covered_areas: list[str]
    missing_areas: list[str]
    block_count: int
    connection_count: int
    guidance: str


class TurnTranscriptUpdateRequest(BaseModel):
    transcript_text: str = Field(min_length=1, max_length=12000)


class SpeechMetricOut(BaseModel):
    id: uuid.UUID
    turn_id: uuid.UUID
    duration_seconds: float | None
    word_count: int
    estimated_wpm: float | None
    filler_word_count: int
    filler_words: dict[str, int]
    repeated_phrases: list[str]
    pause_duration_ms: int | None
    response_latency_ms: int | None
    transcript_edited: bool
    measurement_source: str
    methodology_note: str


class ReplayEventOut(BaseModel):
    id: uuid.UUID
    event_type: str
    turn_id: uuid.UUID | None
    payload: dict[str, Any]
    created_at: datetime


class InterviewReplayOut(BaseModel):
    session: InterviewSessionOut
    speech_metrics: list[SpeechMetricOut]
    events: list[ReplayEventOut]
    audio_artifact_count: int
    report_summary_md: str
    technical_score_est: float | None = None
    behavioral_score_est: float | None = None
    communication_score_est: float | None = None
    missed_concepts: list[str] = Field(default_factory=list)
    disclaimer: str


class InterviewMemoryOut(BaseModel):
    id: uuid.UUID
    source_session_id: uuid.UUID | None
    memory_type: str
    topic: str
    insight_text: str
    evidence_excerpt: str
    confidence: float
    user_verified: bool
    is_active: bool
    created_at: datetime
    updated_at: datetime


class InterviewMemoryUpdateRequest(BaseModel):
    topic: str | None = Field(default=None, min_length=2, max_length=120)
    insight_text: str | None = Field(default=None, min_length=5, max_length=600)
    user_verified: bool | None = None
    is_active: bool | None = None


class MemoryPurgeOut(BaseModel):
    deleted_count: int
