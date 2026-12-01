import { apiRequest, apiUpload } from "./client";

export interface ATSCategoryScores {
  required_skills: number;
  preferred_skills: number;
  keyword_relevance: number;
  experience_relevance: number;
  education_requirements: number;
  project_relevance: number;
  structure: number;
  formatting: number;
  bullet_strength: number;
  readability: number;
}

export interface ATSEvidenceCitation {
  requirement: string;
  requirement_type: "required" | "preferred" | "general";
  status: "matched" | "partial" | "missing";
  resume_section: string;
  evidence_snippet: string;
  jd_excerpt: string;
}

export interface ATSWeakBulletFinding {
  location: string;
  bullet_text: string;
  reason: string;
  suggestion: string;
}

export interface ATSPrioritizedAction {
  id: string;
  priority: "high" | "medium" | "low";
  category: string;
  title: string;
  description: string;
  apply_mode: "summary" | "section_order" | "none";
  proposed_text: string;
}

export interface ATSReportPayload {
  score_label: string;
  ai_notice: string;
  recruiter_10s_scan: string;
  preferred_matched: string[];
  preferred_missing: string[];
  keyword_matches: string[];
  keyword_missing: string[];
  structure_checks: string[];
  formatting_issues: string[];
  missing_info: string[];
  readability_summary: string;
  weak_bullets: ATSWeakBulletFinding[];
  evidence_citations: ATSEvidenceCitation[];
  prioritized_actions: ATSPrioritizedAction[];
}

export interface ATSReportSummary {
  id: string;
  resume_id: string | null;
  uploaded_resume_id: string | null;
  source_label: string;
  job_title: string;
  company_name: string;
  overall_score: number;
  analysis_method: string;
  ai_status: string;
  created_at: string;
}

export interface ATSReportDetail extends ATSReportSummary {
  job_description: string;
  category_scores_json: ATSCategoryScores;
  matched_skills_json: string[];
  missing_skills_json: string[];
  report_json: ATSReportPayload;
}

export interface ATSComparison {
  before_report_id: string;
  after_report_id: string;
  before_score: number;
  after_score: number;
  score_delta: number;
  category_deltas: Record<string, number>;
  newly_matched_skills: string[];
  still_missing_skills: string[];
  resolved_issues_count: number;
}

export interface ATSApplyResponse {
  updated_resume_id: string;
  applied_action_ids: string[];
  new_report: ATSReportDetail | null;
}

export const atsApi = {
  async listReports(): Promise<ATSReportSummary[]> {
    return apiRequest<ATSReportSummary[]>("/api/v1/ats/reports");
  },

  async getReport(reportId: string): Promise<ATSReportDetail> {
    return apiRequest<ATSReportDetail>(`/api/v1/ats/reports/${reportId}`);
  },

  async deleteReport(reportId: string): Promise<void> {
    return apiRequest<void>(`/api/v1/ats/reports/${reportId}`, { method: "DELETE" });
  },

  async analyzeSaved(payload: {
    resume_id?: string;
    uploaded_resume_id?: string;
    job_title: string;
    company_name?: string;
    job_description: string;
    use_ai: boolean;
  }): Promise<ATSReportDetail> {
    return apiRequest<ATSReportDetail>("/api/v1/ats/analyze", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async analyzeDirectUpload(params: {
    file: File;
    job_title: string;
    company_name: string;
    job_description: string;
    use_ai: boolean;
  }): Promise<ATSReportDetail> {
    const fd = new FormData();
    fd.append("file", params.file);
    fd.append("job_title", params.job_title);
    fd.append("company_name", params.company_name);
    fd.append("job_description", params.job_description);
    fd.append("use_ai", String(params.use_ai));
    return apiUpload<ATSReportDetail>("/api/v1/ats/analyze-upload", fd);
  },

  async applySuggestions(
    reportId: string,
    payload: { resume_id?: string; action_ids: string[]; reanalyze: boolean }
  ): Promise<ATSApplyResponse> {
    return apiRequest<ATSApplyResponse>(`/api/v1/ats/reports/${reportId}/apply`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async compareReports(beforeId: string, afterId: string): Promise<ATSComparison> {
    return apiRequest<ATSComparison>(
      `/api/v1/ats/compare?before_id=${encodeURIComponent(beforeId)}&after_id=${encodeURIComponent(afterId)}`
    );
  },
};
