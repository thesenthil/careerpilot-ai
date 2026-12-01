"use client";

import { BarChart3 } from "lucide-react";
import { ModulePlaceholder } from "@/components/layout/module-placeholder";

export default function AnalyticsPage() {
  return (
    <ModulePlaceholder
      moduleNumber={9}
      title="Readiness & Funnel Analytics"
      phase="Phase 7"
      icon={BarChart3}
      summary="Deep longitudinal charts for ATS trajectory, interview communication scores, coding velocity, and application conversion funnels."
      plannedCapabilities={[
        "ATS score trend across tailored resume iterations",
        "Technical vs behavioral vs clarity interview progression",
        "Application pipeline conversion funnel metrics",
        "Career Twin readiness projection timeline",
      ]}
    />
  );
}
