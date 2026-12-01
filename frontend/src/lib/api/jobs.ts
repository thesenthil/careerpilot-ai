import { apiRequest } from "./client";

export interface TerminologyExplanation {
  term: string;
  plain_english: string;
  evidence_quote: string;
}

export interface JDDecoding {
  id: string;
  job_posting_id: string;
  required_skills: string[];
  preferred_skills: string[];
  experience_years_min: number | null;
  experience_years_max: number | null;
  seniority_label: string;
  eligibility_summary: string;
  education_requirements: string[];
  salary_info: string;
  responsibilities: string[];
  terminology_explained: TerminologyExplanation[];
  interview_topics: string[];
  red_flags: string[];
  decode_method: string;
  ai_notice: string;
  decoded_at: string;
}

export interface JobPostingSummary {
  id: string;
  source: string;
  source_attribution: string;
  title: string;
  company: string;
  location: string;
  work_mode: string;
  employment_type: string;
  experience_level: string;
  is_india_friendly: boolean;
  is_fresher_friendly: boolean;
  apply_url: string;
  source_url: string;
  is_saved: boolean;
  posted_at: string | null;
  fetched_at: string;
  last_viewed_at: string | null;
  latest_match_score: number | null;
  latest_match_json: Record<string, unknown>;
  created_at: string;
}

export interface JobPostingDetail extends JobPostingSummary {
  raw_description: string;
  injection_flagged: boolean;
  decoding: JDDecoding | null;
}

export interface ProviderStatus {
  provider: string;
  status: string;
  count: number;
  detail: string;
}

export interface DiscoveredJob {
  source: string;
  source_attribution: string;
  external_id: string;
  dedupe_hash: string;
  title: string;
  company: string;
  location: string;
  work_mode: string;
  employment_type: string;
  experience_level: string;
  is_india_friendly: boolean;
  is_fresher_friendly: boolean;
  description: string;
  apply_url: string;
  source_url: string;
  posted_at: string | null;
  freshness_label: string;
  tags: string[];
}

export interface JobDiscoverResponse {
  results: DiscoveredJob[];
  total_count: number;
  persisted_count: number;
  provider_statuses: ProviderStatus[];
}

export interface JobEvidenceItem {
  requirement: string;
  requirement_type: "required" | "preferred";
  matched: boolean;
  evidence_source: string;
  evidence_snippet: string;
}

export interface JobConstraintCheck {
  label: string;
  status: "matched" | "partial" | "mismatch";
  detail: string;
}

export interface JobMatch {
  job_posting_id: string;
  profile_id: string | null;
  compatibility_score: number;
  score_disclaimer: string;
  skill_overlap_score: number;
  semantic_similarity_score: number;
  experience_alignment_score: number;
  preference_fit_score: number;
  matched_requirements: string[];
  missing_requirements: string[];
  evidence: JobEvidenceItem[];
  constraint_checks: JobConstraintCheck[];
  improvement_suggestions: string[];
  embedding_model: string;
  pgvector_used: boolean;
}

export interface JobRecommendationItem {
  job: JobPostingSummary;
  match: JobMatch;
}

export interface JobCompareItem {
  id: string;
  title: string;
  company: string;
  location: string;
  work_mode: string;
  employment_type: string;
  is_india_friendly: boolean;
  is_fresher_friendly: boolean;
  salary_info: string;
  compatibility_score: number;
  matched_requirements: string[];
  missing_requirements: string[];
  eligibility_summary: string;
}

