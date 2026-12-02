import { apiRequest } from "./client";

export type LearningMode =
  | "college_student"
  | "fresher"
  | "campus_placement"
  | "internship"
  | "career_transition"
  | "working_professional";

export type EvidenceStatus =
  | "evidence_supported"
  | "self_reported"
  | "partially_matched"
  | "missing"
  | "unknown";

export const LEARNING_MODES: Array<{ value: LearningMode; label: string; hint: string }> = [
  { value: "college_student", label: "College Student", hint: "Balanced classes & project building" },
  { value: "fresher", label: "Fresher / New Grad", hint: "Full-time job readiness & evidence" },
  { value: "campus_placement", label: "Campus Placement", hint: "DSA, Aptitude, CS Core & HR prep" },
  { value: "internship", label: "Internship Prep", hint: "Fast portfolio & coding fundamentals" },
  { value: "career_transition", label: "Career Transition", hint: "Transferable foundations to role" },
  { value: "working_professional", label: "Working Pro", hint: "Evening/weekend focused upskilling" },
];

export interface TaxonomyNode {
  slug: string;
  canonical_name: string;
  category: string;
  aliases: string[];
  prerequisites: string[];
  related_skills: Array<{ slug: string; name: string; reason: string }>;
  default_hours: number;
}

export interface TaxonomyCatalog {
  categories: string[];
  role_presets: string[];
  learning_modes: LearningMode[];
  skills: TaxonomyNode[];
}

export interface SkillGapItem {
  id: string;
  skill_name: string;
  canonical_slug: string;
  category: string;
  importance: string;
  evidence_status: EvidenceStatus;
  frequency_across_jds: number;
  estimated_hours: number;
  priority_rank: number;
  prerequisites_json: string[];
  evidence_sources_json: string[];
  transferable_from_json: string[];
  rationale: string;
}

export interface SkillGapReport {
  id: string;
  profile_id: string | null;
  career_goal_label: string;
  target_role: string;
  target_job_ids: string[];
  learning_mode: LearningMode;
  readiness_score: number;
  coverage_pct: number;
  scoring_methodology_json: Record<string, unknown>;
  summary_text: string;
  next_actions_json: string[];
  generation_mode: string;
  score_disclaimer: string;
  items: SkillGapItem[];
  created_at: string;
}

export const skillsApi = {
  async taxonomy(): Promise<TaxonomyCatalog> {
    return apiRequest<TaxonomyCatalog>("/api/v1/skills/taxonomy");
  },

  async listReports(): Promise<SkillGapReport[]> {
    return apiRequest<SkillGapReport[]>("/api/v1/skills/reports");
  },

  async getReport(reportId: string): Promise<SkillGapReport> {
    return apiRequest<SkillGapReport>(`/api/v1/skills/reports/${reportId}`);
  },

  async analyze(payload: {
    target_role: string;
    career_goal_label?: string;
    learning_mode: LearningMode;
    profile_id?: string;
    resume_id?: string;
    job_posting_ids?: string[];
    custom_target_skills?: string[];
    available_weekly_hours?: number;
    use_ai?: boolean;
  }): Promise<SkillGapReport> {
    return apiRequest<SkillGapReport>("/api/v1/skills/gap-analysis", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async removeReport(reportId: string): Promise<void> {
    await apiRequest<void>(`/api/v1/skills/reports/${reportId}`, { method: "DELETE" });
  },
};
