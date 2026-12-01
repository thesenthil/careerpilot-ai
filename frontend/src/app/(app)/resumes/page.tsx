"use client";

import { FileText } from "lucide-react";
import { ModulePlaceholder } from "@/components/layout/module-placeholder";

export default function ResumesPage() {
  return (
    <ModulePlaceholder
      moduleNumber={1}
      title="AI Resume Builder"
      phase="Phase 2"
      icon={FileText}
      summary="Author role-tailored resumes from your verified Master Profile with constrained rich text, live paginated preview, and single-source DOCX/PDF export."
      plannedCapabilities={[
        "Import existing PDF/DOCX resumes into structured profile drafts",
        "Split-pane editor with ping-pong buffered live PDF preview",
        "Truth-guarded bullet rewriting linked to verified profile facts",
        "Single-source DOCX + ATS-safe PDF export with parity verification",
      ]}
    />
  );
}
