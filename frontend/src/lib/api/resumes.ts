import { apiDownload, apiRequest } from "./client";

export type TemplateId =
  | "professional"
  | "modern_minimal"
  | "student_fresher"
  | "technical_dev";

export const RESUME_TEMPLATES: Array<{
  id: TemplateId;
  name: string;
  tagline: string;
  bestFor: string;
}> = [
  {
    id: "professional",
    name: "Professional",
    tagline: "Classic serif-accented executive & engineering hierarchy",
    bestFor: "Experienced engineers, product & corporate roles",
  },
  {
    id: "modern_minimal",
    name: "Modern Minimal",
    tagline: "Crisp sans-serif spacing with subtle slate dividers",
    bestFor: "Startup, design-conscious tech & product teams",
  },
  {
    id: "student_fresher",
    name: "Student & Fresher",
    tagline: "Education & projects highlighted ahead of work history",
    bestFor: "Campus placements, internships & recent graduates",
  },
  {
    id: "technical_dev",
    name: "Technical Developer",
    tagline: "Dense skills matrix & project-stack clarity for ATS parsing",
    bestFor: "Backend, full-stack, DevOps & ML engineering",
  },
];

export interface ResumeContactContent {
  full_name: string;
  email: string;
  phone: string;
  location: string;
  linkedin_url: string;
  github_url: string;
  portfolio_url: string;
}

export interface ResumeExperienceItem {
  role: string;
  company: string;
  location: string;
  date_range: string;
  entry_type: string;
  bullets: string[];
}

export interface ResumeProjectItem {
  name: string;
  url: string;
  tech_stack: string[];
  bullets: string[];
}

export interface ResumeEducationItem {
  institution: string;
  degree: string;
  field_of_study: string;
  year: string;
  gpa: string;
}

export interface ResumeCertificationItem {
  name: string;
  issuer: string;
  credential_id: string;
}

export interface ResumeAchievementItem {
  title: string;
  context: string;
  date_label: string;
}

export interface ResumeLanguageItem {
  name: string;
  proficiency: string;
}

export interface ResumeContent {
  contact: ResumeContactContent;
  headline: string;
  summary: string;
  technical_skills: string[];
  soft_skills: string[];
  experiences: ResumeExperienceItem[];
  projects: ResumeProjectItem[];
  educations: ResumeEducationItem[];
  certifications: ResumeCertificationItem[];
  achievements: ResumeAchievementItem[];
  languages: ResumeLanguageItem[];
}

export interface ResumeSummary {
  id: string;
  profile_id: string | null;
  title: string;
  template_id: TemplateId;
  created_at: string;
  updated_at: string;
}

export interface ResumeDetail extends ResumeSummary {
  section_order_json: string[];
  content_json: ResumeContent;
}

export interface ResumeVersion {
  id: string;
  resume_id: string;
  version_number: number;
  template_id: TemplateId;
  section_order_json: string[];
  content_json: ResumeContent;
  change_note: string;
  created_at: string;
}

export interface AIUsageMetrics {
  provider: string;
  model: string;
  prompt_tokens: number;
  completion_tokens: number;
  total_tokens: number;
  latency_ms: number;
}

export interface AISummaryProposal {
  data: {
    suggested_summary: string;
    used_evidence_facts: string[];
    notes: string;
  };
  usage: AIUsageMetrics;
}

export interface BulletImprovementItem {
  original_bullet: string;
  improved_bullet: string;
  action_verbs_suggested: string[];
  grammar_notes: string;
  requires_metric_confirmation: boolean;
}

export interface AIBulletImprovementProposal {
  data: {
    improvements: BulletImprovementItem[];
  };
  usage: AIUsageMetrics;
}

export interface AITailorProposal {
  data: {
    tailored_summary: string;
    bullet_rewrites: BulletImprovementItem[];
    emphasized_existing_skills: string[];
    missing_jd_skills_gap_warning: string[];
  };
  usage: AIUsageMetrics;
}

