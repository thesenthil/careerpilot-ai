import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import CodingWorkspacePage from "@/app/(app)/coding/page";
import { AlgoVisualizer } from "@/components/coding/algo-visualizer";
import { codingApi } from "@/lib/api/coding";

vi.mock("@monaco-editor/react", () => ({
  default: ({ value, onChange }: { value: string; onChange?: (v: string) => void }) => (
    <textarea
      aria-label="Monaco Mock Editor"
      value={value}
      onChange={(e) => onChange?.(e.target.value)}
    />
  ),
}));

describe("Coding Workspace (Phase 5C)", () => {
  it("exposes Coding API wrapper endpoints cleanly", () => {
    expect(typeof codingApi.listProblems).toBe("function");
    expect(typeof codingApi.runCode).toBe("function");
    expect(typeof codingApi.submitSolution).toBe("function");
    expect(typeof codingApi.saveDraft).toBe("function");
    expect(typeof codingApi.executeSql).toBe("function");
    expect(typeof codingApi.listPlacementTracks).toBe("function");
    expect(typeof codingApi.startAssessment).toBe("function");
    expect(typeof codingApi.getAnalytics).toBe("function");
  });

  it("renders AlgoVisualizer cleanly and advances deterministic steps without eval", () => {
    render(<AlgoVisualizer />);
    expect(screen.getByText(/Deterministic Algorithm Visualizer/i)).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Dijkstra Shortest Path" }));
    expect(screen.getByText(/Shortest Distances from A/i)).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: /Step Forward/i }));
    expect(screen.getByText(/Step 2/i)).toBeTruthy();
  });

  it("renders problem library and truthful offline sandbox banner", async () => {
    vi.spyOn(codingApi, "workerHealth").mockResolvedValue({
      execution_enabled: false,
      worker_configured: false,
      worker_reachable: false,
      worker_provider: "judge0_disabled",
      sandbox_isolation_mode: "isolated_worker_required_disabled",
      max_concurrent: 2,
      pending_jobs: 0,
      available_languages: [],
      blocker_reason: "Sandbox requires cgroup v1 Linux worker.",
    });
    vi.spyOn(codingApi, "runtimes").mockResolvedValue([
      {
        language: "python",
        display_name: "Python 3",
        monaco_language: "python",
        judge0_language_id: 71,
        version_label: "Python 3.x",
        is_available: false,
        is_verified: false,
        unavailable_reason: "Offline",
      },
    ]);
    vi.spyOn(codingApi, "listTopics").mockResolvedValue([]);
    vi.spyOn(codingApi, "listProblems").mockResolvedValue({
      items: [
        {
          id: "p1",
          slug: "equilibrium-energy-pivot",
          title: "Equilibrium Energy Pivot",
          difficulty: "easy",
          primary_topic_slug: "arrays",
          topic_tags: ["arrays"],
          expected_time_complexity: "O(n)",
          expected_space_complexity: "O(1)",
          source_type: "curated",
          verification_status: "verified",
          is_assessment_eligible: true,
          is_solved: false,
        },
      ],
      total: 1,
      limit: 100,
      offset: 0,
    });
    vi.spyOn(codingApi, "listSubmissions").mockResolvedValue([]);
    vi.spyOn(codingApi, "getProblem").mockResolvedValue({
      id: "p1",
      slug: "equilibrium-energy-pivot",
      title: "Equilibrium Energy Pivot",
      difficulty: "easy",
      primary_topic_slug: "arrays",
      topic_tags: ["arrays"],
      statement_md: "Find pivot index.",
      input_format_md: "n and array",
      output_format_md: "index",
      constraints_md: "1 <= n <= 10^5",
      examples_json: [],
      expected_time_complexity: "O(n)",
      expected_space_complexity: "O(1)",
      hints_level1_to_4: ["Use prefix sums."],
      source_type: "curated",
      verification_status: "verified",
      is_assessment_eligible: true,
      current_version_number: 1,
      starters_by_language: { python: "print(1)" },
      public_test_cases: [],
      hidden_test_count: 3,
      drafts: [],
      is_solved: false,
    });

    render(<CodingWorkspacePage />);
    await waitFor(() => {
      expect(screen.getByText("Equilibrium Energy Pivot")).toBeInTheDocument();
    });
    expect(screen.getByText(/Sandbox Worker Offline/i)).toBeInTheDocument();
    vi.restoreAllMocks();
  });
});
