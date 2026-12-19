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


class ParsedContactAI(BaseModel):
    full_name: str = ""
    email: str = ""
    phone: str = ""
    location: str = ""
    linkedin_url: str = ""
    github_url: str = ""
    portfolio_url: str = ""


class ParsedSkillAI(BaseModel):
    name: str
    skill_type: str = "technical"
    category: str = "Imported"


class ParsedExperienceAI(BaseModel):
    role: str = ""
    company: str = ""
    entry_type: str = "full_time"
    is_internship: bool = False
    bullets_md: str = ""


class ParsedProjectAI(BaseModel):
    name: str = ""
    url: str = ""
    tech_stack: list[str] = Field(default_factory=list)
    bullets_md: str = ""


class ParsedEducationAI(BaseModel):
    institution: str = ""
    degree: str = ""
    field_of_study: str = ""
    end_year: int | None = None
    gpa: str = ""


class ParsedCertificationAI(BaseModel):
    name: str = ""
    issuer: str = ""


class ParsedAchievementAI(BaseModel):
    title: str = ""
    issuer_or_context: str = ""
    date_label: str = ""


class ParsedLanguageAI(BaseModel):
    name: str = ""
    proficiency: str = "Professional"


class ParsedResumeAI(BaseModel):
    """Gemini-Developer-API-compatible strict JSON schema (no open dict/additionalProperties)."""

    contact: ParsedContactAI = Field(default_factory=ParsedContactAI)
    summary: str = ""
    skills: list[ParsedSkillAI] = Field(default_factory=list)
    experiences: list[ParsedExperienceAI] = Field(default_factory=list)
    projects: list[ParsedProjectAI] = Field(default_factory=list)
    educations: list[ParsedEducationAI] = Field(default_factory=list)
    certifications: list[ParsedCertificationAI] = Field(default_factory=list)
    achievements: list[ParsedAchievementAI] = Field(default_factory=list)
    languages: list[ParsedLanguageAI] = Field(default_factory=list)


class DecodedJDTermAI(BaseModel):
    term: str
    plain_english: str
    evidence_quote: str = ""


class DecodedJDAI(BaseModel):
    """Structured JD analysis (Phase 3A); salary remains omitted if unstated."""

    seniority_label: str = "entry"
    eligibility_summary: str = ""
    must_have_skills: list[str] = Field(default_factory=list)
    nice_to_have_skills: list[str] = Field(default_factory=list)
    responsibilities: list[str] = Field(default_factory=list)
    terminology_explained: list[DecodedJDTermAI] = Field(default_factory=list)
    interview_topics: list[str] = Field(default_factory=list)
    red_flags: list[str] = Field(default_factory=list)


class CopilotDraftAI(BaseModel):
    """Truth-grounded application draft generated by AI Copilot (no open dicts)."""

    subject_line: str = Field(default="", max_length=240)
    body_text: str = Field(min_length=20, max_length=6000)
    used_evidence_facts: list[str] = Field(default_factory=list)
    missing_jd_requirements: list[str] = Field(default_factory=list)
    truth_warnings: list[str] = Field(default_factory=list)


class PortfolioSuggestionItemAI(BaseModel):
    """Recruiter-friendly project proposal for a single inspected repository."""

    repo_full_name: str
    recruiter_summary: str
    resume_bullets: list[str] = Field(default_factory=list)


class PortfolioReviewAI(BaseModel):
    """Gemini qualitative portfolio review schema grounded strictly in inspected repo files."""

    review_summary: str = Field(min_length=20, max_length=2500)
    missing_evidence: list[str] = Field(default_factory=list)
    readme_improvements: list[str] = Field(default_factory=list)
    testing_improvements: list[str] = Field(default_factory=list)
    deployment_improvements: list[str] = Field(default_factory=list)
    portfolio_organization: list[str] = Field(default_factory=list)
    project_suggestions: list[PortfolioSuggestionItemAI] = Field(default_factory=list)


class SkillGapPriorityNoteAI(BaseModel):
    skill_name: str
    recommendation: str
    transferable_context: str = ""


class SkillGapInsightsAI(BaseModel):
    """Gemini qualitative synthesis augmenting deterministic hybrid skill gap scores."""

    executive_summary: str = Field(min_length=20, max_length=2000)
    priority_guidance: list[SkillGapPriorityNoteAI] = Field(default_factory=list)
    next_actions: list[str] = Field(default_factory=list)


class RoadmapMilestoneTitleAI(BaseModel):
    phase_number: int
    title: str
    objective: str


class RoadmapRefinementAI(BaseModel):
    """Gemini refinement of learning objectives without changing schedule/time constraints."""

    schedule_advice: str = Field(default="", max_length=600)
    milestones: list[RoadmapMilestoneTitleAI] = Field(default_factory=list)


class ProjectRecommendationAI(BaseModel):
    """Original portfolio project recommendation structured strictly for learning gaps."""

    title: str = Field(min_length=4, max_length=180)
    problem_statement: str = Field(min_length=20, max_length=1200)
    learning_objectives: list[str] = Field(default_factory=list)
    core_features: list[str] = Field(default_factory=list)
    advanced_features: list[str] = Field(default_factory=list)
    milestones: list[str] = Field(default_factory=list)
    testing_requirements: str = ""
    deployment_suggestion: str = ""
    interview_questions: list[str] = Field(default_factory=list)


