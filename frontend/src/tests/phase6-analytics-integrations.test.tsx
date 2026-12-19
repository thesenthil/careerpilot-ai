import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeAll, describe, expect, it, vi } from "vitest";
import { ReadinessDashboardTab } from "@/components/interviews/readiness-dashboard-tab";
import { interviewsApi } from "@/lib/api/interviews";

beforeAll(() => {
  if (typeof globalThis.ResizeObserver === "undefined") {
    globalThis.ResizeObserver = class ResizeObserver {
      observe() {}
      unobserve() {}
      disconnect() {}
    };
  }
});

describe("Phase 6F Readiness & Coaching Analytics Dashboard", () => {
  it("renders uninflated baseline metrics and formula transparency without fake values", async () => {
    vi.spyOn(interviewsApi, "getAnalytics").mockResolvedValue({
      total_sessions: 0,
      completed_sessions: 0,
      total_answered_turns: 0,
      technical_readiness_est: 0,
      behavioral_star_est: 0,
      communication_pacing_est: 0,
      topic_coverage_pct: 0,
      self_reported_confidence_avg: null,
      distinct_categories_practiced: 0,
      total_categories: 31,
      avg_wpm: null,
      total_fillers: 0,
      speech_turns_measured: 0,
      mode_breakdown: { text: 0, voice: 0 },
      language_breakdown: [],
      category_breakdown: [],
      recent_trend: [],
      scoring_formulas: {
        technical_readiness_est: "Mean of completed technical-turn scores (0.0 if none).",
      },
      limitations_notice:
        "Scores reflect practice rubric coverage & pacing on simulated sessions only. They never predict employer hiring odds.",
      next_recommendation: "Complete at least one mock or guided interview session.",
    });
    vi.spyOn(interviewsApi, "listSessions").mockResolvedValue([]);

    render(<ReadinessDashboardTab />);

    await waitFor(() => {
      expect(screen.getByText(/Technical Practice Est\./i)).toBeInTheDocument();
    });
    expect(screen.getByText(/Not rated/i)).toBeInTheDocument();
    expect(screen.getByText(/Scoring Formulas & Methodology/i)).toBeInTheDocument();
    expect(screen.getByText(/never predict employer hiring odds/i)).toBeInTheDocument();
  });

  it("supports separate self-confidence saving, coding/SQL coaching links, and Add to Roadmap", async () => {
    vi.spyOn(interviewsApi, "getAnalytics").mockResolvedValue({
      total_sessions: 1,
      completed_sessions: 1,
      total_answered_turns: 2,
      technical_readiness_est: 71.5,
      behavioral_star_est: 0,
      communication_pacing_est: 74.4,
      topic_coverage_pct: 100,
      self_reported_confidence_avg: 4,
      distinct_categories_practiced: 1,
      total_categories: 31,
      avg_wpm: 112.0,
      total_fillers: 1,
      speech_turns_measured: 2,
      mode_breakdown: { text: 0, voice: 1 },
      language_breakdown: [{ language: "en", session_count: 1, answered_turns: 2 }],
      category_breakdown: [
        {
          category: "sql",
          answered_turns: 2,
          avg_score_est: 71.5,
          latest_score_est: 75.0,
          topic_coverage_pct: 66.7,
        },
      ],
      recent_trend: [
        {
          session_id: "sess-1",
          date: "2026-12-19",
          target_role: "Backend Engineer",
          interview_type: "sql_database",
          mode: "voice",
          technical_score_est: 71.5,
          behavioral_score_est: 0,
          communication_score_est: 74.4,
          self_reported_confidence: 4,
        },
      ],
      scoring_formulas: {
        self_reported_confidence_avg: "Strictly separate mean of 1-to-5 ratings.",
      },
      limitations_notice: "Practice rubric estimate only.",
      next_recommendation: "Practice JOINs and indexing.",
    });
    vi.spyOn(interviewsApi, "listSessions").mockResolvedValue([
      {
        id: "sess-1",
        interview_type: "sql_database",
        mode: "voice",
        session_mode: "guided_practice",
        target_role: "Backend Engineer",
        experience_level: "entry",
        difficulty: "medium",
        language: "en",
        status: "completed",
        question_count: 2,
        turns_count: 2,
        elapsed_seconds: 120,
        bookmark_count: 0,
        created_at: "2026-12-19T10:00:00Z",
      },
    ]);
    vi.spyOn(interviewsApi, "getSessionCoaching").mockResolvedValue({
      session_id: "sess-1",
      target_role: "Backend Engineer",
      interview_type: "sql_database",
      technical_score_est: 71.5,
      behavioral_score_est: 0,
      communication_score_est: 74.4,
      self_reported_confidence: 4,
      weak_categories: ["sql"],
      missed_concepts: ["covering index", "HAVING vs WHERE"],
      star_improvements: [],
      skill_gap_overlaps: ["PostgreSQL"],
      coding_recommendations: [
        {
          slug: "two-sum-pairs",
          title: "Target Sum Index Pair",
          difficulty: "easy",
          topic: "hash_maps",
          reason: "Targets core algorithmic patterns.",
          url_path: "/coding?problem=two-sum-pairs",
        },
      ],
      sql_recommendations: [
        {
          slug: "top-earners-by-dept",
          title: "Top Earners Per Department",
          difficulty: "medium",
          category: "window_functions",
          reason: "Practice read-only SQL queries in isolated sandbox.",
          url_path: "/coding?tab=sql&challenge=top-earners-by-dept",
        },
      ],
      resource_recommendations: [
        {
          slug: "postgres-docs",
          title: "PostgreSQL Official Documentation",
          provider_name: "PostgreSQL",
          url: "https://www.postgresql.org/docs/",
          access_model: "fully_free",
          reason: "Verified fully free resource.",
        },
      ],
      roadmap_task_suggestions: [
        {
          title: "Interview Revision: Practice sql core concepts",
          skill_slug: "sql",
          task_type: "interview_prep",
          estimated_minutes: 45,
          description: "Review covering indexes and HAVING vs WHERE.",
          reason: "Category average below 75/100.",
        },
      ],
      suggested_next_interview: "Run a focused 'sql' drill next.",
      application_id: "app-42",
      progress_warning: "Adding tasks reflects self-paced study intent only.",
      limitations_notice: "Practice rubric estimate only.",
    });

    const confSpy = vi.spyOn(interviewsApi, "setSessionConfidence").mockResolvedValue({
      session_id: "sess-1",
      self_reported_confidence: 5,
      note: "Saved separately from objective rubric scores.",
    });
    const addSpy = vi.spyOn(interviewsApi, "addCoachingToRoadmap").mockResolvedValue({
      roadmap_id: "rm-1",
      roadmap_title: "Backend Prep Roadmap",
      task_id: "task-9",
      title: "Interview Revision: Practice sql core concepts",
      task_status: "not_started",
      message: "Added pending task directly to roadmap 'Backend Prep Roadmap'.",
      progress_warning: "Adding tasks reflects self-paced study intent only.",
    });

    render(<ReadinessDashboardTab initialSessionId="sess-1" />);

    await waitFor(() => {
      expect(screen.getByText(/Target Sum Index Pair/i)).toBeInTheDocument();
    });
    expect(screen.getByText(/Top Earners Per Department/i)).toBeInTheDocument();
    expect(screen.getByText(/PostgreSQL Official Documentation/i)).toBeInTheDocument();
    expect(screen.getByText(/Back to Application Tracker/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "5" }));
    await waitFor(() => {
      expect(confSpy).toHaveBeenCalledWith("sess-1", 5);
    });

    fireEvent.click(screen.getByRole("button", { name: /Add to Roadmap/i }));
    await waitFor(() => {
      expect(addSpy).toHaveBeenCalledTimes(1);
    });
    expect(screen.getByText(/Added \(Backend Prep Roadmap\)/i)).toBeInTheDocument();
  });
});
