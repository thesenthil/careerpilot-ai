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
  | "entry"
  | "mid"
  | "senior"
  | "lead";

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

export interface ConsentRecord {
  consent_type: string;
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
  email: string;
  phone: string;
  location: string;
  linkedin_url: string;
  github_url: string;
  portfolio_url: string;
}

export interface Skill {
  id: string;
  name: string;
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
  target_roles: string[];
  experience_level: string;
  skills: Skill[];
  experiences: Experience[];
  projects: Project[];
  educations: Education[];
  certifications: Certification[];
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
