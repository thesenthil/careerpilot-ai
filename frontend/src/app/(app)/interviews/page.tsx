"use client";

import { MessageSquare } from "lucide-react";
import { ModulePlaceholder } from "@/components/layout/module-placeholder";

export default function InterviewsPage() {
  return (
    <ModulePlaceholder
      moduleNumber={4}
      title="AI Interview Preparation"
      phase="Phase 6"
      icon={MessageSquare}
      summary="Prepare behavioral (STAR), technical core, system design, and company-specific interview rounds grounded in your resume and target JD."
      plannedCapabilities={[
        "Company Interview Prep Packs with stage loops and rubric weights",
        "Resume-defense questions targeting your real experience bullets",
        "Adaptive text mock mode sharing the voice evaluation engine",
        "Multilingual prompt and feedback support",
      ]}
    />
  );
}
