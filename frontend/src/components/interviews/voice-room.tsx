"use client";

import {
  Bookmark,
  Keyboard,
  Mic,
  MicOff,
  Pause,
  Play,
  Send,
  SkipForward,
  Square,
  Trash2,
  Volume2,
  VolumeX,
} from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Textarea } from "@/components/ui/input";
import {
  buildInterviewWsUrl,
  interviewsApi,
  type AudioArtifact,
  type InterviewSession,
  type TurnStepResult,
  type TurnSubmitPayload,
  type VoiceCapabilityStatus,
} from "@/lib/api/interviews";

interface SpeechRecognitionAlt {
  transcript: string;
}
interface SpeechRecognitionResultItem {
  isFinal: boolean;
  0: SpeechRecognitionAlt;
}
interface SpeechRecognitionEventLike {
  results: ArrayLike<SpeechRecognitionResultItem>;
}
interface BrowserSpeechRecognizer {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  onresult: ((ev: SpeechRecognitionEventLike) => void) | null;
  onerror: ((ev: { error?: string }) => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
}

const LANG_BCP47: Record<string, string> = {
  en: "en-US",
  hi: "hi-IN",
  ta: "ta-IN",
};

interface VoiceInterviewRoomProps {
  session: InterviewSession;
  voiceStatus: VoiceCapabilityStatus | null;
  onSessionUpdated: (sess: InterviewSession) => void;
  onSwitchToTextMode: () => void;
}

export function VoiceInterviewRoom({
  session,
  voiceStatus,
  onSessionUpdated,
  onSwitchToTextMode,
}: VoiceInterviewRoomProps) {
  const [wsState, setWsState] = useState<"connecting" | "connected" | "fallback_rest">(
    "connecting"
  );
  const [transcript, setTranscript] = useState("");
  const [editedTranscript, setEditedTranscript] = useState(false);
  const [listening, setListening] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [autoSpeak, setAutoSpeak] = useState(true);
  const [speechRate, setSpeechRate] = useState(1.0);
  const [micLevel, setMicLevel] = useState(0);
  const [busy, setBusy] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [clarification, setClarification] = useState<string | null>(null);
  const [cloudConsentAck, setCloudConsentAck] = useState(
    Boolean(
      session.external_speech_opt_in ||
        voiceStatus?.user_consents?.microphone_speech ||
        voiceStatus?.user_consents?.external_speech_provider
    )
  );
  const [audioClips, setAudioClips] = useState<AudioArtifact[]>([]);
  const [recordedBlob, setRecordedBlob] = useState<Blob | null>(null);

  const wsRef = useRef<WebSocket | null>(null);
  const recogRef = useRef<BrowserSpeechRecognizer | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const recorderRef = useRef<MediaRecorder | null>(null);
  const audioCtxRef = useRef<AudioContext | null>(null);
  const rafRef = useRef<number | null>(null);
  const shownAtRef = useRef<number>(Date.now());
  const pendingTurnResolveRef = useRef<((res: TurnStepResult) => void) | null>(null);

  const webSpeechSupported =
    typeof window !== "undefined" &&
    Boolean(
      (window as unknown as { SpeechRecognition?: unknown }).SpeechRecognition ||
        (window as unknown as { webkitSpeechRecognition?: unknown }).webkitSpeechRecognition
    );
  const ttsSupported = typeof window !== "undefined" && "speechSynthesis" in window;
  const activeTurn = session.turns.find((t) => !t.answered_at && !t.is_skipped) || null;
  const completedTurns = session.turns.filter((t) => t.answered_at || t.is_skipped);

  const stopMeterAndStream = useCallback(() => {
    if (rafRef.current !== null) {
      cancelAnimationFrame(rafRef.current);
      rafRef.current = null;
    }
    if (recorderRef.current && recorderRef.current.state !== "inactive") {
      try {
        recorderRef.current.stop();
      } catch {
        // ignore stop race
      }
    }
    if (audioCtxRef.current) {
      void audioCtxRef.current.close().catch(() => undefined);
      audioCtxRef.current = null;
    }
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
    }
    setMicLevel(0);
  }, []);

