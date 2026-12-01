import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import LandingPage from "@/app/page";

vi.mock("next-themes", () => ({
  useTheme: () => ({ theme: "dark", setTheme: vi.fn() }),
}));

describe("LandingPage", () => {
  it("renders CareerPilot AI vision and all ten core modules", () => {
    render(<LandingPage />);
    expect(screen.getByText("CareerPilot AI")).toBeInTheDocument();
    expect(screen.getByText(/Ten Integrated Modules/i)).toBeInTheDocument();
    expect(screen.getByText("AI Resume Builder")).toBeInTheDocument();
    expect(screen.getByText("AI Voice Interviewer")).toBeInTheDocument();
    expect(screen.getByText("Career Quests & XP")).toBeInTheDocument();
  });
});
