import { apiDownload, apiRequest, apiUpload, getStoredAccessToken } from "./client";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || "http://localhost:8000";

export type InterviewType =
  | "hr"
  | "behavioral"
  | "technical"
  | "coding_walkthrough"
  | "system_design"
  | "project_deep_dive"
  | "resume_defense"
  | "job_specific"
  | "company_focused"
  | "campus_placement"
  | "internship"
  | "full_stack"
  | "backend"
  | "frontend"
  | "data_ml_ai"
  | "sql_database"
  | "communication_confidence"
  | "panel_round";

export type InterviewMode = "text" | "voice" | "hybrid";
export type SessionMode = "guided_practice" | "timed_mock" | "assessment" | "flash_drill";
export type FeedbackTiming = "per_turn" | "end_only";
export type CommunicationStyle = "supportive" | "conversational" | "concise" | "formal" | "challenging";
export type ExperienceLevel = "intern" | "fresher" | "entry" | "mid" | "senior";
export type DifficultySetting = "easy" | "medium" | "hard" | "adaptive";
export type InterviewLanguage = "en" | "hi" | "ta";

export interface InterviewCategory {
  id: string;
  slug: string;
  name: string;
  group_name: string;
  sort_order: number;
  description: string;
  question_count: number;
}

export interface InterviewerPersona {
  id: string;
  slug: string;
  name: string;
  role_title: string;
  default_style: string;
  tone_guidance: string;
  description: string;
  disclaimer: string;
}

export interface InterviewQuestionSummary {
  id: string;
  slug: string;
  category_slug: string;
  topic: string;
  question_type: string;
  difficulty: string;
  experience_level: string;
  relevant_roles: string[];
  prompt_md: string;
  source_label: string;
  is_assessment_only: boolean;
  version_number: number;
}

export interface InterviewQuestionDetail extends InterviewQuestionSummary {
  follow_up_prompts: string[];
  expected_concepts: string[];
  common_mistakes: string[];
  educational_explanation: string;
  example_answer: string;
  rubrics_redacted: boolean;
  created_at: string;
}

export interface GroundedContext {
  target_role: string;
  experience_level: string;
  verified_skills: string[];
  experience_highlights: string[];
  project_highlights: string[];
  github_repos: string[];
  resume_highlights: string[];
  job_context_summary: string;
  job_required_skills: string[];
  job_interview_topics: string[];
  skill_gaps: string[];
  recalled_memories: string[];
  source_citations: string[];
  consent_status: Record<string, boolean>;
  privacy_notices: string[];
}

export interface AnswerEvaluationSummary {
  overall_score_est: number;
  dimension_scores: Record<string, number>;
  strengths: string[];
  missing_concepts: string[];
  incorrect_statements: string[];
  suggested_improvements: string[];
  evaluation_mode: string;
  disclaimer: string;
}

export interface InterviewTurn {
  id: string;
  session_id: string;
  turn_index: number;
  question_id: string | null;
  question_category: string;
  question_text: string;
  difficulty_tier: number;
  adaptive_action: string;
  adaptive_reason: string;
  candidate_answer_text: string;
  answer_source: string;
  is_skipped: boolean;
  is_clarification_request: boolean;
  is_bookmarked: boolean;
  bookmark_note: string;
  asked_at: string;
  answered_at: string | null;
  response_latency_ms: number | null;
  evaluation: AnswerEvaluationSummary | null;
}

export interface InterviewSession {
  id: string;
  interview_type: InterviewType;
  mode: InterviewMode;
  session_mode: SessionMode;
  feedback_timing: FeedbackTiming;
  communication_style: CommunicationStyle;
  persona_slug: string;
  target_role: string;
  experience_level: ExperienceLevel;
  difficulty: DifficultySetting;
  current_difficulty_tier: number;
  language: InterviewLanguage;
  duration_minutes: number;
  question_count: number;
  status: string;
  context_approved: boolean;
  use_interview_memory: boolean;
  record_audio_opt_in: boolean;
  external_speech_opt_in: boolean;
  company_pack_slug: string;
  job_posting_id: string | null;
  application_id: string | null;
  started_at: string | null;
  paused_at: string | null;
  ended_at: string | null;
  elapsed_seconds: number;
  bookmark_count: number;
  metadata_json: Record<string, unknown>;
  context_snapshot_json: Record<string, unknown>;
  turns: InterviewTurn[];
  created_at: string;
}

