import { apiDownload, apiRequest } from "./client";

export type ApplicationStatus =
  | "saved"
  | "tailoring"
  | "applied"
  | "assessment"
  | "interview"
  | "offer"
  | "rejected"
  | "archived";

export const APPLICATION_STATUS_META: Array<{
  value: ApplicationStatus;
  label: string;
  tone: "neutral" | "blue" | "violet" | "amber" | "emerald";
}> = [
  { value: "saved", label: "Saved", tone: "neutral" },
  { value: "tailoring", label: "Tailoring", tone: "blue" },
  { value: "applied", label: "Applied", tone: "violet" },
  { value: "assessment", label: "Assessment", tone: "amber" },
  { value: "interview", label: "Interview", tone: "emerald" },
  { value: "offer", label: "Offer", tone: "emerald" },
  { value: "rejected", label: "Rejected", tone: "amber" },
  { value: "archived", label: "Archived", tone: "neutral" },
];

export interface StatusHistoryEntry {
  status: ApplicationStatus;
  changed_at: string;
  note: string;
}

export interface ApplicationRecord {
  id: string;
  job_posting_id: string | null;
  profile_id: string | null;
  resume_id: string | null;
  resume_version_id: string | null;
  company_name: string;
  role_title: string;
  location: string;
  job_url: string;
  status: ApplicationStatus;
  applied_at: string | null;
  interview_at: string | null;
  follow_up_at: string | null;
  notes: string;
  status_history_json: StatusHistoryEntry[];
  document_count: number;
  created_at: string;
  updated_at: string;
}

export interface ApplicationAnalytics {
  total_applications: number;
  active_applications: number;
  by_status: Array<{ status: ApplicationStatus; count: number }>;
  upcoming_interviews: number;
  pending_follow_ups: number;
  interview_rate_pct: number;
  offer_rate_pct: number;
}

export const applicationsApi = {
  async list(params?: { status?: string; q?: string }): Promise<ApplicationRecord[]> {
    const qs = new URLSearchParams();
    if (params?.status) qs.set("status", params.status);
    if (params?.q) qs.set("q", params.q);
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return apiRequest<ApplicationRecord[]>(`/api/v1/applications${suffix}`);
  },

  async get(id: string): Promise<ApplicationRecord> {
    return apiRequest<ApplicationRecord>(`/api/v1/applications/${id}`);
  },

  async create(payload: {
    job_posting_id?: string;
    profile_id?: string;
    resume_id?: string;
    resume_version_id?: string;
    company_name?: string;
    role_title?: string;
    location?: string;
    job_url?: string;
    status?: ApplicationStatus;
    applied_at?: string | null;
    interview_at?: string | null;
    follow_up_at?: string | null;
    notes?: string;
  }): Promise<ApplicationRecord> {
    return apiRequest<ApplicationRecord>("/api/v1/applications", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async update(
    id: string,
    payload: {
      company_name?: string;
      role_title?: string;
      location?: string;
      job_url?: string;
      resume_id?: string | null;
      resume_version_id?: string | null;
      applied_at?: string | null;
      interview_at?: string | null;
      follow_up_at?: string | null;
      notes?: string;
    }
  ): Promise<ApplicationRecord> {
    return apiRequest<ApplicationRecord>(`/api/v1/applications/${id}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },

  async changeStatus(
    id: string,
    payload: {
      status: ApplicationStatus;
      note?: string;
      applied_at?: string | null;
      interview_at?: string | null;
      follow_up_at?: string | null;
    }
  ): Promise<ApplicationRecord> {
    return apiRequest<ApplicationRecord>(`/api/v1/applications/${id}/status`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },

  async remove(id: string): Promise<void> {
    await apiRequest<void>(`/api/v1/applications/${id}`, { method: "DELETE" });
  },

  async analytics(): Promise<ApplicationAnalytics> {
    return apiRequest<ApplicationAnalytics>("/api/v1/applications/analytics");
  },

  async exportCsv(): Promise<string> {
    const res = await apiDownload(
      "/api/v1/applications/export.csv",
      "careerpilot_applications.csv",
      "GET"
    );
    const url = window.URL.createObjectURL(res.blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = res.filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(url);
    return res.filename;
  },
};
