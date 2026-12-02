import { apiRequest } from "./client";

export type CodingLanguage = "python" | "javascript" | "typescript" | "java" | "c" | "cpp";

export interface RuntimeInfo {
  language: CodingLanguage;
  display_name: string;
  monaco_language: string;
  judge0_language_id: number;
  version_label: string;
  is_available: boolean;
  is_verified: boolean;
  unavailable_reason: string;
}

export interface WorkerHealth {
  execution_enabled: boolean;
  worker_configured: boolean;
  worker_reachable: boolean;
  worker_provider: string;
  sandbox_isolation_mode: string;
  max_concurrent: number;
  pending_jobs: number;
  available_languages: string[];
  blocker_reason: string;
}

export interface CodingTopic {
  id: string;
  slug: string;
  name: string;
  category: string;
  sort_order: number;
  description: string;
  total_problems: number;
  solved_problems: number;
}

export interface CodingProblemSummary {
  id: string;
  slug: string;
  title: string;
  difficulty: "easy" | "medium" | "hard";
  primary_topic_slug: string;
  topic_tags: string[];
  expected_time_complexity: string;
  expected_space_complexity: string;
  source_type: string;
  verification_status: string;
  is_assessment_eligible: boolean;
  is_solved: boolean;
}

export interface ProblemListResponse {
  items: CodingProblemSummary[];
  total: number;
  limit: number;
  offset: number;
}

export interface PublicTestCase {
  id: string;
  sort_order: number;
  input_data: string;
  expected_output: string;
  explanation: string;
}

export interface CodingDraft {
  language: CodingLanguage;
  source_code: string;
  custom_stdin: string;
  updated_at: string;
}

export interface CodingProblemDetail {
  id: string;
  slug: string;
  title: string;
  difficulty: "easy" | "medium" | "hard";
  primary_topic_slug: string;
  topic_tags: string[];
  statement_md: string;
  input_format_md: string;
  output_format_md: string;
  constraints_md: string;
  examples_json: Array<{ input: string; output: string; explanation: string }>;
  expected_time_complexity: string;
  expected_space_complexity: string;
  hints_level1_to_4: string[];
  source_type: string;
  verification_status: string;
  is_assessment_eligible: boolean;
  current_version_number: number;
  starters_by_language: Record<string, string>;
  public_test_cases: PublicTestCase[];
  hidden_test_count: number;
  drafts: CodingDraft[];
  is_solved: boolean;
}

export interface RevealSolutionOut {
  problem_id: string;
  language: string;
  source_code: string;
  editorial_md: string;
  full_hints: string[];
}

export interface CodingSubmission {
  id: string;
  problem_id: string;
  problem_version_number: number;
  assessment_attempt_id: string | null;
  language: CodingLanguage;
  runtime_version: string;
  source_code: string;
  submission_kind: "run_public" | "run_custom" | "submit_judge";
  status: string;
  public_results_json: Array<{
    case_number: number;
    kind: string;
    passed: boolean;
    status?: string;
    input?: string;
    expected_output?: string;
    actual_output?: string;
    stderr?: string;
    runtime_ms?: number | null;
    memory_kb?: number | null;
  }>;
  hidden_passed_count: number;
  hidden_total_count: number;
  runtime_ms: number | null;
  memory_kb: number | null;
  stdout_excerpt: string;
  stderr_excerpt: string;
  compile_error: string;
  summary_text: string;
  created_at: string;
}

