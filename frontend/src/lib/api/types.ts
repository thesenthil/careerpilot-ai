export type PersonaType =
  | "student"
  | "fresher"
  | "intern"
  | "developer"
  | "experienced";

export type ThemeType = "dark" | "light";

export type ExperienceLevel =
  | "student"
  | "intern"
  | "fresher"
  | "entry"
  | "mid"
  | "senior"
  | "lead";

export type SkillType = "technical" | "soft";

export type ExperienceEntryType =
  | "full_time"
  | "internship"
  | "part_time"
  | "contract"
  | "volunteering";

export type LanguageProficiency =
  | "Native"
  | "Fluent"
  | "Professional"
  | "Conversational"
  | "Basic";

export interface User {
  id: string;
  email: string;
  full_name: string;
  persona: PersonaType;
  preferred_language: string;
  theme_preference: ThemeType;
  is_active: boolean;
  created_at: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: User;
}

export type ConsentType =
  | "ai_processing"
  | "github_analysis"
  | "voice_audio_recording"
  | "interview_memory"
  | "microphone_speech"
  | "external_speech_provider";

export interface ConsentRecord {
  consent_type: ConsentType | string;
  granted: boolean;
  updated_at: string;
}

export interface HealthStatus {
  status: string;
  app_name: string;
  environment: string;
  database: string;
  ai_provider: string;
  ai_configured: boolean;
}

export interface ContactInfo {
  full_name: string;
  email: string;
  phone: string;
  location: string;
  linkedin_url: string;
  github_url: string;
  portfolio_url: string;
  website_url: string;
}

export interface CareerPreferences {
  desired_locations: string[];
  work_modes: Array<"onsite" | "hybrid" | "remote">;
  employment_types: Array<"full_time" | "internship" | "contract" | "part_time">;
  target_salary_currency: string;
  target_salary_min: number | null;
  availability: string;
  relocation_open: boolean;
}

export interface Skill {
  id: string;
  name: string;
  skill_type: SkillType;
  category: string;
  proficiency: number;
  evidence_source: string;
  verified: boolean;
}

export interface Experience {
  id: string;
  role: string;
  company: string;
  location: string;
  entry_type: ExperienceEntryType;
  is_internship: boolean;
  is_volunteering: boolean;
  start_date: string | null;
  end_date: string | null;
  is_current: boolean;
  bullets_md: string;
  sort_order: number;
}

export interface Project {
  id: string;
  name: string;
  url: string;
  repo_full_name: string | null;
  bullets_md: string;
  tech_stack: string[];
  sort_order: number;
}

export interface Education {
  id: string;
  institution: string;
  degree: string;
  field_of_study: string;
  start_year: number | null;
  end_year: number | null;
  gpa: string;
  highlights_md: string;
}

export interface Certification {
  id: string;
  name: string;
  issuer: string;
  issued_at: string | null;
  credential_id: string;
  verify_url: string;
}

export interface Achievement {
  id: string;
  title: string;
  issuer_or_context: string;
  date_label: string;
  description_md: string;
  url: string;
  sort_order: number;
}

export interface ProfileLanguage {
  id: string;
  name: string;
  proficiency: LanguageProficiency;
}

export interface ProfileSummary {
  id: string;
  name: string;
  is_default: boolean;
  headline: string;
  target_roles: string[];
  experience_level: string;
  updated_at: string;
}

export interface ProfileDetail {
  id: string;
  user_id: string;
  name: string;
  is_default: boolean;
  headline: string;
  summary: string;
  contact_json: ContactInfo;
  career_preferences_json: CareerPreferences;
  target_roles: string[];
  experience_level: string;
  skills: Skill[];
  experiences: Experience[];
  projects: Project[];
  educations: Education[];
  certifications: Certification[];
  achievements: Achievement[];
  languages: ProfileLanguage[];
  created_at: string;
  updated_at: string;
}

export interface ProblemDetails {
  type: string;
  title: string;
  status: number;
  detail: string;
  trace_id?: string;
}
