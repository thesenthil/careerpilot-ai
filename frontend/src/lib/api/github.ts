import { apiRequest } from "./client";

export interface GitHubRepositoryRecord {
  id: string;
  connection_id: string;
  repo_full_name: string;
  repo_name: string;
  html_url: string;
  homepage_url: string;
  description: string;
  primary_language: string;
  languages_json: Record<string, number>;
  topics: string[];
  license_spdx: string;
  is_fork: boolean;
  is_private: boolean;
  stars_count: number;
  forks_count: number;
  has_readme: boolean;
  has_tests: boolean;
  has_ci: boolean;
  has_docker: boolean;
  readme_excerpt: string;
  inspected_files_json: Array<{
    path: string;
    size_bytes: number;
    html_url: string;
    injection_flagged?: boolean;
  }>;
  detected_stack_json: Record<string, string[]>;
  architecture_notes_json: string[];
  security_hygiene_json: string[];
  documentation_summary_json: {
    has_readme?: boolean;
    readme_chars?: number;
    has_install_section?: boolean;
    has_usage_or_demo?: boolean;
    license_spdx?: string;
    demo_links?: string[];
  };
  evidence_items_json: Array<{
    claim: string;
    category: string;
    confidence_tier: string;
    file_path: string;
    source_url: string;
    snippet: string;
  }>;
  injection_flagged: boolean;
  selected_for_report: boolean;
  pushed_at: string | null;
  analyzed_at: string;
}

export interface GitHubConnectionSummary {
  id: string;
  profile_id: string | null;
  github_username: string;
  input_target: string;
  profile_url: string;
  display_name: string;
  bio: string;
  avatar_url: string;
  public_repos_count: number;
  followers_count: number;
  following_count: number;
  repo_count: number;
  last_synced_at: string;
  created_at: string;
}

export interface GitHubConnectionDetail extends GitHubConnectionSummary {
  repositories: GitHubRepositoryRecord[];
  repo_notice: string;
}

export interface PortfolioReportRecord {
  id: string;
  connection_id: string;
  profile_id: string | null;
  target_role: string;
  readiness_score: number;
  category_scores_json: Record<string, number>;
  strongest_projects_json: Array<{
    repo_full_name: string;
    repo_name: string;
    html_url: string;
    evidence_score: number;
    is_fork: boolean;
    primary_language: string;
    highlights: string[];
    tech_stack: string[];
  }>;
  missing_evidence_json: string[];
  recommendations_json: {
    readme_improvements?: string[];
    testing_improvements?: string[];
    deployment_improvements?: string[];
    portfolio_organization?: string[];
    prioritized_checklist?: string[];
  };
  resume_project_suggestions_json: Array<{
    repo_full_name: string;
    project_name: string;
    url: string;
    tech_stack: string[];
    recruiter_summary: string;
    resume_bullets: string[];
    approval_required: boolean;
  }>;
  evidence_breakdown_json: {
    verified_repository: string[];
    inferred_experience: string[];
    self_reported: string[];
    missing: string[];
  };
  ai_review_summary: string;
  generation_mode: string;
  score_disclaimer: string;
  created_at: string;
}

export interface PortfolioImportResult {
  profile_id: string;
  added_projects: number;
  added_skills: number;
  skipped_duplicates: number;
  message: string;
}

export const githubApi = {
  async listConnections(): Promise<GitHubConnectionSummary[]> {
    return apiRequest<GitHubConnectionSummary[]>("/api/v1/github/connections");
  },

  async getConnection(connectionId: string): Promise<GitHubConnectionDetail> {
    return apiRequest<GitHubConnectionDetail>(`/api/v1/github/connections/${connectionId}`);
  },

  async analyze(payload: {
    github_target: string;
    profile_id?: string;
    selected_repos?: string[];
    max_repos?: number;
  }): Promise<GitHubConnectionDetail> {
    return apiRequest<GitHubConnectionDetail>("/api/v1/github/analyze", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async refresh(connectionId: string, selected_repos?: string[]): Promise<GitHubConnectionDetail> {
    return apiRequest<GitHubConnectionDetail>(`/api/v1/github/connections/${connectionId}/refresh`, {
      method: "POST",
      body: JSON.stringify(selected_repos ? { selected_repos } : {}),
    });
  },

  async toggleRepoSelection(repoId: string, selected_for_report: boolean): Promise<GitHubRepositoryRecord> {
    return apiRequest<GitHubRepositoryRecord>(`/api/v1/github/repositories/${repoId}`, {
      method: "PATCH",
      body: JSON.stringify({ selected_for_report }),
    });
  },

  async deleteConnection(connectionId: string): Promise<void> {
    await apiRequest<void>(`/api/v1/github/connections/${connectionId}`, { method: "DELETE" });
  },

  async generateReport(
    connectionId: string,
    payload: { target_role: string; profile_id?: string; use_ai?: boolean }
  ): Promise<PortfolioReportRecord> {
    return apiRequest<PortfolioReportRecord>(
      `/api/v1/github/connections/${connectionId}/portfolio-report`,
      { method: "POST", body: JSON.stringify(payload) }
    );
  },

  async listReports(connectionId?: string): Promise<PortfolioReportRecord[]> {
    const qs = connectionId ? `?connection_id=${encodeURIComponent(connectionId)}` : "";
    return apiRequest<PortfolioReportRecord[]>(`/api/v1/github/reports${qs}`);
  },

  async importApprovedToProfile(
    reportId: string,
    payload: {
      profile_id: string;
      approved_projects: Array<{
        repo_full_name: string;
        project_name: string;
        url: string;
        tech_stack: string[];
        bullets_md: string;
      }>;
      approved_skills: string[];
    }
  ): Promise<PortfolioImportResult> {
    return apiRequest<PortfolioImportResult>(`/api/v1/github/reports/${reportId}/import-to-profile`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
};
