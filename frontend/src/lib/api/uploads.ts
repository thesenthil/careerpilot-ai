import { apiRequest, apiUpload } from "./client";

export interface ParsedResumeDraft {
  contact: Record<string, string>;
  summary: string;
  skills: Array<{ name: string; skill_type: string; category: string }>;
  experiences: Array<{
    role: string;
    company: string;
    entry_type: string;
    is_internship: boolean;
    bullets_md: string;
  }>;
  projects: Array<{
    name: string;
    url: string;
    tech_stack: string[];
    bullets_md: string;
  }>;
  educations: Array<{
    institution: string;
    degree: string;
    field_of_study: string;
    end_year: number | null;
    gpa: string;
  }>;
  certifications: Array<Record<string, string>>;
  achievements: Array<Record<string, string>>;
  languages: Array<Record<string, string>>;
}

export interface UploadedResumeSummary {
  id: string;
  original_filename: string;
  file_extension: string;
  file_size_bytes: number;
  page_count: number;
  warnings_json: string[];
  injection_flagged: boolean;
  parse_method: string;
  created_at: string;
}

export interface UploadedResumeDetail extends UploadedResumeSummary {
  extracted_text: string;
  parsed_draft_json: ParsedResumeDraft;
}

export const uploadsApi = {
  async list(): Promise<UploadedResumeSummary[]> {
    return apiRequest<UploadedResumeSummary[]>("/api/v1/uploads");
  },

  async upload(file: File): Promise<UploadedResumeDetail> {
    const fd = new FormData();
    fd.append("file", file);
    return apiUpload<UploadedResumeDetail>("/api/v1/uploads", fd);
  },

  async get(uploadId: string): Promise<UploadedResumeDetail> {
    return apiRequest<UploadedResumeDetail>(`/api/v1/uploads/${uploadId}`);
  },

  async updateDraft(
    uploadId: string,
    parsed_draft_json: ParsedResumeDraft
  ): Promise<UploadedResumeDetail> {
    return apiRequest<UploadedResumeDetail>(`/api/v1/uploads/${uploadId}`, {
      method: "PATCH",
      body: JSON.stringify({ parsed_draft_json }),
    });
  },

  async applyToProfile(
    uploadId: string,
    profile_id: string
  ): Promise<Record<string, number>> {
    return apiRequest<Record<string, number>>(
      `/api/v1/uploads/${uploadId}/apply-to-profile`,
      {
        method: "POST",
        body: JSON.stringify({ profile_id }),
      }
    );
  },

  async remove(uploadId: string): Promise<void> {
    return apiRequest<void>(`/api/v1/uploads/${uploadId}`, {
      method: "DELETE",
    });
  },

  async aiParse(uploadId: string): Promise<UploadedResumeDetail> {
    return apiRequest<UploadedResumeDetail>(`/api/v1/uploads/${uploadId}/ai-parse`, {
      method: "POST",
    });
  },
};
