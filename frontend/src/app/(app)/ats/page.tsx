"use client";

import { FileSearch } from "lucide-react";
import { ModulePlaceholder } from "@/components/layout/module-placeholder";

export default function AtsPage() {
  return (
    <ModulePlaceholder
      moduleNumber={2}
      title="AI ATS Resume Analyzer"
      phase="Phase 2"
      icon={FileSearch}
      summary="Combine deterministic evidence checks with Gemini ClaimCheck semantic auditing, 10-second recruiter scans, and exact-match rewrite diffs."
      plannedCapabilities={[
        "Offline deterministic scoring for structure, action verbs, and metrics",
        "Role Evidence Score decomposing requirement-to-evidence coverage",
        "ClaimCheck verification flagging unverified claims",
        "Accept/reject inline rewrite diffs with stale-review tracking",
      ]}
    />
  );
}
