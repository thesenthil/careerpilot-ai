import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { InterviewSetupWizard } from "@/components/interviews/setup-wizard";
import { VoiceInterviewRoom } from "@/components/interviews/voice-room";
import { interviewsApi, type InterviewSession, type VoiceCapabilityStatus } from "@/lib/api/interviews";

const MOCK_STATUS: VoiceCapabilityStatus = {
  stt_provider: "browser_web_speech",
  tts_provider: "browser_speech_synthesis",
  gemini_live_enabled: false,
  gemini_live_reason: "Disabled by design",
  local_stt_installed: false,
  local_stt_reason: "Deferred due to RAM",
  browser_web_speech_client_supported: true,
  supported_languages: ["en-US", "hi-IN", "ta-IN"],
  vendor_cloud_disclosure: "Chrome Web Speech routes snippets via browser cloud servers.",
  max_audio_upload_bytes: 15_728_640,
  audio_retention_days: 30,
  user_consents: {
    voice_audio_recording: false,
    interview_memory: false,
    microphone_speech: false,
    external_speech_provider: false,
  },
};

const MOCK_SESSION: InterviewSession = {
  id: "sess-1",
  interview_type: "technical",
  mode: "voice",
  session_mode: "guided_practice",
  feedback_timing: "per_turn",
  communication_style: "supportive",
  persona_slug: "technical_interviewer",
  target_role: "Backend Engineer",
  experience_level: "entry",
  difficulty: "adaptive",
  current_difficulty_tier: 2,
  language: "en",
  duration_minutes: 25,
  question_count: 5,
  status: "in_progress",
  context_approved: true,
  use_interview_memory: false,
  record_audio_opt_in: false,
  external_speech_opt_in: false,
  company_pack_slug: "",
  job_posting_id: null,
  application_id: null,
  started_at: new Date().toISOString(),
  paused_at: null,
  ended_at: null,
  elapsed_seconds: 10,
  bookmark_count: 0,
  metadata_json: {},
  context_snapshot_json: {},
  created_at: new Date().toISOString(),
  turns: [
    {
      id: "t-1",
      session_id: "sess-1",
      turn_index: 1,
      question_id: "q-1",
      question_category: "python",
      question_text: "Explain mutable default arguments in Python.",
      difficulty_tier: 2,
      adaptive_action: "initial",
      adaptive_reason: "Opening question",
      candidate_answer_text: "",
      answer_source: "text",
      is_skipped: false,
      is_clarification_request: false,
      is_bookmarked: false,
      bookmark_note: "",
      asked_at: new Date().toISOString(),
      answered_at: null,
      response_latency_ms: null,
      evaluation: null,
    },
  ],
};

describe("Phase 6C Voice Interview & Setup Wizard", () => {
  it("exposes interview REST + WebSocket helpers cleanly", () => {
    expect(typeof interviewsApi.createSession).toBe("function");
    expect(typeof interviewsApi.submitTurn).toBe("function");
    expect(typeof interviewsApi.getVoiceStatus).toBe("function");
    expect(typeof interviewsApi.uploadAudioClip).toBe("function");
    expect(typeof interviewsApi.purgeAllAudio).toBe("function");
  });

  it("renders setup wizard with consent-gated defaults disabled", () => {
    render(
      <InterviewSetupWizard
        defaultMode="voice"
        categories={[]}
        personas={[]}
        voiceStatus={MOCK_STATUS}
        onStart={async () => undefined}
      />
    );
    expect(screen.getByText(/Configure Personalized Interview Room/i)).toBeTruthy();
    expect(screen.getByText(/OFF by default/i)).toBeTruthy();
    expect(screen.getByLabelText(/Interview Format/i)).toBeTruthy();
  });

  it("renders VoiceInterviewRoom with cloud disclosure, editable transcript, and text fallback switch", () => {
    const onSwitch = vi.fn();
    render(
      <VoiceInterviewRoom
        session={MOCK_SESSION}
        voiceStatus={MOCK_STATUS}
        onSessionUpdated={() => undefined}
        onSwitchToTextMode={onSwitch}
      />
    );
    expect(screen.getByText(/Browser Cloud Disclosure/i)).toBeTruthy();
    expect(screen.getByText(/Recording: OFF/i)).toBeTruthy();
    expect(screen.getByLabelText(/Editable voice transcript/i)).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: /Switch to Silent Text Mode/i }));
    expect(onSwitch).toHaveBeenCalledTimes(1);
  });
});
