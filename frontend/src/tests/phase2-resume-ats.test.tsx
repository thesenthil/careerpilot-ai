import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { ResumePreview } from "@/components/resume/resume-preview";
import type { ResumeContent } from "@/lib/api/resumes";

const SAMPLE_CONTENT: ResumeContent = {
  contact: {
    full_name: "Jordan Patel",
    email: "jordan@example.com",
    phone: "+1-555-0101",
    location: "Seattle, WA",
    linkedin_url: "",
    github_url: "https://github.com/jordanp",
    portfolio_url: "",
  },
  headline: "Backend Software Engineer",
  summary: "Built **resilient** distributed APIs with Python and FastAPI.",
  technical_skills: ["Python", "FastAPI", "PostgreSQL"],
  soft_skills: ["Ownership"],
  experiences: [
    {
      role: "Backend Engineer",
      company: "CloudScale",
      location: "Seattle",
      date_range: "2023 - Present",
      entry_type: "full_time",
      bullets: ["Cut API latency cleanly across core services."],
    },
  ],
  projects: [
    {
      name: "TraceFlow",
      url: "https://github.com/jordanp/traceflow",
      tech_stack: ["Python", "Redis"],
      bullets: ["Streamed observability events."],
    },
  ],
  educations: [
    {
      institution: "UW",
      degree: "B.S.",
      field_of_study: "Computer Science",
      year: "2023",
      gpa: "3.9",
    },
  ],
  certifications: [],
  achievements: [],
  languages: [{ name: "English", proficiency: "Native" }],
};

describe("Phase 2 ResumePreview", () => {
  it("renders structured contact, skills, experience, projects, and education cleanly", () => {
    render(
      <ResumePreview
        templateId="technical_dev"
        sectionOrder={["summary", "skills", "experience", "projects", "education", "languages"]}
        content={SAMPLE_CONTENT}
      />
    );
    expect(screen.getByText("Jordan Patel")).toBeInTheDocument();
    expect(screen.getByText("Backend Software Engineer")).toBeInTheDocument();
    expect(screen.getByText(/Python · FastAPI · PostgreSQL/)).toBeInTheDocument();
    expect(screen.getByText("TraceFlow")).toBeInTheDocument();
  });

  it("renders student_fresher template without crashing on reordered sections", () => {
    render(
      <ResumePreview
        templateId="student_fresher"
        sectionOrder={["education", "projects", "skills", "summary"]}
        content={SAMPLE_CONTENT}
      />
    );
    expect(screen.getByText("Education")).toBeInTheDocument();
    expect(screen.getByText("Projects")).toBeInTheDocument();
  });
});
