"use client";

import { History, Keyboard, Mic, Play, Volume2 } from "lucide-react";
import { useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useState } from "react";
import { InterviewSetupWizard } from "@/components/interviews/setup-wizard";
import { TextInterviewRoom } from "@/components/interviews/text-interview-room";
import { VoiceInterviewRoom } from "@/components/interviews/voice-room";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { ApiError } from "@/lib/api/client";
import {
  interviewsApi,
  type InterviewCategory,
  type InterviewerPersona,
  type InterviewSession,
  type InterviewSessionSummary,
  type SessionCreatePayload,
  type VoiceCapabilityStatus,
} from "@/lib/api/interviews";

function VoiceInterviewContent() {
  const searchParams = useSearchParams();
  const appId = searchParams.get("applicationId");
  const jobId = searchParams.get("jobId");
  const packSlug = searchParams.get("pack") || "";
  const initialRole = searchParams.get("role") || "Software Engineer";
  const requestedSessionId = searchParams.get("sessionId");

  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [categories, setCategories] = useState<InterviewCategory[]>([]);
  const [personas, setPersonas] = useState<InterviewerPersona[]>([]);
  const [voiceStatus, setVoiceStatus] = useState<VoiceCapabilityStatus | null>(null);
  const [sessions, setSessions] = useState<InterviewSessionSummary[]>([]);
  const [activeSession, setActiveSession] = useState<InterviewSession | null>(null);
  const [fallbackTextRoom, setFallbackTextRoom] = useState(false);
  const [clarifyNote, setClarifyNote] = useState<string | null>(null);

  const loadWorkspace = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [cats, pers, vs, sessList] = await Promise.all([
        interviewsApi.listCategories(),
        interviewsApi.listPersonas(),
        interviewsApi.getVoiceStatus(),
        interviewsApi.listSessions(15),
      ]);
      setCategories(cats);
      setPersonas(pers);
      setVoiceStatus(vs);
      setSessions(sessList);
      if (requestedSessionId) {
        const loaded = await interviewsApi.getSession(requestedSessionId);
        setActiveSession(loaded);
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load Voice Interviewer.");
    } finally {
      setLoading(false);
    }
  }, [requestedSessionId]);

  useEffect(() => {
    void loadWorkspace();
  }, [loadWorkspace]);

  async function handleStartSession(payload: SessionCreatePayload) {
    setBusy(true);
    setError(null);
    setClarifyNote(null);
    try {
      const created = await interviewsApi.createSession(payload);
      setActiveSession(created);
      setFallbackTextRoom(created.mode === "text");
      const sessList = await interviewsApi.listSessions(15);
      setSessions(sessList);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not launch interview session.");
    } finally {
      setBusy(false);
    }
  }

  async function handleResumeExisting(sessionId: string) {
    setBusy(true);
    setError(null);
    try {
      const resumed = await interviewsApi.resumeSession(sessionId);
      setActiveSession(resumed);
      setFallbackTextRoom(resumed.mode === "text");
    } catch {
      try {
        const fetched = await interviewsApi.getSession(sessionId);
        setActiveSession(fetched);
      } catch (err) {
        setError(err instanceof ApiError ? err.message : "Failed to load session.");
      }
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="mb-1 flex items-center gap-2">
            <Badge tone="violet">Module 5 · Modular Voice &amp; Adaptive Prep</Badge>
            <Badge tone="blue">Web Speech + Text Fallback</Badge>
          </div>
          <h1 className="text-2xl font-semibold tracking-tight">AI Voice Interviewer</h1>
          <p className="mt-1 text-sm text-zinc-500 dark:text-zinc-400">
            Turn-based browser voice interviews with editable live transcript, TTS barge-in stop,
            opt-in recording controls, WebSocket sync, and seamless Text Fallback.
          </p>
        </div>

        {activeSession ? (
          <div className="flex flex-wrap items-center gap-2">
            <Button
              size="sm"
              variant="outline"
              onClick={() => setFallbackTextRoom((prev) => !prev)}
            >
              {fallbackTextRoom ? (
                <>
                  <Mic className="h-3.5 w-3.5" />
                  Use Voice Room
                </>
              ) : (
                <>
                  <Keyboard className="h-3.5 w-3.5" />
                  Switch to Text Mode
                </>
              )}
            </Button>
            <Button size="sm" variant="outline" onClick={() => setActiveSession(null)}>
              New Session Setup
            </Button>
          </div>
        ) : null}
      </div>

      {error ? <Alert variant="error" message={error} /> : null}

      {/* Speech capability transparency card */}
      {voiceStatus ? (
        <Card className="grid gap-3 p-4 text-xs md:grid-cols-3">
          <div>
            <p className="flex items-center gap-1.5 font-semibold">
              <Volume2 className="h-3.5 w-3.5 text-violet-400" />
              Active Speech Stack
            </p>
            <p className="mt-1 text-zinc-500 dark:text-zinc-400">
              STT: <code>{voiceStatus.stt_provider}</code> · TTS:{" "}
              <code>{voiceStatus.tts_provider}</code>
            </p>
          </div>
          <div>
            <p className="font-semibold">Deferred Heavy / Live Paths (Honest Status)</p>
            <p className="mt-1 text-zinc-500 dark:text-zinc-400">
              Gemini Live: {voiceStatus.gemini_live_enabled ? "Enabled" : "Deferred"} · Local
              Whisper: {voiceStatus.local_stt_installed ? "Installed" : "Deferred (RAM safety)"}
            </p>
          </div>
          <div>
            <p className="font-semibold">Privacy Defaults</p>
            <p className="mt-1 text-zinc-500 dark:text-zinc-400">
              Audio Recording:{" "}
              {voiceStatus.user_consents.voice_audio_recording ? "Opted In" : "OFF (Default)"} ·
              Memory: {voiceStatus.user_consents.interview_memory ? "Opted In" : "OFF (Default)"}
            </p>
          </div>
        </Card>
      ) : null}

      {loading ? (
        <Skeleton className="h-64 w-full" />
      ) : activeSession ? (
        fallbackTextRoom ? (
          <TextInterviewRoom
            session={activeSession}
            busy={busy}
            clarificationText={clarifyNote}
            onSubmitTurn={async (payload) => {
              setBusy(true);
              try {
                const res = await interviewsApi.submitTurn(activeSession.id, payload);
                setActiveSession(res.session);
                setClarifyNote(res.clarification_text);
                return res;
              } finally {
                setBusy(false);
              }
            }}
            onPause={async () => {
              const s = await interviewsApi.pauseSession(activeSession.id);
              setActiveSession(s);
            }}
            onResume={async () => {
              const s = await interviewsApi.resumeSession(activeSession.id);
              setActiveSession(s);
            }}
            onBookmark={async (turnId, nextState) => {
              await interviewsApi.bookmarkTurn(activeSession.id, turnId, nextState);
              setActiveSession(await interviewsApi.getSession(activeSession.id));
            }}
          />
        ) : (
          <VoiceInterviewRoom
            session={activeSession}
            voiceStatus={voiceStatus}
            onSessionUpdated={setActiveSession}
            onSwitchToTextMode={() => setFallbackTextRoom(true)}
          />
        )
      ) : (
        <div className="space-y-6">
          <InterviewSetupWizard
            defaultMode="voice"
            categories={categories}
            personas={personas}
            voiceStatus={voiceStatus}
            initialApplicationId={appId}
            initialJobId={jobId}
            initialCompanyPack={packSlug}
            initialRole={initialRole}
            busy={busy}
            onStart={handleStartSession}
          />

          {sessions.length > 0 ? (
            <Card className="space-y-3 p-4">
              <CardHeader className="p-0">
                <CardTitle className="flex items-center gap-2 text-base">
                  <History className="h-4 w-4 text-blue-400" />
                  Recent &amp; Resumable Sessions ({sessions.length})
                </CardTitle>
                <CardDescription>
                  Resume paused interviews cleanly right where you left off or inspect finished turns.
                </CardDescription>
              </CardHeader>
              <div className="space-y-2">
                {sessions.slice(0, 6).map((s) => (
                  <div
                    key={s.id}
                    className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-zinc-200/80 px-3 py-2 text-xs dark:border-white/10"
                  >
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge tone="violet">{s.interview_type.replaceAll("_", " ")}</Badge>
                      <span className="font-medium">{s.target_role}</span>
                      <Badge tone="neutral">{s.status}</Badge>
                      <span className="text-zinc-500">
                        {s.language.toUpperCase()} · {s.turns_count}/{s.question_count} turns
                      </span>
                    </div>
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={() => void handleResumeExisting(s.id)}
                    >
                      <Play className="h-3 w-3" />
                      {s.status === "paused" || s.status === "in_progress" ? "Resume" : "Open"}
                    </Button>
                  </div>
                ))}
              </div>
            </Card>
          ) : null}
        </div>
      )}
    </div>
  );
}

export default function VoiceInterviewPage() {
  return (
    <Suspense fallback={<Skeleton className="h-64 w-full" />}>
      <VoiceInterviewContent />
    </Suspense>
  );
}