export interface InterviewSessionSummary {
  id: string;
  interview_type: string;
  mode: string;
  session_mode: string;
  target_role: string;
  experience_level: string;
  difficulty: string;
  language: string;
  status: string;
  question_count: number;
  turns_count: number;
  elapsed_seconds: number;
  bookmark_count: number;
  created_at: string;
}

export interface TurnStepResult {
  session: InterviewSession;
  submitted_turn: InterviewTurn;
  next_turn: InterviewTurn | null;
  clarification_text: string | null;
  completed: boolean;
  idempotent_replay: boolean;
}

export interface VoiceCapabilityStatus {
  stt_provider: string;
  tts_provider: string;
  gemini_live_enabled: boolean;
  gemini_live_reason: string;
  local_stt_installed: boolean;
  local_stt_reason: string;
  browser_web_speech_client_supported: boolean;
  supported_languages: string[];
  vendor_cloud_disclosure: string;
  max_audio_upload_bytes: number;
  audio_retention_days: number;
  user_consents: Record<string, boolean>;
}

export interface AudioArtifact {
  id: string;
  session_id: string;
  turn_id: string | null;
  mime_type: string;
  byte_size: number;
  duration_seconds: number | null;
  retention_expires_at: string;
  created_at: string;
}

export interface CompanyPack {
  id: string;
  slug: string;
  company_name: string;
  company_type: string;
  topics: string[];
  format_guidance_md: string;
  dsa_topics: string[];
  fundamentals: string[];
  hr_themes: string[];
  behavioral_themes: string[];
  checklist: string[];
  source_urls: Array<{ label: string; url: string }>;
  verified_date: string;
  disclaimer: string;
}

export interface StarCoachResult {
  overall_star_score_est: number;
  component_scores: Record<string, number>;
  strengths: string[];
  warnings: string[];
  suggestions: string[];
  requires_metric_confirmation: boolean;
  polished_outline: string;
}

export interface SystemDesignScenario {
  slug: string;
  title: string;
  difficulty: string;
  target_scale: string;
  prompt_md: string;
  suggested_blocks: string[];
  key_checklist: string[];
}

export interface SystemDesignCheckResult {
  scenario_slug: string;
  scenario_title: string;
  readiness_estimate: number;
  covered_areas: string[];
  missing_areas: string[];
  block_count: number;
  connection_count: number;
  guidance: string;
}

export interface SpeechMetric {
  id: string;
  turn_id: string;
  duration_seconds: number | null;
  word_count: number;
  estimated_wpm: number | null;
  filler_word_count: number;
  filler_words: Record<string, number>;
  repeated_phrases: string[];
  pause_duration_ms: number | null;
  response_latency_ms: number | null;
  transcript_edited: boolean;
  measurement_source: string;
  methodology_note: string;
}

export interface ReplayEvent {
  id: string;
  event_type: string;
  turn_id: string | null;
  payload: Record<string, unknown>;
  created_at: string;
}

export interface InterviewReplay {
  session: InterviewSession;
  speech_metrics: SpeechMetric[];
  events: ReplayEvent[];
  audio_artifact_count: number;
  report_summary_md: string;
  technical_score_est: number | null;
  behavioral_score_est: number | null;
  communication_score_est: number | null;
  missed_concepts: string[];
  disclaimer: string;
}

