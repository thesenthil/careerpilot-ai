import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { CompanyPacksTab } from "@/components/interviews/company-packs-tab";
import { StarCoachTab } from "@/components/interviews/star-coach";
import { SystemDesignStudioTab } from "@/components/interviews/system-design-studio";
import { interviewsApi, type CompanyPack } from "@/lib/api/interviews";

const SAMPLE_PACKS: CompanyPack[] = [
  {
    id: "cp-1",
    slug: "google",
    company_name: "Google",
    company_type: "product",
    topics: ["DSA", "System Design"],
    format_guidance_md: "Structured problem solving.",
    dsa_topics: ["Graphs"],
    fundamentals: ["Big-O"],
    hr_themes: ["Motivation"],
    behavioral_themes: ["Ambiguity"],
    checklist: ["Trace edge cases"],
    source_urls: [{ label: "Google Careers", url: "https://careers.google.com/" }],
    verified_date: "2026-12-03",
    disclaimer: "No official affiliation.",
  },
  {
    id: "cp-2",
    slug: "razorpay",
    company_name: "Razorpay",
    company_type: "fintech",
    topics: ["Payments", "SQL ACID"],
    format_guidance_md: "Machine coding & consistency.",
    dsa_topics: ["State Machines"],
    fundamentals: ["Row Locks"],
    hr_themes: ["Ownership"],
    behavioral_themes: ["Reliability"],
    checklist: ["Check idempotency"],
    source_urls: [{ label: "Razorpay Jobs", url: "https://razorpay.com/jobs/" }],
    verified_date: "2026-12-03",
    disclaimer: "No official affiliation.",
  },
];

describe("Phase 6D Studios & Company Packs", () => {
  it("renders Company Packs with non-affiliation disclaimer and fintech filter", () => {
    const onLaunch = vi.fn();
    render(<CompanyPacksTab packs={SAMPLE_PACKS} onLaunchCompanyMock={onLaunch} />);
    expect(screen.getByText(/Non-Affiliation Notice/i)).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "FinTech" }));
    expect(screen.getByText(/Razorpay Preparation Blueprint/i)).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: /Launch Razorpay Mock/i }));
    expect(onLaunch).toHaveBeenCalledTimes(1);
  });

  it("evaluates STAR story via StarCoachTab cleanly", async () => {
    vi.spyOn(interviewsApi, "evaluateStar").mockResolvedValue({
      overall_star_score_est: 88,
      component_scores: { situation: 100, task: 100, action: 85, result: 70 },
      strengths: ["Clear ownership"],
      warnings: ["No verified metric detected in Result."],
      suggestions: ["Confirm actual measured number."],
      requires_metric_confirmation: true,
      polished_outline: "STAR summary",
    });

    render(<StarCoachTab />);
    fireEvent.change(screen.getByLabelText("Situation input"), {
      target: { value: "Database pool saturated during peak traffic." },
    });
    fireEvent.click(screen.getByRole("button", { name: /Analyze STAR Story/i }));
    await waitFor(() => {
      expect(screen.getByText(/STAR Structure Assessment: 88\/100/i)).toBeTruthy();
      expect(screen.getByText(/Metric Confirmation Required/i)).toBeTruthy();
    });
  });

  it("renders SystemDesignStudioTab interactive SVG blocks & evaluates notes", async () => {
    vi.spyOn(interviewsApi, "listSystemDesignScenarios").mockResolvedValue([
      {
        slug: "url-shortener",
        title: "High-Throughput URL Shortener",
        difficulty: "easy",
        target_scale: "10K RPS",
        prompt_md: "Design a fast URL shortener.",
        suggested_blocks: ["Client", "Redis Cache", "PostgreSQL"],
        key_checklist: ["Base62"],
      },
    ]);
    vi.spyOn(interviewsApi, "evaluateSystemDesign").mockResolvedValue({
      scenario_slug: "url-shortener",
      scenario_title: "High-Throughput URL Shortener",
      readiness_estimate: 92,
      covered_areas: ["Requirements & API scope"],
      missing_areas: [],
      block_count: 5,
      connection_count: 4,
      guidance: "Great foundation!",
    });

    render(<SystemDesignStudioTab />);
    await waitFor(() => {
      expect(screen.getByLabelText("Architecture diagram flow")).toBeTruthy();
    });
    fireEvent.click(screen.getByRole("button", { name: /Evaluate System Design/i }));
    await waitFor(() => {
      expect(screen.getByText(/Design Coverage Estimate: 92\/100/i)).toBeTruthy();
    });
  });
});
