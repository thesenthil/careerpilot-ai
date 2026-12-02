import { describe, expect, it } from "vitest";
import { LEARNING_MODES } from "@/lib/api/skills";
import { WORKSPACE_NAV } from "@/lib/navigation";

describe("Phase 4 GitHub, Skill Gap & Roadmap contracts", () => {
  it("defines all six inclusive learning modes", () => {
    expect(LEARNING_MODES.map((m) => m.value)).toEqual([
      "college_student",
      "fresher",
      "campus_placement",
      "internship",
      "career_transition",
      "working_professional",
    ]);
  });

  it("includes GitHub Portfolio route inside workspace navigation without duplicates", () => {
    const hrefs = WORKSPACE_NAV.map((item) => item.href);
    expect(hrefs).toContain("/github");
    expect(new Set(hrefs).size).toBe(hrefs.length);
  });
});
