"use client";

import { Flame } from "lucide-react";
import { ModulePlaceholder } from "@/components/layout/module-placeholder";

export default function QuestsPage() {
  return (
    <ModulePlaceholder
      moduleNumber={10}
      title="Career Quests, Gamification & Career Twin"
      phase="Phase 7"
      icon={Flame}
      summary="Stay consistent with verified XP, daily streaks, readiness tiers, skill quests, and interactive Career Twin 'What-If' simulations."
      plannedCapabilities={[
        "XP rewards tied strictly to real ATS, roadmap, coding, and interview milestones",
        "Daily consistency streaks with streak-freeze protection",
        "Career Twin digital readiness simulation across target roles",
        "Personalized Career Assistant drawer grounded in Twin & Memory",
      ]}
    />
  );
}
