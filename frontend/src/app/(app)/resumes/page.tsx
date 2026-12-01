"use client";

import Link from "next/link";
import { ArrowRight, FileText, UploadCloud } from "lucide-react";
import { ModulePlaceholder } from "@/components/layout/module-placeholder";
import { Button } from "@/components/ui/button";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

export default function ResumesPage() {
  return (
    <div className="space-y-6">
      <Card className="cp-glass">
        <CardHeader>
          <div>
            <CardTitle>Resume Upload &amp; Parsing Ready (Phase 2B)</CardTitle>
            <CardDescription>
              Upload PDF or DOCX resumes, review extracted sections, and import verified details into your Master Profile.
            </CardDescription>
          </div>
          <Link href="/resumes/upload">
            <Button>
              <UploadCloud className="h-4 w-4" />
              Upload &amp; Parse Resume
              <ArrowRight className="h-4 w-4" />
            </Button>
          </Link>
        </CardHeader>
      </Card>

      <ModulePlaceholder
        moduleNumber={1}
        title="AI Resume Builder"
        phase="Phase 2D"
        icon={FileText}
        summary="Author role-tailored resumes from your verified Master Profile with constrained rich text, live paginated preview, and single-source DOCX/PDF export."
        plannedCapabilities={[
          "Split-pane editor with 4 original ATS-friendly templates (Phase 2D)",
          "Truth-guarded AI summary & bullet improvements requiring approval (Phase 2D)",
          "Autosave, undo/redo, and immutable version snapshots (Phase 2D)",
          "Single-source DOCX + selectable-text PDF export with parity checks (Phase 2E)",
        ]}
      />
    </div>
  );
}
