import { apiRequest } from "./client";
import type {
  Achievement,
  CareerPreferences,
  Certification,
  ContactInfo,
  Education,
  Experience,
  ExperienceEntryType,
  ExperienceLevel,
  LanguageProficiency,
  ProfileDetail,
  ProfileLanguage,
  ProfileSummary,
  Project,
  Skill,
  SkillType,
} from "./types";

export const profilesApi = {
  async list(): Promise<ProfileSummary[]> {
    return apiRequest<ProfileSummary[]>("/api/v1/profiles");
  },

  async get(profileId: string): Promise<ProfileDetail> {
    return apiRequest<ProfileDetail>(`/api/v1/profiles/${profileId}`);
  },

  async create(payload: {
    name: string;
    headline?: string;
    summary?: string;
    target_roles?: string[];
    experience_level?: ExperienceLevel;
  }): Promise<ProfileDetail> {
    return apiRequest<ProfileDetail>("/api/v1/profiles", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async update(
    profileId: string,
    payload: {
      name?: string;
      headline?: string;
      summary?: string;
      contact_json?: ContactInfo;
      career_preferences_json?: CareerPreferences;
      target_roles?: string[];
      experience_level?: ExperienceLevel;
      is_default?: boolean;
    }
  ): Promise<ProfileDetail> {
    return apiRequest<ProfileDetail>(`/api/v1/profiles/${profileId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },

  async remove(profileId: string): Promise<void> {
    return apiRequest<void>(`/api/v1/profiles/${profileId}`, {
      method: "DELETE",
    });
  },

  async addSkill(
    profileId: string,
    payload: {
      name: string;
      skill_type?: SkillType;
      category?: string;
      proficiency?: number;
    }
  ): Promise<Skill> {
    return apiRequest<Skill>(`/api/v1/profiles/${profileId}/skills`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async deleteSkill(profileId: string, skillId: string): Promise<void> {
    return apiRequest<void>(`/api/v1/profiles/${profileId}/skills/${skillId}`, {
      method: "DELETE",
    });
  },

  async addExperience(
    profileId: string,
    payload: {
      role: string;
      company: string;
      location?: string;
      entry_type?: ExperienceEntryType;
      is_internship?: boolean;
      start_date?: string | null;
      end_date?: string | null;
      is_current?: boolean;
      bullets_md?: string;
    }
  ): Promise<Experience> {
    return apiRequest<Experience>(`/api/v1/profiles/${profileId}/experiences`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async deleteExperience(profileId: string, experienceId: string): Promise<void> {
    return apiRequest<void>(
      `/api/v1/profiles/${profileId}/experiences/${experienceId}`,
      { method: "DELETE" }
    );
  },

  async addProject(
    profileId: string,
    payload: {
      name: string;
      url?: string;
      bullets_md?: string;
      tech_stack?: string[];
    }
  ): Promise<Project> {
    return apiRequest<Project>(`/api/v1/profiles/${profileId}/projects`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async deleteProject(profileId: string, projectId: string): Promise<void> {
    return apiRequest<void>(
      `/api/v1/profiles/${profileId}/projects/${projectId}`,
      { method: "DELETE" }
    );
  },

  async addEducation(
    profileId: string,
    payload: {
      institution: string;
      degree: string;
      field_of_study?: string;
      start_year?: number | null;
      end_year?: number | null;
      gpa?: string;
    }
  ): Promise<Education> {
    return apiRequest<Education>(`/api/v1/profiles/${profileId}/educations`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async deleteEducation(profileId: string, educationId: string): Promise<void> {
    return apiRequest<void>(
      `/api/v1/profiles/${profileId}/educations/${educationId}`,
      { method: "DELETE" }
    );
  },

  async addCertification(
    profileId: string,
    payload: {
      name: string;
      issuer: string;
      credential_id?: string;
      verify_url?: string;
    }
  ): Promise<Certification> {
    return apiRequest<Certification>(
      `/api/v1/profiles/${profileId}/certifications`,
      {
        method: "POST",
        body: JSON.stringify(payload),
      }
    );
  },

  async deleteCertification(profileId: string, certificationId: string): Promise<void> {
    return apiRequest<void>(
      `/api/v1/profiles/${profileId}/certifications/${certificationId}`,
      { method: "DELETE" }
    );
  },

  async addAchievement(
    profileId: string,
    payload: {
      title: string;
      issuer_or_context?: string;
      date_label?: string;
      description_md?: string;
      url?: string;
    }
  ): Promise<Achievement> {
    return apiRequest<Achievement>(
      `/api/v1/profiles/${profileId}/achievements`,
      {
        method: "POST",
        body: JSON.stringify(payload),
      }
    );
  },

  async deleteAchievement(profileId: string, achievementId: string): Promise<void> {
    return apiRequest<void>(
      `/api/v1/profiles/${profileId}/achievements/${achievementId}`,
      { method: "DELETE" }
    );
  },

  async addLanguage(
    profileId: string,
    payload: { name: string; proficiency: LanguageProficiency }
  ): Promise<ProfileLanguage> {
    return apiRequest<ProfileLanguage>(
      `/api/v1/profiles/${profileId}/languages`,
      {
        method: "POST",
        body: JSON.stringify(payload),
      }
    );
  },

  async deleteLanguage(profileId: string, languageId: string): Promise<void> {
    return apiRequest<void>(
      `/api/v1/profiles/${profileId}/languages/${languageId}`,
      { method: "DELETE" }
    );
  },
};