export interface InterviewMemory {
  id: string;
  source_session_id: string | null;
  memory_type: string;
  topic: string;
  insight_text: string;
  evidence_excerpt: string;
  confidence: number;
  user_verified: boolean;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface CategoryReadinessItem {
  category: string;
  answered_turns: number;
  avg_score_est: number;
  latest_score_est: number;
  topic_coverage_pct: number;
}

export interface SessionTrendItem {
  session_id: string;
  date: string;
  target_role: string;
  interview_type: string;
  mode: string;
  technical_score_est: number;
  behavioral_score_est: number;
  communication_score_est: number;
  self_reported_confidence: number | null;
}

export interface LanguageUsageItem {
  language: string;
  session_count: number;
  answered_turns: number;
}

export interface InterviewAnalytics {
  total_sessions: number;
  completed_sessions: number;
  total_answered_turns: number;
  technical_readiness_est: number;
  behavioral_star_est: number;
  communication_pacing_est: number;
  topic_coverage_pct: number;
  self_reported_confidence_avg: number | null;
  distinct_categories_practiced: number;
  total_categories: number;
  avg_wpm: number | null;
  total_fillers: number;
  speech_turns_measured: number;
  mode_breakdown: Record<string, number>;
  language_breakdown: LanguageUsageItem[];
  category_breakdown: CategoryReadinessItem[];
  recent_trend: SessionTrendItem[];
  scoring_formulas: Record<string, string>;
  limitations_notice: string;
  next_recommendation: string;
}

export interface SessionConfidenceResult {
  session_id: string;
  self_reported_confidence: number;
  note: string;
}

export interface RecommendedCodingItem {
  slug: string;
  title: string;
  difficulty: string;
  topic: string;
  reason: string;
  url_path: string;
}

export interface RecommendedSQLItem {
  slug: string;
  title: string;
  difficulty: string;
  category: string;
  reason: string;
  url_path: string;
}

export interface RecommendedResourceItem {
  slug: string;
  title: string;
  provider_name: string;
  url: string;
  access_model: string;
  reason: string;
}

export interface RoadmapTaskSuggestion {
  title: string;
  skill_slug: string;
  task_type: string;
  estimated_minutes: number;
  description: string;
  reason: string;
}

export interface PostInterviewCoaching {
  session_id: string;
  target_role: string;
  interview_type: string;
  technical_score_est: number;
  behavioral_score_est: number;
  communication_score_est: number;
  self_reported_confidence: number | null;
  weak_categories: string[];
  missed_concepts: string[];
  star_improvements: string[];
  skill_gap_overlaps: string[];
  coding_recommendations: RecommendedCodingItem[];
  sql_recommendations: RecommendedSQLItem[];
  resource_recommendations: RecommendedResourceItem[];
  roadmap_task_suggestions: RoadmapTaskSuggestion[];
  suggested_next_interview: string;
  application_id: string | null;
  progress_warning: string;
  limitations_notice: string;
}

export interface AddInterviewToRoadmapResult {
  roadmap_id: string;
  roadmap_title: string;
  task_id: string;
  title: string;
  task_status: string;
  message: string;
  progress_warning: string;
}

export interface SessionCreatePayload {
  interview_type: InterviewType;
  mode: InterviewMode;
  session_mode: SessionMode;
  feedback_timing: FeedbackTiming;
  communication_style: CommunicationStyle;
  persona_slug: string;
  target_role: string;
  experience_level: ExperienceLevel;
  difficulty: DifficultySetting;
  language: InterviewLanguage;
  bilingual_support: boolean;
  duration_minutes: number;
  question_count: number;
  categories?: string[];
  profile_id?: string | null;
  resume_id?: string | null;
  job_posting_id?: string | null;
  application_id?: string | null;
  company_pack_slug?: string;
  include_github?: boolean;
  include_skill_gaps?: boolean;
  use_interview_memory?: boolean;
  record_audio_opt_in?: boolean;
  external_speech_opt_in?: boolean;
  context_approved?: boolean;
  approved_context_overrides?: Record<string, unknown> | null;
  auto_start?: boolean;
}

export interface TurnSubmitPayload {
  answer_text: string;
  answer_source: "text" | "web_speech" | "web_speech_edited" | "manual_note";
  action: "answer" | "clarify" | "skip" | "end_early";
  client_turn_id?: string;
  response_latency_ms?: number;
  duration_seconds?: number;
  pause_duration_ms?: number;
  transcript_edited?: boolean;
}

export function buildInterviewWsUrl(sessionId: string): string {
  const wsBase = API_BASE_URL.replace(/^http/i, "ws");
  const token = getStoredAccessToken() || "";
  return `${wsBase}/api/v1/interviews/ws/${encodeURIComponent(sessionId)}?token=${encodeURIComponent(token)}`;
}

export const interviewsApi = {
  async listCategories(): Promise<InterviewCategory[]> {
    return apiRequest<InterviewCategory[]>("/api/v1/interviews/categories");
  },

  async listPersonas(): Promise<InterviewerPersona[]> {
    return apiRequest<InterviewerPersona[]>("/api/v1/interviews/personas");
  },

  async listQuestions(params?: {
    category?: string;
    difficulty?: string;
    experience_level?: string;
    question_type?: string;
    q?: string;
    limit?: number;
    offset?: number;
  }): Promise<{ items: InterviewQuestionSummary[]; total: number; limit: number; offset: number }> {
    const sp = new URLSearchParams();
    if (params?.category) sp.set("category", params.category);
    if (params?.difficulty) sp.set("difficulty", params.difficulty);
    if (params?.experience_level) sp.set("experience_level", params.experience_level);
    if (params?.question_type) sp.set("question_type", params.question_type);
    if (params?.q) sp.set("q", params.q);
    if (params?.limit) sp.set("limit", String(params.limit));
    if (params?.offset !== undefined) sp.set("offset", String(params.offset));
    const qs = sp.toString();
    return apiRequest(`/api/v1/interviews/questions${qs ? `?${qs}` : ""}`);
  },

  async getQuestionDetail(
    questionId: string,
    hideRubricKeys = false
  ): Promise<InterviewQuestionDetail> {
    return apiRequest(
      `/api/v1/interviews/questions/${questionId}?hide_rubric_keys=${hideRubricKeys}`
    );
  },

  async previewContext(payload: {
    profile_id?: string | null;
    resume_id?: string | null;
    job_posting_id?: string | null;
    application_id?: string | null;
    company_pack_slug?: string;
    include_github?: boolean;
    include_skill_gaps?: boolean;
    use_interview_memory?: boolean;
  }): Promise<GroundedContext> {
    return apiRequest<GroundedContext>("/api/v1/interviews/context-preview", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async listSessions(limit = 20): Promise<InterviewSessionSummary[]> {
    return apiRequest<InterviewSessionSummary[]>(`/api/v1/interviews/sessions?limit=${limit}`);
  },

  async getSession(sessionId: string): Promise<InterviewSession> {
    return apiRequest<InterviewSession>(`/api/v1/interviews/sessions/${sessionId}`);
  },

  async createSession(payload: SessionCreatePayload): Promise<InterviewSession> {
    return apiRequest<InterviewSession>("/api/v1/interviews/sessions", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async startSession(sessionId: string): Promise<InterviewSession> {
    return apiRequest<InterviewSession>(`/api/v1/interviews/sessions/${sessionId}/start`, {
      method: "POST",
    });
  },

  async pauseSession(sessionId: string, elapsedSeconds?: number): Promise<InterviewSession> {
    const qs = elapsedSeconds !== undefined ? `?elapsed_seconds=${elapsedSeconds}` : "";
    return apiRequest<InterviewSession>(`/api/v1/interviews/sessions/${sessionId}/pause${qs}`, {
      method: "POST",
    });
  },

  async resumeSession(sessionId: string): Promise<InterviewSession> {
    return apiRequest<InterviewSession>(`/api/v1/interviews/sessions/${sessionId}/resume`, {
      method: "POST",
    });
  },

  async cancelSession(sessionId: string): Promise<InterviewSession> {
    return apiRequest<InterviewSession>(`/api/v1/interviews/sessions/${sessionId}/cancel`, {
      method: "POST",
    });
  },

  async submitTurn(sessionId: string, payload: TurnSubmitPayload): Promise<TurnStepResult> {
    return apiRequest<TurnStepResult>(`/api/v1/interviews/sessions/${sessionId}/turns`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async bookmarkTurn(
    sessionId: string,
    turnId: string,
    isBookmarked: boolean,
    bookmarkNote = ""
  ): Promise<InterviewTurn> {
    return apiRequest<InterviewTurn>(
      `/api/v1/interviews/sessions/${sessionId}/turns/${turnId}/bookmark`,
      {
        method: "PATCH",
        body: JSON.stringify({ is_bookmarked: isBookmarked, bookmark_note: bookmarkNote }),
      }
    );
  },

  async getVoiceStatus(): Promise<VoiceCapabilityStatus> {
    return apiRequest<VoiceCapabilityStatus>("/api/v1/interviews/voice/status");
  },

  async uploadAudioClip(
    sessionId: string,
    file: Blob,
    filename = "answer.webm",
    turnId?: string,
    durationSeconds?: number
  ): Promise<AudioArtifact> {
    const fd = new FormData();
    fd.append("file", file, filename);
    if (turnId) fd.append("turn_id", turnId);
    if (durationSeconds !== undefined) fd.append("duration_seconds", String(durationSeconds));
    return apiUpload<AudioArtifact>(`/api/v1/interviews/sessions/${sessionId}/audio`, fd);
  },

  async listAudioClips(sessionId: string): Promise<AudioArtifact[]> {
    return apiRequest<AudioArtifact[]>(`/api/v1/interviews/sessions/${sessionId}/audio`);
  },

  async deleteAudioClip(sessionId: string, artifactId: string): Promise<void> {
    return apiRequest<void>(`/api/v1/interviews/sessions/${sessionId}/audio/${artifactId}`, {
      method: "DELETE",
    });
  },

  async purgeAllAudio(): Promise<{ deleted_count: number }> {
    return apiRequest<{ deleted_count: number }>("/api/v1/interviews/audio", {
      method: "DELETE",
    });
  },

  async listCompanyPacks(companyType?: string): Promise<CompanyPack[]> {
    const qs = companyType ? `?company_type=${encodeURIComponent(companyType)}` : "";
    return apiRequest<CompanyPack[]>(`/api/v1/interviews/company-packs${qs}`);
  },

  async evaluateStar(payload: {
    prompt: string;
    situation: string;
    task: string;
    action: string;
    result: string;
  }): Promise<StarCoachResult> {
    return apiRequest<StarCoachResult>("/api/v1/interviews/star-coach", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async listSystemDesignScenarios(): Promise<SystemDesignScenario[]> {
    return apiRequest<SystemDesignScenario[]>("/api/v1/interviews/system-design/scenarios");
  },

  async evaluateSystemDesign(payload: {
    scenario_slug: string;
    components: string[];
    connections: string[];
    requirements_notes: string;
    capacity_notes: string;
    data_model_notes: string;
    tradeoffs_notes: string;
  }): Promise<SystemDesignCheckResult> {
    return apiRequest<SystemDesignCheckResult>("/api/v1/interviews/system-design/evaluate", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async correctTranscript(
    sessionId: string,
    turnId: string,
    transcriptText: string
  ): Promise<SpeechMetric> {
    return apiRequest<SpeechMetric>(
      `/api/v1/interviews/sessions/${sessionId}/turns/${turnId}/transcript`,
      {
        method: "PATCH",
        body: JSON.stringify({ transcript_text: transcriptText }),
      }
    );
  },

  async getReplay(sessionId: string): Promise<InterviewReplay> {
    return apiRequest<InterviewReplay>(`/api/v1/interviews/sessions/${sessionId}/replay`);
  },

  async exportReplayMarkdown(sessionId: string) {
    return apiDownload(
      `/api/v1/interviews/sessions/${sessionId}/replay/export`,
      `interview-replay-${sessionId}.md`,
      "GET"
    );
  },

  async captureMemories(sessionId: string): Promise<InterviewMemory[]> {
    return apiRequest<InterviewMemory[]>(
      `/api/v1/interviews/sessions/${sessionId}/memories/capture`,
      { method: "POST" }
    );
  },

  async listMemories(query?: string, limit = 20): Promise<InterviewMemory[]> {
    const sp = new URLSearchParams({ limit: String(limit) });
    if (query?.trim()) sp.set("q", query.trim());
    return apiRequest<InterviewMemory[]>(`/api/v1/interviews/memories?${sp.toString()}`);
  },

  async updateMemory(
    memoryId: string,
    payload: { topic?: string; insight_text?: string; user_verified?: boolean; is_active?: boolean }
  ): Promise<InterviewMemory> {
    return apiRequest<InterviewMemory>(`/api/v1/interviews/memories/${memoryId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },

  async deleteMemory(memoryId: string): Promise<void> {
    return apiRequest<void>(`/api/v1/interviews/memories/${memoryId}`, {
      method: "DELETE",
    });
  },

  async purgeAllMemories(): Promise<{ deleted_count: number }> {
    return apiRequest<{ deleted_count: number }>("/api/v1/interviews/memories", {
      method: "DELETE",
    });
  },

  async getAnalytics(): Promise<InterviewAnalytics> {
    return apiRequest<InterviewAnalytics>("/api/v1/interviews/analytics");
  },

  async setSessionConfidence(
    sessionId: string,
    confidence: number
  ): Promise<SessionConfidenceResult> {
    return apiRequest<SessionConfidenceResult>(
      `/api/v1/interviews/sessions/${sessionId}/confidence`,
      {
        method: "POST",
        body: JSON.stringify({ confidence }),
      }
    );
  },

  async getSessionCoaching(sessionId: string): Promise<PostInterviewCoaching> {
    return apiRequest<PostInterviewCoaching>(
      `/api/v1/interviews/sessions/${sessionId}/coaching`
    );
  },

  async addCoachingToRoadmap(
    sessionId: string,
    payload: {
      roadmap_id?: string | null;
      title: string;
      skill_slug?: string;
      description?: string;
      scheduled_date?: string | null;
      estimated_minutes?: number;
    }
  ): Promise<AddInterviewToRoadmapResult> {
    return apiRequest<AddInterviewToRoadmapResult>(
      `/api/v1/interviews/sessions/${sessionId}/add-to-roadmap`,
      {
        method: "POST",
        body: JSON.stringify(payload),
      }
    );
  },
};