export const codingApi = {
  async runtimes(): Promise<RuntimeInfo[]> {
    return apiRequest<RuntimeInfo[]>("/api/v1/coding/runtimes");
  },

  async workerHealth(): Promise<WorkerHealth> {
    return apiRequest<WorkerHealth>("/api/v1/coding/worker-health");
  },

  async listTopics(): Promise<CodingTopic[]> {
    return apiRequest<CodingTopic[]>("/api/v1/coding/topics");
  },

  async listProblems(params?: {
    topic?: string;
    difficulty?: string;
    q?: string;
    limit?: number;
    offset?: number;
  }): Promise<ProblemListResponse> {
    const qs = new URLSearchParams();
    if (params?.topic) qs.set("topic", params.topic);
    if (params?.difficulty) qs.set("difficulty", params.difficulty);
    if (params?.q) qs.set("q", params.q);
    if (params?.limit) qs.set("limit", String(params.limit));
    if (params?.offset) qs.set("offset", String(params.offset));
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return apiRequest<ProblemListResponse>(`/api/v1/coding/problems${suffix}`);
  },

  async getProblem(id: string): Promise<CodingProblemDetail> {
    return apiRequest<CodingProblemDetail>(`/api/v1/coding/problems/${id}`);
  },

  async revealSolution(
    id: string,
    payload: { confirm_reveal: boolean; language: CodingLanguage; assessment_attempt_id?: string }
  ): Promise<RevealSolutionOut> {
    return apiRequest<RevealSolutionOut>(`/api/v1/coding/problems/${id}/reveal`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async saveDraft(
    id: string,
    payload: { language: CodingLanguage; source_code: string; custom_stdin: string }
  ): Promise<CodingDraft> {
    return apiRequest<CodingDraft>(`/api/v1/coding/problems/${id}/draft`, {
      method: "PUT",
      body: JSON.stringify(payload),
    });
  },

  async resetDraft(id: string, language?: CodingLanguage): Promise<void> {
    const suffix = language ? `?language=${language}` : "";
    await apiRequest<void>(`/api/v1/coding/problems/${id}/draft${suffix}`, { method: "DELETE" });
  },

  async runCode(
    id: string,
    payload: {
      mode: "public" | "custom";
      language: CodingLanguage;
      source_code: string;
      custom_stdin?: string;
    }
  ): Promise<CodingSubmission> {
    return apiRequest<CodingSubmission>(`/api/v1/coding/problems/${id}/run`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async submitSolution(
    id: string,
    payload: {
      language: CodingLanguage;
      source_code: string;
      assessment_attempt_id?: string;
    }
  ): Promise<CodingSubmission> {
    return apiRequest<CodingSubmission>(`/api/v1/coding/problems/${id}/submit`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async listSubmissions(problemId?: string): Promise<CodingSubmission[]> {
    const suffix = problemId ? `?problem_id=${problemId}` : "";
    return apiRequest<CodingSubmission[]>(`/api/v1/coding/submissions${suffix}`);
  },

  async deleteSubmission(id: string): Promise<void> {
    await apiRequest<void>(`/api/v1/coding/submissions/${id}`, { method: "DELETE" });
  },

  async listHints(problemId: string): Promise<CodingHint[]> {
    return apiRequest<CodingHint[]>(`/api/v1/coding/problems/${problemId}/hints`);
  },

  async requestHint(
    problemId: string,
    payload: {
      language: CodingLanguage;
      hint_level: number;
      source_code?: string;
      use_ai?: boolean;
      assessment_attempt_id?: string;
    }
  ): Promise<CodingHint> {
    return apiRequest<CodingHint>(`/api/v1/coding/problems/${problemId}/hints`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async listReviews(problemId: string): Promise<CodingReview[]> {
    return apiRequest<CodingReview[]>(`/api/v1/coding/problems/${problemId}/reviews`);
  },

  async requestReview(
    problemId: string,
    payload: {
      review_kind: "debug" | "review";
      language: CodingLanguage;
      source_code: string;
      submission_id?: string;
      use_ai?: boolean;
      assessment_attempt_id?: string;
    }
  ): Promise<CodingReview> {
    return apiRequest<CodingReview>(`/api/v1/coding/problems/${problemId}/review`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async generateProblem(payload: {
    topic_slug: string;
    difficulty: "easy" | "medium" | "hard";
    focus_concept?: string;
    target_role?: string;
  }): Promise<CodingProblemDetail> {
    return apiRequest<CodingProblemDetail>("/api/v1/coding/problems/generate", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async verifyProblem(problemId: string): Promise<VerifyProblemOut> {
    return apiRequest<VerifyProblemOut>(`/api/v1/coding/problems/${problemId}/verify`, {
      method: "POST",
    });
  },

  async listSqlChallenges(category?: string): Promise<SQLChallengeSummary[]> {
    const suffix = category ? `?category=${encodeURIComponent(category)}` : "";
    return apiRequest<SQLChallengeSummary[]>(`/api/v1/coding/sql/challenges${suffix}`);
  },

  async getSqlChallenge(id: string): Promise<SQLChallengeDetail> {
    return apiRequest<SQLChallengeDetail>(`/api/v1/coding/sql/challenges/${id}`);
  },

  async executeSql(id: string, querySql: string): Promise<SQLExecuteResult> {
    return apiRequest<SQLExecuteResult>(`/api/v1/coding/sql/challenges/${id}/execute`, {
      method: "POST",
      body: JSON.stringify({ query_sql: querySql }),
    });
  },

  async revealSqlSolution(id: string): Promise<SQLRevealResult> {
    return apiRequest<SQLRevealResult>(
      `/api/v1/coding/sql/challenges/${id}/reveal?confirm_reveal=true`,
      { method: "POST" }
    );
  },

  async listPlacementTracks(): Promise<PlacementTrackSummary[]> {
    return apiRequest<PlacementTrackSummary[]>("/api/v1/coding/placement/tracks");
  },

  async getPlacementTrack(slug: string): Promise<PlacementTrackDetail> {
    return apiRequest<PlacementTrackDetail>(`/api/v1/coding/placement/tracks/${slug}`);
  },

  async evaluatePlacementTrack(
    slug: string,
    answers: Array<{ question_id: string; selected_index: number }>
  ): Promise<PlacementEvaluateResult> {
    return apiRequest<PlacementEvaluateResult>(
      `/api/v1/coding/placement/tracks/${slug}/evaluate`,
      {
        method: "POST",
        body: JSON.stringify({ answers }),
      }
    );
  },
};

export interface SQLChallengeSummary {
  id: string;
  slug: string;
  title: string;
  difficulty: string;
  category: string;
  dataset_key: string;
  sort_order: number;
}

export interface SQLChallengeDetail extends SQLChallengeSummary {
  schema_sql: string;
  seed_preview_sql: string;
  prompt_md: string;
  expected_columns: string[];
  order_matters: boolean;
  hint_text: string;
}

export interface SQLExecuteResult {
  challenge_id: string;
  status: string;
  passed: boolean;
  columns: string[];
  rows: Array<Array<string | number | boolean | null>>;
  row_count: number;
  truncated: boolean;
  runtime_ms: number;
  feedback: string;
}

export interface SQLRevealResult {
  challenge_id: string;
  expected_query_sql: string;
  explanation_md: string;
}

export interface PlacementQuestion {
  id: string;
  topic: string;
  question_type: string;
  difficulty: string;
  prompt_md: string;
  code_snippet: string;
  options: string[];
}

export interface PlacementTrackSummary {
  id: string;
  slug: string;
  title: string;
  track_type: string;
  description: string;
  disclaimer: string;
  question_count: number;
}

export interface PlacementTrackDetail extends PlacementTrackSummary {
  questions: PlacementQuestion[];
}

export interface PlacementQuestionResult {
  question_id: string;
  correct: boolean;
  selected_index: number;
  correct_index: number;
  explanation_md: string;
}

export interface PlacementEvaluateResult {
  track_slug: string;
  total_answered: number;
  correct_count: number;
  score_pct: number;
  results: PlacementQuestionResult[];
}

export interface CodingHint {
  id: string;
  problem_id: string;
  hint_level: number;
  language: string;
  hint_text: string;
  generation_mode: string;
  created_at: string;
}

export interface CodingReviewIssue {
  severity: string;
  title: string;
  explanation: string;
  line_hint: string;
}

export interface CodingReview {
  id: string;
  problem_id: string;
  submission_id: string | null;
  review_kind: string;
  summary_md: string;
  estimated_time_complexity: string;
  estimated_space_complexity: string;
  complexity_note: string;
  issues: CodingReviewIssue[];
  suggested_patch: string;
  concepts_to_revise: string[];
  generation_mode: string;
  created_at: string;
}

export interface VerifyProblemOut {
  problem_id: string;
  verification_status: string;
  is_assessment_eligible: boolean;
  passed_tests: number;
  total_tests: number;
  worker_reachable: boolean;
  message: string;
}
