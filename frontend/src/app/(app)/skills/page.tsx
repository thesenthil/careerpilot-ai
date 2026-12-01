"use client";

import { Compass } from "lucide-react";
import { ModulePlaceholder } from "@/components/layout/module-placeholder";

export default function SkillsPage() {
  return (
    <ModulePlaceholder
      moduleNumber={6}
      title="AI Skill Gap Analyzer"
      phase="Phase 4"
      icon={Compass}
      summary="Compare your verified skills, GitHub portfolio evidence, and interview scores against target roles to prioritize high-leverage gaps."
      plannedCapabilities={[
        "Evidence-weighted skill gap classification (Critical vs Differentiator)",
        "GitHub Portfolio Analyzer extracting verified engineering signals",
        "Estimated remediation hours and readiness lift per skill",
        "Direct synchronization with Learning Roadmap and Career Twin",
      ]}
    />
  );
}
