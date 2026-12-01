"use client";

import { Mic } from "lucide-react";
import { ModulePlaceholder } from "@/components/layout/module-placeholder";

export default function VoiceInterviewPage() {
  return (
    <ModulePlaceholder
      moduleNumber={5}
      title="Real-Time AI Voice Interviewer"
      phase="Phase 6"
      icon={Mic}
      summary="Conduct hands-free adaptive spoken interviews with VAD, echo/silence guards, automatic text fallback, Interview Replay, and AI Interview Memory."
      plannedCapabilities={[
        "WebSocket/WebRTC voice transport with Silero VAD & echo check",
        "Adaptive difficulty scaling (L1–L4) per candidate turn",
        "Interview Replay with synchronized transcript and rewrite suggestions",
        "Longitudinal AI Interview Memory tracking recurring blind spots",
      ]}
    />
  );
}
