import { apiRequest } from "./client";
import type { LearningMode } from "./skills";

export type TaskStatus =
  | "not_started"
  | "in_progress"
  | "completed"
  | "skipped"
  | "needs_revision";

export interface RoadmapMilestone {
  id: string;
  phase_number: number;
  week_number: number;
  title: string;
  objective: string;
  prerequisite_skills: string[];
  skills_covered: string[];
  estimated_hours: number;
  sort_order: number;
}

export interface LearningTask {
  id: string;
  milestone_id: string | null;
  task_type: string;
  skill_slug: string;
  title: string;
  description: string;
  scheduled_date: string;
  week_number: number;
  estimated_minutes: number;
  actual_minutes: number;
  status: TaskStatus;
  difficulty_feedback: "" | "easy" | "balanced" | "challenging";
  study_notes: string;
  resources_json: Array<{
    slug?: string;
    title: string;
    url: string;
    provider_name?: string;
    access_model?: string;
  }>;
  sort_order: number;
  completed_at: string | null;
}

export interface RoadmapVersion {
  id: string;
  version_number: number;
  change_reason: string;
  snapshot_json: Record<string, unknown>;
  created_at: string;
}

export interface LearningRoadmapSummary {
  id: string;
  profile_id: string | null;
  skill_gap_report_id: string | null;
  title: string;
  target_role: string;
  learning_mode: LearningMode;
  duration_days: number;
  daily_minutes: number;
  weekly_days: number;
  preferred_format: string;
  budget_preference: string;
  target_date: string | null;
  placement_deadline: string | null;
  focus_tracks_json: string[];
  schedule_fit_summary: string;
  status: "active" | "paused" | "completed";
  current_version_number: number;
  generation_mode: string;
  created_at: string;
  updated_at: string;
}

export interface LearningRoadmapDetail extends LearningRoadmapSummary {
  generation_context_json: Record<string, unknown>;
  adaptation_notes_json: Array<Record<string, unknown>>;
  milestones: RoadmapMilestone[];
  tasks: LearningTask[];
  versions: RoadmapVersion[];
  progress_disclaimer: string;
}

export interface LearningResource {
  id: string;
  slug: string;
  title: string;
  url: string;
  provider_name: string;
  category: string;
  skill_tags: string[];
  difficulty: string;
  estimated_minutes: number;
  resource_type: string;
  access_model: "fully_free" | "free_audit_paid_cert" | "free_trial" | "paid";
  is_indian_student_friendly: boolean;
  source_attribution: string;
  last_verified_date: string;
  broken_report_count: number;
  is_verified: boolean;
  bookmarked: boolean;
  completed: boolean;
  user_notes: string;
}

export interface ProjectRecommendation {
  id: string;
  skill_gap_report_id: string | null;
  roadmap_id: string | null;
  title: string;
  difficulty: "beginner" | "intermediate" | "advanced";
  audience_tag: "placement" | "final_year" | "open_source" | "resume_worthy";
  problem_statement: string;
  learning_objectives: string[];
  target_skills: string[];
  prerequisites: string[];
  tech_stack: string[];
  core_features: string[];
  advanced_features: string[];
  milestones: string[];
  testing_requirements: string;
  deployment_suggestion: string;
  estimated_hours: number;
  portfolio_checklist: string[];
  readme_structure: string[];
  interview_questions: string[];
  added_to_roadmap: boolean;
  created_at: string;
}

export const roadmapApi = {
  async list(): Promise<LearningRoadmapSummary[]> {
    return apiRequest<LearningRoadmapSummary[]>("/api/v1/roadmaps");
  },

  async get(id: string): Promise<LearningRoadmapDetail> {
    return apiRequest<LearningRoadmapDetail>(`/api/v1/roadmaps/${id}`);
  },

  async create(payload: {
    title?: string;
    target_role: string;
    learning_mode: LearningMode;
    profile_id?: string;
    skill_gap_report_id?: string;
    duration_days: number;
    daily_minutes: number;
    weekly_days: number;
    preferred_format?: string;
    budget_preference?: string;
    target_date?: string;
    placement_deadline?: string;
    focus_tracks?: string[];
    use_ai?: boolean;
  }): Promise<LearningRoadmapDetail> {
    return apiRequest<LearningRoadmapDetail>("/api/v1/roadmaps", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async update(
    id: string,
    payload: { title?: string; status?: "active" | "paused" | "completed"; daily_minutes?: number; weekly_days?: number }
  ): Promise<LearningRoadmapDetail> {
    return apiRequest<LearningRoadmapDetail>(`/api/v1/roadmaps/${id}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },

  async regenerate(
    id: string,
    payload: { daily_minutes?: number; weekly_days?: number; duration_days?: number; change_reason?: string; use_ai?: boolean }
  ): Promise<LearningRoadmapDetail> {
    return apiRequest<LearningRoadmapDetail>(`/api/v1/roadmaps/${id}/regenerate`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async updateTask(
    roadmapId: string,
    taskId: string,
    payload: {
      status?: TaskStatus;
      scheduled_date?: string;
      sort_order?: number;
      actual_minutes?: number;
      study_notes?: string;
      difficulty_feedback?: "" | "easy" | "balanced" | "challenging";
    }
  ): Promise<LearningTask> {
    return apiRequest<LearningTask>(`/api/v1/roadmaps/${roadmapId}/tasks/${taskId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },

  async remove(id: string): Promise<void> {
    await apiRequest<void>(`/api/v1/roadmaps/${id}`, { method: "DELETE" });
  },

  // --- Resources & Projects ---
  async listResources(params?: {
    q?: string;
    skill?: string;
    access_model?: string;
    bookmarked_only?: boolean;
  }): Promise<LearningResource[]> {
    const qs = new URLSearchParams();
    if (params?.q) qs.set("q", params.q);
    if (params?.skill) qs.set("skill", params.skill);
    if (params?.access_model) qs.set("access_model", params.access_model);
    if (params?.bookmarked_only) qs.set("bookmarked_only", "true");
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return apiRequest<LearningResource[]>(`/api/v1/resources${suffix}`);
  },

  async bookmarkResource(
    resourceId: string,
    payload: { bookmarked: boolean; is_completed: boolean; notes?: string }
  ): Promise<LearningResource> {
    return apiRequest<LearningResource>(`/api/v1/resources/${resourceId}/bookmark`, {
      method: "PUT",
      body: JSON.stringify(payload),
    });
  },

  async reportBrokenResource(resourceId: string): Promise<LearningResource> {
    return apiRequest<LearningResource>(`/api/v1/resources/${resourceId}/report-broken`, {
      method: "POST",
    });
  },

  async listProjects(): Promise<ProjectRecommendation[]> {
    return apiRequest<ProjectRecommendation[]>("/api/v1/projects");
  },

  async recommendProject(payload: {
    target_role: string;
    difficulty: "beginner" | "intermediate" | "advanced";
    audience_tag: "placement" | "final_year" | "open_source" | "resume_worthy";
    skill_gap_report_id?: string;
    roadmap_id?: string;
    available_hours?: number;
    use_ai?: boolean;
  }): Promise<ProjectRecommendation> {
    return apiRequest<ProjectRecommendation>("/api/v1/projects/recommend", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async addProjectToRoadmap(projectId: string, roadmap_id: string): Promise<ProjectRecommendation> {
    return apiRequest<ProjectRecommendation>(`/api/v1/projects/${projectId}/add-to-roadmap`, {
      method: "POST",
      body: JSON.stringify({ roadmap_id }),
    });
  },
};
