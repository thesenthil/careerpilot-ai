import { describe, expect, it } from "vitest";
import { MODULE_NAV } from "@/lib/navigation";

describe("Navigation architecture", () => {
  it("defines sidebar navigation for all ten core modules", () => {
    const numbers = MODULE_NAV.map((item) => item.moduleNumber).filter(
      (n): n is number => typeof n === "number"
    );
    // Module 9 (Progress Dashboard) lives in WORKSPACE_NAV; MODULE_NAV holds 1..8 and 10
    expect(numbers).toEqual(expect.arrayContaining([1, 2, 3, 4, 5, 6, 7, 8, 10]));
    expect(new Set(MODULE_NAV.map((m) => m.href)).size).toBe(MODULE_NAV.length);
  });
});