class CodingHintAI(BaseModel):
    """Socratic coding hint at a progressive level without leaking hidden tests."""

    hint_level: int = Field(ge=1, le=5)
    hint_text: str = Field(min_length=10, max_length=1500)
    guiding_question: str = Field(default="", max_length=400)
    next_concept: str = Field(default="", max_length=120)


class CodingReviewIssueAI(BaseModel):
    """Single actionable issue identified during code review or debugging."""

    severity: Literal["bug", "edge_case", "complexity", "style"]
    title: str = Field(min_length=3, max_length=140)
    explanation: str = Field(min_length=8, max_length=600)
    line_hint: str = Field(default="", max_length=60)


class CodingDebugReviewAI(BaseModel):
    """AI debugger / complexity & readability review grounded in observed submission output."""

    summary_md: str = Field(min_length=15, max_length=2500)
    estimated_time_complexity: str = Field(min_length=2, max_length=80)
    estimated_space_complexity: str = Field(min_length=2, max_length=80)
    complexity_note: str = Field(
        default="Estimated via static AI inspection; not an empirically timed proof.",
        max_length=240,
    )
    issues: list[CodingReviewIssueAI] = Field(default_factory=list)
    suggested_patch: str = Field(default="", max_length=4000)
    concepts_to_revise: list[str] = Field(default_factory=list)


class GeneratedStarterAI(BaseModel):
    """Language starter stub returned by AI problem generator."""

    language: Literal["python", "javascript", "typescript", "java", "cpp", "c"]
    starter_code: str = Field(min_length=5, max_length=4000)


class GeneratedTestCaseAI(BaseModel):
    """Generated public/hidden test case payload."""

    input_data: str = Field(min_length=1, max_length=2000)
    expected_output: str = Field(min_length=1, max_length=2000)
    is_hidden: bool = True
    is_edge_case: bool = False
    explanation: str = Field(default="", max_length=400)


class GeneratedCodingProblemAI(BaseModel):
    """Original AI-generated coding problem saved initially as unverified_draft."""

    title: str = Field(min_length=4, max_length=180)
    difficulty: Literal["easy", "medium", "hard"]
    primary_topic_slug: str = Field(min_length=2, max_length=60)
    topic_tags: list[str] = Field(default_factory=list)
    statement_md: str = Field(min_length=30, max_length=5000)
    input_format_md: str = Field(min_length=5, max_length=1000)
    output_format_md: str = Field(min_length=5, max_length=1000)
    constraints_md: str = Field(min_length=5, max_length=1000)
    expected_time_complexity: str = Field(default="O(n)", max_length=80)
    expected_space_complexity: str = Field(default="O(n)", max_length=80)
    hints_level1_to_4: list[str] = Field(min_length=2, max_length=6)
    editorial_md: str = Field(min_length=20, max_length=3000)
    python_reference_code: str = Field(min_length=15, max_length=6000)
    starters: list[GeneratedStarterAI] = Field(default_factory=list)
    test_cases: list[GeneratedTestCaseAI] = Field(min_length=3, max_length=10)


class GeneratedInterviewTurnAI(BaseModel):
    """Adaptive interview turn generated within strict role, context & language guardrails."""

    question_text: str = Field(min_length=12, max_length=2500)
    target_category: str = Field(default="technical", max_length=60)
    difficulty_tier: int = Field(default=2, ge=1, le=4)
    adaptive_action: Literal[
        "initial",
        "deepen",
        "simplify",
        "pivot_concept",
        "advance_next",
        "follow_up",
    ] = "initial"
    adaptive_reason: str = Field(default="", max_length=500)
    expected_concepts: list[str] = Field(default_factory=list, max_length=8)
    bilingual_bridge_note: str = Field(default="", max_length=400)
    interviewer_transition: str = Field(default="", max_length=400)


class AnswerEvaluationAI(BaseModel):
    """Structured AI interview answer feedback grounded strictly in candidate response."""

    technical_accuracy: float = Field(ge=0.0, le=100.0)
    concept_coverage: float = Field(ge=0.0, le=100.0)
    clarity_structure: float = Field(ge=0.0, le=100.0)
    overall_score_est: float = Field(ge=0.0, le=100.0)
    strengths: list[str] = Field(default_factory=list, max_length=6)
    missing_concepts: list[str] = Field(default_factory=list, max_length=6)
    incorrect_statements: list[str] = Field(default_factory=list, max_length=5)
    suggested_improvements: list[str] = Field(default_factory=list, max_length=5)
    improved_example_answer: str = Field(default="", max_length=2000)
    recommended_topics: list[str] = Field(default_factory=list, max_length=5)


class ExtractedMemoryItemAI(BaseModel):
    """Single consent-gated learning insight extracted from a completed interview turn."""

    memory_type: Literal["strong_topic", "weak_topic", "star_story", "improvement_goal"]
    topic: str = Field(min_length=2, max_length=120)
    insight_text: str = Field(min_length=10, max_length=600)
    evidence_excerpt: str = Field(default="", max_length=240)
    confidence: float = Field(default=0.7, ge=0.0, le=1.0)


class ExtractedMemoriesAI(BaseModel):
    """Batch of extracted non-biometric interview learning memories."""

    items: list[ExtractedMemoryItemAI] = Field(default_factory=list, max_length=6)
