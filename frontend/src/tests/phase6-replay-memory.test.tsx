import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import {
  InterviewMemoryTab,
  InterviewReplayTab,
} from "@/components/interviews/replay-memory-tabs";
import { interviewsApi, type VoiceCapabilityStatus } from "@/lib/api/interviews";

const VOICE_STATUS: VoiceCapabilityStatus = {
  stt_provider: "browser_web_speech",
  tts_provider: "browser_speech_synthesis",
  gemini_live_enabled: false,
  gemini_live_reason: "Disabled",
  local_stt_installed: false,
  local_stt_reason: "Deferred",
  browser_web_speech_client_supported: true,
  supported_languages: ["en-US", "hi-IN", "ta-IN"],
  vendor_cloud_disclosure: "Cloud speech disclosure",
  max_audio_upload_bytes: 15_728_640,
  audio_retention_days: 30,
  user_consents: {
    voice_audio_recording: false,
    interview_memory: true,
    microphone_speech: false,
    external_speech_provider: false,
  },
};

describe("Phase 6E Replay & Interview Memory Tabs", () => {
  it("renders InterviewReplayTab with speech metrics, methodology note, and export control", async () => {
    vi.spyOn(interviewsApi, "listSessions").mockResolvedValue([
      {
        id: "s-1",
        interview_type: "technical",
        mode: "voice",
        session_mode: "guided_practice",
        target_role: "Backend Engineer",
        experience_level: "entry",
        difficulty: "adaptive",
        language: "en",
        status: "completed",
        question_count: 2,
        turns_count: 2,
        elapsed_seconds: 95,
        bookmark_count: 1,
        created_at: new Date().toISOString(),
      },
    ]);
    vi.spyOn(interviewsApi, "getReplay").mockResolvedValue({
      session: {
        id: "s-1",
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
        question_count: 2,
        status: "completed",
        context_approved: true,
        use_interview_memory: false,
        record_audio_opt_in: false,
        external_speech_opt_in: false,
        company_pack_slug: "",
        job_posting_id: null,
        application_id: null,
        started_at: new Date().toISOString(),
        paused_at: null,
        ended_at: new Date().toISOString(),
        elapsed_seconds: 95,
        bookmark_count: 1,
        metadata_json: {},
        context_snapshot_json: {},
        created_at: new Date().toISOString(),
        turns: [
          {
            id: "t-1",
            session_id: "s-1",
            turn_index: 1,
            question_id: "q-1",
            question_category: "python",
            question_text: "Explain Python mutable default arguments.",
            difficulty_tier: 2,
            adaptive_action: "initial",
            adaptive_reason: "Initial",
            candidate_answer_text: "Default lists evaluate once at def time.",
            answer_source: "web_speech",
            is_skipped: false,
            is_clarification_request: false,
            is_bookmarked: true,
            bookmark_note: "",
            asked_at: new Date().toISOString(),
            answered_at: new Date().toISOString(),
            response_latency_ms: 1500,
            evaluation: {
              overall_score_est: 84,
              dimension_scores: { concept_coverage: 80 },
              strengths: ["Addressed def-time trap"],
              missing_concepts: [],
              incorrect_statements: [],
              suggested_improvements: [],
              evaluation_mode: "deterministic_rubric",
              disclaimer: "Estimated score only",
            },
          },
        ],
      },
      speech_metrics: [
        {
          id: "m-1",
          turn_id: "t-1",
          duration_seconds: 10,
          word_count: 7,
          estimated_wpm: 42,
          filler_word_count: 0,
          filler_words: {},
          repeated_phrases: [],
          pause_duration_ms: 500,
          response_latency_ms: 1500,
          transcript_edited: false,
          measurement_source: "web_speech_transcript",
          methodology_note: "Objective counts only; never scores accents, personality, or emotion.",
        },
      ],
      events: [],
      audio_artifact_count: 0,
      report_summary_md: "Completed 1 turn cleanly.",
      technical_score_est: 84,
      behavioral_score_est: 0,
      communication_score_est: 85.6,
      missed_concepts: [],
      disclaimer: "Educational preparation summary; never a hiring probability.",
    });

    render(<InterviewReplayTab initialSessionId="s-1" voiceStatus={VOICE_STATUS} />);
    await waitFor(() => {
      expect(screen.getByText(/Words: 7/i)).toBeTruthy();
      expect(screen.getByText(/never scores accents, personality, or emotion/i)).toBeTruthy();
      expect(screen.getByRole("button", { name: /Export .md/i })).toBeTruthy();
    });
  });

  it("renders InterviewMemoryTab verify & purge user controls cleanly", async () => {
    vi.spyOn(interviewsApi, "listMemories").mockResolvedValue([
      {
        id: "mem-1",
        source_session_id: "s-1",
        memory_type: "weak_topic",
        topic: "python",
        insight_text: "Revisit Python GIL multiprocessing tradeoffs.",
        evidence_excerpt: "...",
        confidence: 0.75,
        user_verified: false,
        is_active: true,
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
      },
    ]);
    const updSpy = vi.spyOn(interviewsApi, "updateMemory").mockResolvedValue({
      id: "mem-1",
      source_session_id: "s-1",
      memory_type: "weak_topic",
      topic: "python",
      insight_text: "Revisit Python GIL multiprocessing tradeoffs.",
      evidence_excerpt: "...",
      confidence: 0.75,
      user_verified: true,
      is_active: true,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    });

    render(<InterviewMemoryTab voiceStatus={VOICE_STATUS} />);
    await waitFor(() => {
      expect(screen.getByText(/Revisit Python GIL/i)).toBeTruthy();
    });
    fireEvent.click(screen.getByRole("button", { name: "Verify" }));
    await waitFor(() => {
      expect(updSpy).toHaveBeenCalledWith("mem-1", { user_verified: true });
      expect(screen.getByText(/Verified by You/i)).toBeTruthy();
    });
  });
});
