"use client";

import { Map } from "lucide-react";
import { ModulePlaceholder } from "@/components/layout/module-placeholder";

export default function RoadmapPage() {
  return (
    <ModulePlaceholder
      moduleNumber={7}
      title="Personalized AI Learning Roadmap"
      phase="Phase 4"
      icon={Map}
      summary="Generate phased, weekly study plans ordered by prerequisites and grounded in curated RAG learning resources."
      plannedCapabilities={[
        "Weekly milestone generator scaled to your study hour budget",
        "RAG-grounded reference notes and practice problems",
        "Milestone check-offs updating skill mastery and Career Twin",
        "Adaptive re-planning when target roles change",
      ]}
    />
  );
}
