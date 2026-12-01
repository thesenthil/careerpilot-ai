import { apiDownload, apiRequest } from "./client";

export type CopilotDocType =
  | "cover_letter"
  | "application_email"
  | "recruiter_message"
  | "linkedin_outreach"
  | "referral_request"
  | "follow_up_email";

export type CopilotTone = "professional" | "warm" | "concise";

export interface CopilotDocument {
  id: string;
  job_posting_id: string | null;
  application_id: string | null;
  profile_id: string | null;
  resume_id: string | null;
  parent_document_id: string | null;
  root_document_id: string | null;
  version_number: number;
  doc_type: CopilotDocType;
  tone: CopilotTone;
  title: string;
  subject_line: string;
  body_text: string;
  generation_mode: string;
  ai_model_used: string;
  used_evidence_facts: string[];
  missing_jd_requirements: string[];
  truth_warnings_json: string[];
  review_notice: string;
  created_at: string;
  updated_at: string;
}

export const COPILOT_DOC_LABELS: Array<{ value: CopilotDocType; label: string; hint: string }> = [
  { value: "cover_letter", label: "Cover Letter", hint: "Full structured role alignment letter" },
  { value: "application_email", label: "Application Email", hint: "Concise email to hiring team" },
  { value: "recruiter_message", label: "Recruiter Message", hint: "Direct outreach to talent partner" },
  { value: "linkedin_outreach", label: "LinkedIn Outreach", hint: "Short note for hiring managers" },
  { value: "referral_request", label: "Referral Request", hint: "Warm peer or alumni referral ask" },
  { value: "follow_up_email", label: "Follow-up Email", hint: "Polite post-apply status check-in" },
];

export const copilotApi = {
  async list(params?: { job_posting_id?: string; application_id?: string }): Promise<CopilotDocument[]> {
    const qs = new URLSearchParams();
    if (params?.job_posting_id) qs.set("job_posting_id", params.job_posting_id);
    if (params?.application_id) qs.set("application_id", params.application_id);
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return apiRequest<CopilotDocument[]>(`/api/v1/copilot/documents${suffix}`);
  },

  async get(docId: string): Promise<CopilotDocument> {
    return apiRequest<CopilotDocument>(`/api/v1/copilot/documents/${docId}`);
  },

  async listVersions(docId: string): Promise<CopilotDocument[]> {
    return apiRequest<CopilotDocument[]>(`/api/v1/copilot/documents/${docId}/versions`);
  },

  async generate(payload: {
    doc_type: CopilotDocType;
    tone: CopilotTone;
    job_posting_id?: string;
    application_id?: string;
    profile_id?: string;
    resume_id?: string;
    target_role?: string;
    company_name?: string;
    recipient_name?: string;
    custom_instructions?: string;
    use_ai?: boolean;
  }): Promise<CopilotDocument> {
    return apiRequest<CopilotDocument>("/api/v1/copilot/generate", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async update(
    docId: string,
    payload: {
      title?: string;
      subject_line?: string;
      body_text?: string;
      tone?: CopilotTone;
      save_as_new_version?: boolean;
    }
  ): Promise<CopilotDocument> {
    return apiRequest<CopilotDocument>(`/api/v1/copilot/documents/${docId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },

  async remove(docId: string): Promise<void> {
    await apiRequest<void>(`/api/v1/copilot/documents/${docId}`, { method: "DELETE" });
  },

  async exportFile(docId: string, format: "pdf" | "docx"): Promise<string> {
    const res = await apiDownload(
      `/api/v1/copilot/documents/${docId}/export?format=${format}`,
      `copilot_draft.${format}`,
      "POST"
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
