import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { ThemeToggle } from "@/components/layout/theme-toggle";
import { AuthProvider } from "@/components/providers/auth-provider";
import { ThemeProvider } from "@/components/providers/theme-provider";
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

  it("toggles between dark and light themes via ThemeToggle", () => {
    window.localStorage.clear();
    render(
      <ThemeProvider>
        <AuthProvider>
          <ThemeToggle />
        </AuthProvider>
      </ThemeProvider>
    );
    const btn = screen.getByRole("button");
    expect(btn).toHaveAttribute("aria-label", "Switch to light mode");
    fireEvent.click(btn);
    expect(btn).toHaveAttribute("aria-label", "Switch to dark mode");
    expect(document.documentElement.classList.contains("light")).toBe(true);
    expect(document.documentElement.classList.contains("dark")).toBe(false);
    expect(document.documentElement.style.colorScheme).toBe("light");
    expect(window.localStorage.getItem("careerpilot_theme")).toBe("light");
  });
});
