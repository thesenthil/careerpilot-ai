"""Shared Pydantic schemas for AI Gateway requests, usage metrics, and structured outputs."""

from typing import Literal

from pydantic import BaseModel, Field

AITier = Literal["fast", "reasoning"]


class AIUsageMetrics(BaseModel):
    """Token and latency telemetry (strictly PII-free)."""

    provider: str
    model: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    latency_ms: float = 0.0


class AIGenerationResult[SchemaT: BaseModel](BaseModel):
    """Envelope returned by AIGateway containing validated schema output and usage."""

    data: SchemaT
    usage: AIUsageMetrics


class ResumeSummarySuggestionAI(BaseModel):
    """Truth-grounded professional summary draft."""

    suggested_summary: str = Field(min_length=10, max_length=1500)
    used_evidence_facts: list[str] = Field(default_factory=list)
    notes: str = ""


class BulletImprovementItemAI(BaseModel):
    """Single bullet point improvement paired with its exact source bullet."""

    original_bullet: str
    improved_bullet: str
    action_verbs_suggested: list[str] = Field(default_factory=list)
    grammar_notes: str = ""
    requires_metric_confirmation: bool = False


class BulletImprovementBatchAI(BaseModel):
    """Structured batch of bullet improvements."""

    improvements: list[BulletImprovementItemAI] = Field(default_factory=list)


class ResumeTailorSuggestionAI(BaseModel):
    """Job-specific resume tailoring proposal grounded strictly in verified profile facts."""

    tailored_summary: str
    bullet_rewrites: list[BulletImprovementItemAI] = Field(default_factory=list)
    emphasized_existing_skills: list[str] = Field(default_factory=list)
    missing_jd_skills_gap_warning: list[str] = Field(default_factory=list)


class ATSClaimEvidenceAI(BaseModel):
    """Evidence mapping for a single JD requirement."""

    requirement: str
    status: Literal["matched", "partial", "missing"]
    supporting_evidence: str = ""


class ATSImprovementActionAI(BaseModel):
    """Prioritized actionable recommendation."""

    priority: Literal["high", "medium", "low"]
    category: str
    suggestion: str
    rationale: str


class ATSAnalysisAI(BaseModel):
    """Structured AI semantic & evidence review augmenting deterministic ATS checks."""

    recruiter_10s_scan: str
    requirement_evidence: list[ATSClaimEvidenceAI] = Field(default_factory=list)
    weak_bullets_feedback: list[str] = Field(default_factory=list)
    prioritized_actions: list[ATSImprovementActionAI] = Field(default_factory=list)
    semantic_relevance_score: int = Field(ge=0, le=100)