export interface ExportParityResult {
  format: "pdf" | "docx" | null;
  filename: string;
  pdf_pages: number;
  pdf_char_count: number;
  docx_char_count: number;
  token_parity_ratio: number;
  selectable_text_verified: boolean;
  missing_tokens_sample: string[];
  passed: boolean;
}

export const resumesApi = {
  async list(): Promise<ResumeSummary[]> {
    return apiRequest<ResumeSummary[]>("/api/v1/resumes");
  },

  async get(id: string): Promise<ResumeDetail> {
    return apiRequest<ResumeDetail>(`/api/v1/resumes/${id}`);
  },

  async create(payload: {
    title: string;
    template_id: TemplateId;
    source_mode: "blank" | "profile" | "upload";
    profile_id?: string;
    upload_id?: string;
  }): Promise<ResumeDetail> {
    return apiRequest<ResumeDetail>("/api/v1/resumes", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async update(
    id: string,
    payload: {
      title?: string;
      template_id?: TemplateId;
      section_order_json?: string[];
      content_json?: ResumeContent;
    }
  ): Promise<ResumeDetail> {
    return apiRequest<ResumeDetail>(`/api/v1/resumes/${id}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },

  async duplicate(id: string): Promise<ResumeDetail> {
    return apiRequest<ResumeDetail>(`/api/v1/resumes/${id}/duplicate`, {
      method: "POST",
    });
  },

  async remove(id: string): Promise<void> {
    return apiRequest<void>(`/api/v1/resumes/${id}`, { method: "DELETE" });
  },

  async listVersions(id: string): Promise<ResumeVersion[]> {
    return apiRequest<ResumeVersion[]>(`/api/v1/resumes/${id}/versions`);
  },

  async createVersion(id: string, change_note: string): Promise<ResumeVersion> {
    return apiRequest<ResumeVersion>(`/api/v1/resumes/${id}/versions`, {
      method: "POST",
      body: JSON.stringify({ change_note }),
    });
  },

  async restoreVersion(id: string, versionId: string): Promise<ResumeDetail> {
    return apiRequest<ResumeDetail>(`/api/v1/resumes/${id}/versions/${versionId}/restore`, {
      method: "POST",
    });
  },

  async aiSummary(id: string, target_role: string): Promise<AISummaryProposal> {
    return apiRequest<AISummaryProposal>(`/api/v1/resumes/${id}/ai/summary`, {
      method: "POST",
      body: JSON.stringify({ target_role }),
    });
  },

  async aiImproveBullets(
    id: string,
    bullets: string[],
    target_role: string
  ): Promise<AIBulletImprovementProposal> {
    return apiRequest<AIBulletImprovementProposal>(`/api/v1/resumes/${id}/ai/improve-bullets`, {
      method: "POST",
      body: JSON.stringify({ bullets, target_role }),
    });
  },

  async aiTailor(
    id: string,
    job_title: string,
    job_description: string
  ): Promise<AITailorProposal> {
    return apiRequest<AITailorProposal>(`/api/v1/resumes/${id}/ai/tailor`, {
      method: "POST",
      body: JSON.stringify({ job_title, job_description }),
    });
  },

  async exportDocument(
    id: string,
    format: "pdf" | "docx"
  ): Promise<{ filename: string; parityScore: number | null; pdfPages: number | null }> {
    const res = await apiDownload(
      `/api/v1/resumes/${id}/export?format=${format}`,
      `resume.${format}`,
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

    const scoreRaw = res.headers.get("x-export-parity-score");
    const pagesRaw = res.headers.get("x-export-pdf-pages");
    return {
      filename: res.filename,
      parityScore: scoreRaw ? Number(scoreRaw) : null,
      pdfPages: pagesRaw ? Number(pagesRaw) : null,
    };
  },

  async checkExportParity(id: string): Promise<ExportParityResult> {
    return apiRequest<ExportParityResult>(`/api/v1/resumes/${id}/export-checks`);
  },
};
