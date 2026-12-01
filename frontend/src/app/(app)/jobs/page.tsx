"use client";

import { Briefcase } from "lucide-react";
import { ModulePlaceholder } from "@/components/layout/module-placeholder";

export default function JobsPage() {
  return (
    <ModulePlaceholder
      moduleNumber={3}
      title="AI Job Matching & Application Copilot"
      phase="Phase 3"
      icon={Briefcase}
      summary="Import or discover verified postings, decode hidden JD signals, compute semantic fit scores, and track applications across a Kanban pipeline."
      plannedCapabilities={[
        "JD Decoder extracting must-haves, seniority, and red flags",
        "Hybrid pgvector semantic + hard-constraint fit scoring",
        "Kanban & table tracker from Saved to Offer",
        "Truth-grounded cover letter and outreach email Copilot",
      ]}
    />
  );
}