export const jobsApi = {
  async list(params?: {
    q?: string;
    saved_only?: boolean;
    work_mode?: string;
    employment_type?: string;
    india_friendly?: boolean;
    fresher_friendly?: boolean;
  }): Promise<JobPostingSummary[]> {
    const qs = new URLSearchParams();
    if (params?.q) qs.set("q", params.q);
    if (params?.saved_only) qs.set("saved_only", "true");
    if (params?.work_mode) qs.set("work_mode", params.work_mode);
    if (params?.employment_type) qs.set("employment_type", params.employment_type);
    if (params?.india_friendly) qs.set("india_friendly", "true");
    if (params?.fresher_friendly) qs.set("fresher_friendly", "true");
    const qstr = qs.toString();
    return apiRequest<JobPostingSummary[]>(`/api/v1/jobs${qstr ? `?${qstr}` : ""}`);
  },

  async get(id: string): Promise<JobPostingDetail> {
    return apiRequest<JobPostingDetail>(`/api/v1/jobs/${id}`);
  },

  async createManual(payload: {
    title: string;
    company: string;
    location: string;
    work_mode: "remote" | "hybrid" | "onsite" | "unknown";
    employment_type: "internship" | "full_time" | "contract" | "part_time" | "unknown";
    raw_description: string;
    apply_url: string;
    auto_decode: boolean;
  }): Promise<JobPostingDetail> {
    return apiRequest<JobPostingDetail>("/api/v1/jobs", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async importUrl(payload: {
    url: string;
    title_override?: string;
    company_override?: string;
    auto_decode?: boolean;
  }): Promise<JobPostingDetail> {
    return apiRequest<JobPostingDetail>("/api/v1/jobs/import-url", {
      method: "POST",
      body: JSON.stringify({ auto_decode: true, ...payload }),
    });
  },

  async decode(id: string, use_ai: boolean): Promise<JDDecoding> {
    return apiRequest<JDDecoding>(`/api/v1/jobs/${id}/decode`, {
      method: "POST",
      body: JSON.stringify({ use_ai }),
    });
  },

  async toggleSave(id: string, is_saved: boolean): Promise<JobPostingSummary> {
    return apiRequest<JobPostingSummary>(`/api/v1/jobs/${id}/save`, {
      method: "PATCH",
      body: JSON.stringify({ is_saved }),
    });
  },

  async remove(id: string): Promise<void> {
    return apiRequest<void>(`/api/v1/jobs/${id}`, { method: "DELETE" });
  },

  async discover(payload: {
    query: string;
    sources: Array<"remotive" | "arbeitnow" | "greenhouse" | "lever">;
    greenhouse_boards?: string[];
    lever_boards?: string[];
    india_only: boolean;
    fresher_only: boolean;
    remote_only: boolean;
    save_top_n?: number;
  }): Promise<JobDiscoverResponse> {
    return apiRequest<JobDiscoverResponse>("/api/v1/jobs/discover", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async ingestDiscovered(job: DiscoveredJob): Promise<JobPostingDetail> {
    return apiRequest<JobPostingDetail>("/api/v1/jobs/ingest-discovered", {
      method: "POST",
      body: JSON.stringify({
        source: job.source,
        source_attribution: job.source_attribution,
        external_id: job.external_id,
        title: job.title,
        company: job.company,
        location: job.location,
        work_mode: job.work_mode,
        employment_type: job.employment_type,
        raw_description: job.description,
        apply_url: job.apply_url,
        source_url: job.source_url,
        posted_at: job.posted_at,
        auto_decode: true,
      }),
    });
  },

  async match(id: string, payload?: { profile_id?: string; resume_id?: string }): Promise<JobMatch> {
    return apiRequest<JobMatch>(`/api/v1/jobs/${id}/match`, {
      method: "POST",
      body: JSON.stringify(payload || {}),
    });
  },

  async recommendations(params?: {
    profile_id?: string;
    resume_id?: string;
  }): Promise<JobRecommendationItem[]> {
    const qs = new URLSearchParams();
    if (params?.profile_id) qs.set("profile_id", params.profile_id);
    if (params?.resume_id) qs.set("resume_id", params.resume_id);
    const qstr = qs.toString();
    return apiRequest<JobRecommendationItem[]>(
      `/api/v1/jobs/recommendations${qstr ? `?${qstr}` : ""}`
    );
  },

  async compare(
    job_ids: string[],
    params?: { profile_id?: string; resume_id?: string }
  ): Promise<JobCompareItem[]> {
    return apiRequest<JobCompareItem[]>("/api/v1/jobs/compare", {
      method: "POST",
      body: JSON.stringify({ job_ids, ...params }),
    });
  },
};