  const stopSpeaking = useCallback(() => {
    if (ttsSupported) {
      window.speechSynthesis.cancel();
    }
    setSpeaking(false);
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(
        JSON.stringify({ type: "interrupt_tts", turn_index: activeTurn?.turn_index || 0 })
      );
    }
  }, [activeTurn?.turn_index, ttsSupported]);

  const speakText = useCallback(
    (text: string) => {
      if (!ttsSupported || !text.trim()) return;
      window.speechSynthesis.cancel();
      const utter = new SpeechSynthesisUtterance(text);
      utter.lang = LANG_BCP47[session.language] || "en-US";
      utter.rate = speechRate;
      utter.onstart = () => setSpeaking(true);
      utter.onend = () => setSpeaking(false);
      utter.onerror = () => setSpeaking(false);
      window.speechSynthesis.speak(utter);
    },
    [session.language, speechRate, ttsSupported]
  );

  // Connect authenticated WebSocket with graceful REST fallback
  useEffect(() => {
    if (typeof window === "undefined" || typeof WebSocket === "undefined") {
      setWsState("fallback_rest");
      return;
    }
    let alive = true;
    try {
      const ws = new WebSocket(buildInterviewWsUrl(session.id));
      wsRef.current = ws;
      ws.onopen = () => {
        if (alive) setWsState("connected");
      };
      ws.onmessage = (event) => {
        try {
          const msg = JSON.parse(String(event.data)) as {
            type: string;
            session?: InterviewSession;
            data?: TurnStepResult;
            detail?: string;
          };
          if (msg.type === "session.sync" && msg.session) {
            onSessionUpdated(msg.session);
          } else if (msg.type === "turn.result" && msg.data) {
            onSessionUpdated(msg.data.session);
            if (msg.data.clarification_text) {
              setClarification(msg.data.clarification_text);
            }
            if (pendingTurnResolveRef.current) {
              pendingTurnResolveRef.current(msg.data);
              pendingTurnResolveRef.current = null;
            }
          } else if (msg.type === "error" && msg.detail) {
            setErrorMsg(msg.detail);
          }
        } catch {
          // ignore malformed frames
        }
      };
      ws.onerror = () => {
        if (alive) setWsState("fallback_rest");
      };
      ws.onclose = () => {
        if (alive) setWsState("fallback_rest");
      };
      return () => {
        alive = false;
        ws.close();
        wsRef.current = null;
      };
    } catch {
      setWsState("fallback_rest");
    }
    return undefined;
  }, [onSessionUpdated, session.id]);

  // Speak new prompts automatically when enabled
  useEffect(() => {
    shownAtRef.current = Date.now();
    if (activeTurn && autoSpeak && session.status === "in_progress") {
      speakText(activeTurn.question_text);
    }
  }, [activeTurn?.id]); // eslint-disable-line react-hooks/exhaustive-deps

  // Load saved opt-in audio clips when enabled
  useEffect(() => {
    if (session.record_audio_opt_in) {
      void interviewsApi.listAudioClips(session.id).then(setAudioClips).catch(() => undefined);
    }
  }, [session.id, session.record_audio_opt_in]);

  useEffect(() => {
    return () => {
      stopMeterAndStream();
      if (recogRef.current) {
        try {
          recogRef.current.stop();
        } catch {
          // ignore cleanup stop
        }
      }
      if (typeof window !== "undefined" && "speechSynthesis" in window) {
        window.speechSynthesis.cancel();
      }
    };
  }, [stopMeterAndStream]);

  async function startMicrophone() {
    setErrorMsg(null);
    if (!cloudConsentAck) {
      setErrorMsg(
        "Please confirm the Browser Cloud Speech acknowledgement checkbox before starting mic input, " +
          "or switch to Text Mode."
      );
      return;
    }
    if (!webSpeechSupported) {
      setErrorMsg(
        "Web Speech API is unavailable in this browser. Switching or typing in Text Mode works identically."
      );
      return;
    }

    stopSpeaking();
    const SpeechRecCtor = (
      window as unknown as {
        SpeechRecognition?: new () => BrowserSpeechRecognizer;
        webkitSpeechRecognition?: new () => BrowserSpeechRecognizer;
      }
    ).SpeechRecognition ||
      (
        window as unknown as {
          webkitSpeechRecognition?: new () => BrowserSpeechRecognizer;
        }
      ).webkitSpeechRecognition;

    if (!SpeechRecCtor) return;

    const rec = new SpeechRecCtor();
    rec.lang = LANG_BCP47[session.language] || "en-US";
    rec.continuous = true;
    rec.interimResults = true;
    rec.onresult = (ev) => {
      let combined = "";
      for (let i = 0; i < ev.results.length; i += 1) {
        combined += `${ev.results[i][0]?.transcript || ""} `;
      }
      setTranscript(combined.trim());
    };
    rec.onerror = (ev) => {
      setErrorMsg(
        `Speech recognition error (${ev.error || "unavailable"}). You can edit text directly or switch to Text Mode.`
      );
      setListening(false);
    };
    rec.onend = () => {
      setListening(false);
    };

    try {
      rec.start();
      recogRef.current = rec;
      setListening(true);
    } catch {
      setErrorMsg("Could not start SpeechRecognition; type or use Text Fallback below.");
      return;
    }

    // Optional mic energy meter + consent-gated MediaRecorder
    if (navigator.mediaDevices?.getUserMedia) {
      try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        streamRef.current = stream;

        if ("AudioContext" in window) {
          const ctx = new AudioContext();
          audioCtxRef.current = ctx;
          const src = ctx.createMediaStreamSource(stream);
          const analyser = ctx.createAnalyser();
          analyser.fftSize = 256;
          src.connect(analyser);
          const bins = new Uint8Array(analyser.frequencyBinCount);
          const tick = () => {
            analyser.getByteFrequencyData(bins);
            const avg = bins.reduce((a, b) => a + b, 0) / Math.max(1, bins.length);
            setMicLevel(Math.min(100, Math.round((avg / 128) * 100)));
            rafRef.current = requestAnimationFrame(tick);
          };
          rafRef.current = requestAnimationFrame(tick);
        }

        if (session.record_audio_opt_in && typeof MediaRecorder !== "undefined") {
          const chunks: BlobPart[] = [];
          const mr = new MediaRecorder(stream);
          recorderRef.current = mr;
          mr.ondataavailable = (ev) => {
            if (ev.data.size > 0) chunks.push(ev.data);
          };
          mr.onstop = () => {
            if (chunks.length > 0) {
              setRecordedBlob(new Blob(chunks, { type: "audio/webm" }));
            }
          };
          mr.start();
        }
      } catch {
        // Meter/recorder permission declined; STT can still continue or user edits text
      }
    }
  }

  function stopMicrophone() {
    if (recogRef.current) {
      try {
        recogRef.current.stop();
      } catch {
        // ignore stop race
      }
      recogRef.current = null;
    }
    setListening(false);
    stopMeterAndStream();
  }

  async function dispatchTurn(action: TurnSubmitPayload["action"]) {
    if (!activeTurn || busy) return;
    stopMicrophone();
    stopSpeaking();
    setBusy(true);
    setErrorMsg(null);
    setClarification(null);

    const now = Date.now();
    const latency = Math.max(0, now - shownAtRef.current);
    const payload: TurnSubmitPayload = {
      answer_text: transcript,
      answer_source: editedTranscript ? "web_speech_edited" : "web_speech",
      action,
      client_turn_id: `${session.id}-${activeTurn.turn_index}-${action}-${now}`,
      response_latency_ms: latency,
      duration_seconds: Math.round((latency / 1000) * 10) / 10,
      transcript_edited: editedTranscript,
    };

    try {
      const result = await interviewsApi.submitTurn(session.id, payload);
      onSessionUpdated(result.session);
      if (result.clarification_text) {
        setClarification(result.clarification_text);
      }
      if (action !== "clarify") {
        if (recordedBlob && session.record_audio_opt_in) {
          try {
            const uploaded = await interviewsApi.uploadAudioClip(
              session.id,
              recordedBlob,
              `turn-${activeTurn.turn_index}.webm`,
              activeTurn.id,
              payload.duration_seconds
            );
            setAudioClips((prev) => [...prev, uploaded]);
            setRecordedBlob(null);
          } catch {
            // Do not fail turn if optional clip upload failed
          }
        }
        setTranscript("");
        setEditedTranscript(false);
      }
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to submit turn.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div
      className="space-y-4"
      onKeyDown={(e) => {
        if (e.key === "Escape" && speaking) {
          stopSpeaking();
        }
      }}
    >
      {/* Status & Vendor Disclosure Header */}
      <Alert
        variant="info"
        title="Voice Architecture & Browser Cloud Disclosure"
        message={
          voiceStatus?.vendor_cloud_disclosure ||
          "Browser Web Speech API recognition in Chrome/Edge sends audio snippets to browser-vendor cloud servers rather than local device Whisper."
        }
      />
      <div className="flex flex-wrap items-center gap-2">
        <Badge tone={wsState === "connected" ? "emerald" : "neutral"}>
          Transport: {wsState === "connected" ? "WebSocket Live" : "REST Fallback Ready"}
        </Badge>
        <Badge tone={webSpeechSupported ? "violet" : "amber"}>
          Web Speech STT: {webSpeechSupported ? "Detected" : "Unavailable (Use Text Fallback)"}
        </Badge>
        <Badge tone={session.record_audio_opt_in ? "amber" : "neutral"}>
          Recording: {session.record_audio_opt_in ? "Opt-In Active" : "OFF (Not Saving Audio)"}
        </Badge>
        <Button size="sm" variant="ghost" onClick={onSwitchToTextMode}>
          <Keyboard className="h-3.5 w-3.5" />
          Switch to Silent Text Mode
        </Button>
      </div>

      {errorMsg ? <Alert variant="error" message={errorMsg} /> : null}

      {/* Turn Controls */}
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-zinc-200/80 bg-white/80 p-3 dark:border-white/10 dark:bg-zinc-950/60">
        <div className="flex flex-wrap items-center gap-2">
          <Badge tone="violet">{session.interview_type.replaceAll("_", " ")}</Badge>
          <Badge tone="blue">{session.language.toUpperCase()}</Badge>
          <Badge tone="neutral">Tier {session.current_difficulty_tier}</Badge>
          <span className="text-xs text-zinc-500">
            Completed {completedTurns.length}/{session.question_count} turns
          </span>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <label className="flex items-center gap-1.5 text-xs">
            <input
              type="checkbox"
              checked={autoSpeak}
              onChange={(e) => setAutoSpeak(e.target.checked)}
            />
            Auto-Speak
          </label>
          <select
            aria-label="TTS speed"
            value={speechRate}
            onChange={(e) => setSpeechRate(Number(e.target.value))}
            className="rounded border border-zinc-200 bg-white px-2 py-1 text-xs dark:border-white/10 dark:bg-[#18181f]"
          >
            <option value={0.85}>0.85x</option>
            <option value={1}>1.0x</option>
            <option value={1.15}>1.15x</option>
          </select>
          {session.status === "in_progress" ? (
            <Button
              size="sm"
              variant="outline"
              onClick={() =>
                void interviewsApi.pauseSession(session.id).then(onSessionUpdated)
              }
            >
              <Pause className="h-3.5 w-3.5" />
              Pause
            </Button>
          ) : session.status === "paused" ? (
            <Button
              size="sm"
              variant="primary"
              onClick={() =>
                void interviewsApi.resumeSession(session.id).then(onSessionUpdated)
              }
            >
              <Play className="h-3.5 w-3.5" />
              Resume
            </Button>
          ) : null}
        </div>
      </div>

      {/* Active Voice Prompt Card */}
      {activeTurn && session.status !== "completed" && session.status !== "cancelled" ? (
        <Card className="space-y-4 border-violet-500/30 p-4">
          <div className="flex items-start justify-between gap-2">
            <div>
              <div className="mb-1 flex flex-wrap items-center gap-1.5">
                <Badge tone="violet">Question {activeTurn.turn_index}</Badge>
                <Badge tone="neutral">{activeTurn.question_category}</Badge>
              </div>
              <h3 className="text-base font-semibold">{activeTurn.question_text}</h3>
            </div>
            <div className="flex items-center gap-1">
              <Button
                size="sm"
                variant="outline"
                aria-label="Replay question voice"
                onClick={() => speakText(activeTurn.question_text)}
              >
                <Volume2 className="h-3.5 w-3.5" />
                Speak
              </Button>
              {speaking ? (
                <Button
                  size="sm"
                  variant="outline"
                  aria-label="Stop interviewer voice"
                  onClick={stopSpeaking}
                >
                  <VolumeX className="h-3.5 w-3.5" />
                  Stop AI Voice (Esc)
                </Button>
              ) : null}
              <Button
                size="sm"
                variant="ghost"
                aria-label={`Bookmark turn ${activeTurn.turn_index}`}
                onClick={() =>
                  void interviewsApi
                    .bookmarkTurn(session.id, activeTurn.id, !activeTurn.is_bookmarked)
                    .then(() => interviewsApi.getSession(session.id).then(onSessionUpdated))
                }
              >
                <Bookmark
                  className={`h-4 w-4 ${activeTurn.is_bookmarked ? "fill-amber-400 text-amber-400" : ""}`}
                />
              </Button>
            </div>
          </div>

          {clarification ? <Alert variant="info" message={clarification} /> : null}

          <label className="flex items-center gap-2 text-xs">
            <input
              type="checkbox"
              checked={cloudConsentAck}
              onChange={(e) => setCloudConsentAck(e.target.checked)}
            />
            <span>
              I acknowledge Browser Web Speech uses browser-vendor cloud recognition (or type below
              offline).
            </span>
          </label>

          {/* Mic Controls & Accessible Energy Meter */}
          <div className="flex flex-wrap items-center gap-3 rounded-lg border border-zinc-200/80 p-3 dark:border-white/10">
            {!listening ? (
              <Button
                size="sm"
                variant="primary"
                disabled={busy}
                onClick={() => void startMicrophone()}
              >
                <Mic className="h-4 w-4" />
                Start Speaking
              </Button>
            ) : (
              <Button size="sm" variant="outline" onClick={stopMicrophone}>
                <MicOff className="h-4 w-4 text-rose-400" />
                Stop Listening
              </Button>
            )}
            <div className="flex-1">
              <div className="mb-1 flex justify-between text-[11px] text-zinc-500">
                <span>{listening ? "Listening..." : "Microphone idle"}</span>
                <span>Level: {micLevel}%</span>
              </div>
              <div className="h-2 w-full overflow-hidden rounded-full bg-zinc-200 dark:bg-white/10">
                <div
                  className="h-full bg-gradient-to-r from-violet-500 to-blue-500 motion-reduce:transition-none"
                  style={{ width: `${micLevel}%` }}
                />
              </div>
            </div>
          </div>

          {/* Editable Transcript Review */}
          <div className="space-y-1">
            <label className="text-xs font-medium text-zinc-500 dark:text-zinc-400">
              Editable Live Transcript (Review before submitting)
            </label>
            <Textarea
              rows={4}
              aria-label="Editable voice transcript"
              placeholder="Speak above OR type/correct your transcript here..."
              value={transcript}
              onChange={(e) => {
                setTranscript(e.target.value);
                setEditedTranscript(true);
              }}
            />
          </div>

          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex flex-wrap gap-2">
              <Button
                size="sm"
                variant="outline"
                disabled={busy}
                onClick={() => void dispatchTurn("clarify")}
              >
                Clarify
              </Button>
              <Button
                size="sm"
                variant="outline"
                disabled={busy}
                onClick={() => void dispatchTurn("skip")}
              >
                <SkipForward className="h-3.5 w-3.5" />
                Skip
              </Button>
              <Button
                size="sm"
                variant="outline"
                disabled={busy}
                onClick={() => void dispatchTurn("end_early")}
              >
                <Square className="h-3.5 w-3.5" />
                End Early
              </Button>
            </div>
            <Button
              size="sm"
              variant="primary"
              disabled={busy || !transcript.trim()}
              onClick={() => void dispatchTurn("answer")}
            >
              <Send className="h-3.5 w-3.5" />
              {busy ? "Submitting..." : "Submit Answer"}
            </Button>
          </div>
        </Card>
      ) : (
        <Alert
          variant="success"
          message={`Voice interview completed (${session.status}). Switch to Interview Studio tabs to view detailed scorecards & replay.`}
        />
      )}

      {/* Opt-In Saved Audio Clips List with Delete */}
      {audioClips.length > 0 ? (
        <Card className="space-y-2 p-4">
          <p className="text-xs font-semibold">Saved Opt-In Audio Clips ({audioClips.length})</p>
          <div className="space-y-2">
            {audioClips.map((clip) => (
              <div
                key={clip.id}
                className="flex items-center justify-between rounded-lg border border-zinc-200/80 px-3 py-2 text-xs dark:border-white/10"
              >
                <span>
                  {clip.mime_type} · {Math.round(clip.byte_size / 1024)} KB · Expires{" "}
                  {new Date(clip.retention_expires_at).toLocaleDateString()}
                </span>
                <Button
                  size="sm"
                  variant="ghost"
                  onClick={() =>
                    void interviewsApi
                      .deleteAudioClip(session.id, clip.id)
                      .then(() => setAudioClips((prev) => prev.filter((c) => c.id !== clip.id)))
                  }
                >
                  <Trash2 className="h-3.5 w-3.5 text-rose-400" />
                  Delete
                </Button>
              </div>
            ))}
          </div>
        </Card>
      ) : null}
    </div>
  );
}
