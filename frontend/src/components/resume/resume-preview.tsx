import type { ResumeContent, TemplateId } from "@/lib/api/resumes";

const SECTION_LABELS: Record<string, string> = {
  summary: "Professional Summary",
  skills: "Skills",
  experience: "Experience",
  projects: "Projects",
  education: "Education",
  certifications: "Certifications",
  achievements: "Achievements",
  languages: "Languages",
};

function renderFormattedText(text: string) {
  const parts = text.split(/(\*\*[^*]+\*\*)/g);
  return parts.map((part, i) =>
    part.startsWith("**") && part.endsWith("**") ? (
      <strong key={i} className="font-semibold">
        {part.slice(2, -2)}
      </strong>
    ) : (
      <span key={i}>{part}</span>
    )
  );
}

export function ResumePreview({
  templateId,
  sectionOrder,
  content,
}: {
  templateId: TemplateId;
  sectionOrder: string[];
  content: ResumeContent;
}) {
  const isClassic = templateId === "professional";
  const isMinimal = templateId === "modern_minimal";
  const isStudent = templateId === "student_fresher";
  const isTech = templateId === "technical_dev";

  const contactBits = [
    content.contact.email,
    content.contact.phone,
    content.contact.location,
    content.contact.linkedin_url,
    content.contact.github_url,
    content.contact.portfolio_url,
  ].filter(Boolean);

  const headingClass = isClassic
    ? "border-b border-zinc-800 pb-0.5 text-[11px] font-bold tracking-wider text-zinc-900 uppercase"
    : isMinimal
      ? "text-[11px] font-semibold tracking-widest text-zinc-500 uppercase"
      : isStudent
        ? "border-b-2 border-violet-600/70 pb-0.5 text-[11px] font-bold tracking-wide text-violet-900 uppercase"
        : "border-b border-blue-700/60 pb-0.5 font-mono text-[11px] font-bold tracking-wider text-blue-950 uppercase";

  const renderSection = (key: string) => {
    switch (key) {
      case "summary":
        if (!content.summary.trim()) return null;
        return (
          <section key={key} className="space-y-1">
            <h2 className={headingClass}>{SECTION_LABELS[key]}</h2>
            <p className="text-[11.5px] leading-relaxed text-zinc-800">
              {renderFormattedText(content.summary)}
            </p>
          </section>
        );
      case "skills":
        if (content.technical_skills.length === 0 && content.soft_skills.length === 0) return null;
        return (
          <section key={key} className="space-y-1">
            <h2 className={headingClass}>{SECTION_LABELS[key]}</h2>
            {content.technical_skills.length > 0 && (
              <p className={`text-[11px] text-zinc-800 ${isTech ? "font-mono text-[10.5px]" : ""}`}>
                <strong className="font-semibold">Technical:</strong>{" "}
                {content.technical_skills.join(" · ")}
              </p>
            )}
            {content.soft_skills.length > 0 && (
              <p className="text-[11px] text-zinc-800">
                <strong className="font-semibold">Core Competencies:</strong>{" "}
                {content.soft_skills.join(" · ")}
              </p>
            )}
          </section>
        );
      case "experience":
        if (content.experiences.length === 0) return null;
        return (
          <section key={key} className="space-y-2">
            <h2 className={headingClass}>{SECTION_LABELS[key]}</h2>
            {content.experiences.map((exp, idx) => (
              <div key={idx} className="space-y-0.5">
                <div className="flex items-baseline justify-between gap-2 text-[11.5px]">
                  <span className="font-semibold text-zinc-950">
                    {exp.role || "Role"}
                    {exp.company ? ` — ${exp.company}` : ""}
                    {exp.entry_type === "internship" ? " (Internship)" : ""}
                  </span>
                  <span className="shrink-0 text-[10.5px] text-zinc-600">
                    {[exp.location, exp.date_range].filter(Boolean).join(" · ")}
                  </span>
                </div>
                {exp.bullets.length > 0 && (
                  <ul className="list-disc space-y-0.5 pl-4 text-[11px] text-zinc-800">
                    {exp.bullets.filter(Boolean).map((b, bi) => (
                      <li key={bi}>{renderFormattedText(b)}</li>
                    ))}
                  </ul>
                )}
              </div>
            ))}
          </section>
        );
      case "projects":
        if (content.projects.length === 0) return null;
        return (
          <section key={key} className="space-y-2">
            <h2 className={headingClass}>{SECTION_LABELS[key]}</h2>
            {content.projects.map((proj, idx) => (
              <div key={idx} className="space-y-0.5">
                <div className="flex items-baseline justify-between gap-2 text-[11.5px]">
                  <span className="font-semibold text-zinc-950">{proj.name || "Project"}</span>
                  {proj.tech_stack.length > 0 && (
                    <span className="font-mono text-[10px] text-zinc-600">
                      {proj.tech_stack.join(", ")}
                    </span>
                  )}
                </div>
                {proj.bullets.length > 0 && (
                  <ul className="list-disc space-y-0.5 pl-4 text-[11px] text-zinc-800">
                    {proj.bullets.filter(Boolean).map((b, bi) => (
                      <li key={bi}>{renderFormattedText(b)}</li>
                    ))}
                  </ul>
                )}
              </div>
            ))}
          </section>
        );
      case "education":
        if (content.educations.length === 0) return null;
        return (
          <section key={key} className="space-y-1.5">
            <h2 className={headingClass}>{SECTION_LABELS[key]}</h2>
            {content.educations.map((ed, idx) => (
              <div key={idx} className="flex items-baseline justify-between text-[11px] text-zinc-800">
                <span>
                  <strong className="font-semibold text-zinc-950">{ed.institution}</strong> —{" "}
                  {ed.degree}
                  {ed.field_of_study ? ` (${ed.field_of_study})` : ""}
                </span>
                <span className="shrink-0 text-[10.5px] text-zinc-600">
                  {[ed.year, ed.gpa ? `GPA: ${ed.gpa}` : ""].filter(Boolean).join(" · ")}
                </span>
              </div>
            ))}
          </section>
        );
      case "certifications":
        if (content.certifications.length === 0) return null;
        return (
          <section key={key} className="space-y-1">
            <h2 className={headingClass}>{SECTION_LABELS[key]}</h2>
            {content.certifications.map((cert, idx) => (
              <p key={idx} className="text-[11px] text-zinc-800">
                <strong className="font-semibold">{cert.name}</strong>
                {cert.issuer ? ` — ${cert.issuer}` : ""}
                {cert.credential_id ? ` (${cert.credential_id})` : ""}
              </p>
            ))}
          </section>
        );
      case "achievements":
        if (content.achievements.length === 0) return null;
        return (
          <section key={key} className="space-y-1">
            <h2 className={headingClass}>{SECTION_LABELS[key]}</h2>
            <ul className="list-disc space-y-0.5 pl-4 text-[11px] text-zinc-800">
              {content.achievements.map((ach, idx) => (
                <li key={idx}>
                  <strong className="font-semibold">{ach.title}</strong>
                  {ach.context ? ` — ${ach.context}` : ""}
                  {ach.date_label ? ` (${ach.date_label})` : ""}
                </li>
              ))}
            </ul>
          </section>
        );
      case "languages":
        if (content.languages.length === 0) return null;
        return (
          <section key={key} className="space-y-1">
            <h2 className={headingClass}>{SECTION_LABELS[key]}</h2>
            <p className="text-[11px] text-zinc-800">
              {content.languages.map((l) => `${l.name} (${l.proficiency})`).join(" · ")}
            </p>
          </section>
        );
      default:
        return null;
    }
  };

  return (
    <div
      className={`mx-auto min-h-[780px] w-full max-w-[720px] rounded-md bg-white p-8 text-zinc-900 shadow-lg ring-1 ring-zinc-200 ${
        isClassic ? "font-serif" : "font-sans"
      }`}
    >
      {/* Header */}
      <header
        className={`mb-4 pb-3 ${
          isMinimal
            ? "border-b border-zinc-200"
            : isStudent
              ? "border-b-2 border-violet-600/80"
              : isTech
                ? "border-b border-blue-700/60"
                : "border-b-2 border-zinc-900 text-center"
        }`}
      >
        <h1 className="text-xl font-bold tracking-tight text-zinc-950">
          {content.contact.full_name || "Your Name"}
        </h1>
        {content.headline && (
          <p className="mt-0.5 text-xs font-medium text-zinc-600">{content.headline}</p>
        )}
        {contactBits.length > 0 && (
          <p className="mt-1.5 text-[10.5px] text-zinc-600">{contactBits.join(" | ")}</p>
        )}
      </header>

      {/* Ordered ATS Sections */}
      <div className="space-y-3.5">{sectionOrder.map((sec) => renderSection(sec))}</div>
    </div>
  );
}
