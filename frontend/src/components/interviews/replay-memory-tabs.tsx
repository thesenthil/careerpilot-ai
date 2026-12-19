"use client";

import {
  Brain,
  CheckCircle2,
  Download,
  Edit3,
  History,
  Search,
  Sparkles,
  Trash2,
} from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardDescription, CardTitle } from "@/components/ui/card";
import { Input, Textarea } from "@/components/ui/input";
import { ApiError } from "@/lib/api/client";
import {
  interviewsApi,
  type InterviewMemory,
  type InterviewReplay,
  type InterviewSessionSummary,
  type VoiceCapabilityStatus,
} from "@/lib/api/interviews";

interface ReplayTabProps {
  initialSessionId?: string | null;
  voiceStatus: VoiceCapabilityStatus | null;
}

export function InterviewReplayTab({ initialSessionId = null, voiceStatus }: ReplayTabProps) {
  const [sessions, setSessions] = useState<InterviewSessionSummary[]>([]);
  const [selectedId, setSelectedId] = useState<string>(initialSessionId || "");
  const [replay, setReplay] = useState<InterviewReplay | null>(null);
  const [editingTurnId, setEditingTurnId] = useState<string | null>(null);
  const [editDraft, setEditDraft] = useState("");
  const [notice, setNotice] = useState<{ variant: "success" | "error" | "info"; text: string } | null>(
    null
  );
  const [busy, setBusy] = useState(false);

  const loadSessions = useCallback(async () => {
    const rows = await interviewsApi.listSessions(25);
    setSessions(rows);
    if (!selectedId && rows.length > 0) {
      setSelectedId(rows[0].id);
    }
  }, [selectedId]);

  const loadReplay = useCallback(async (sid: string) => {
    if (!sid) {
      setReplay(null);
      return;
    }
    try {
      const data = await interviewsApi.getReplay(sid);
      setReplay(data);
    } catch (err) {
      setNotice({
        variant: "error",
        text: err instanceof ApiError ? err.message : "Could not load session replay.",
      });
    }
  }, []);

  useEffect(() => {
    void loadSessions().catch(() => undefined);
  }, [loadSessions]);

  useEffect(() => {
    if (selectedId) {
      void loadReplay(selectedId);
    }
  }, [loadReplay, selectedId]);

  async function handleSaveCorrection(turnId: string) {
    if (!replay || !editDraft.trim()) return;
    setBusy(true);
    setNotice(null);
    try {
      await interviewsApi.correctTranscript(replay.session.id, turnId, editDraft);
      setEditingTurnId(null);
      await loadReplay(replay.session.id);
      setNotice({
        variant: "success",
        text: "Transcript updated cleanly & objective pacing/scores recalculated.",
      });
    } catch (err) {
      setNotice({
        variant: "error",
        text: err instanceof ApiError ? err.message : "Failed to save transcript edit.",
      });
    } finally {
      setBusy(false);
    }
  }

  async function handleExportMarkdown() {
    if (!replay) return;
    try {
      const res = await interviewsApi.exportReplayMarkdown(replay.session.id);
      const url = URL.createObjectURL(res.blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = res.filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      setNotice({
        variant: "error",
        text: err instanceof ApiError ? err.message : "Export failed.",
      });
    }
  }

  async function handleCaptureMemories() {
    if (!replay) return;
    setBusy(true);
    setNotice(null);
    try {
      const added = await interviewsApi.captureMemories(replay.session.id);
      setNotice({
        variant: "success",
        text: `Captured ${added.length} verified memory insight(s). Review or edit them inside Interview Memory.`,
      });
    } catch (err) {
      setNotice({
        variant: "error",
        text: err instanceof ApiError ? err.message : "Memory capture blocked.",
      });
    } finally {
      setBusy(false);
    }
  }

  const memoryConsentOn = Boolean(voiceStatus?.user_consents?.interview_memory);

  return (
    <div className="space-y-4">
      <Card className="space-y-3 p-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <CardTitle className="flex items-center gap-2 text-base">
              <History className="h-4 w-4 text-violet-400" />
              Interview Replay, Speech Pacing &amp; Scorecards
            </CardTitle>
            <CardDescription>
              Inspect turn-by-turn transcripts, objective transcript-derived WPM/fillers (never
              personality/emotion inference), and export clean Markdown reports.
            </CardDescription>
          </div>
          <div className="flex flex-wrap gap-2">
            {replay ? (
              <>
                <Button size="sm" variant="outline" onClick={() => void handleExportMarkdown()}>
                  <Download className="h-3.5 w-3.5" />
                  Export .md
                </Button>
                <Button
                  size="sm"
                  variant="primary"
                  disabled={busy || !memoryConsentOn}
                  onClick={() => void handleCaptureMemories()}
                >
                  <Brain className="h-3.5 w-3.5" />
                  {memoryConsentOn ? "Capture Learnings to Memory" : "Memory Consent OFF"}
                </Button>
              </>
            ) : null}
          </div>
        </div>

        <select
          aria-label="Select session to replay"
          value={selectedId}
          onChange={(e) => setSelectedId(e.target.value)}
          className="w-full rounded-lg border border-zinc-200 bg-white px-3 py-2 text-sm dark:border-white/10 dark:bg-[#18181f]"
        >
          {sessions.length === 0 ? <option value="">No interview sessions recorded yet</option> : null}
          {sessions.map((s) => (
            <option key={s.id} value={s.id}>
              {s.target_role} · {s.interview_type} ({s.language.toUpperCase()}) · {s.status} ·{" "}
              {new Date(s.created_at).toLocaleDateString()}
            </option>
          ))}
        </select>

        {notice ? <Alert variant={notice.variant} message={notice.text} /> : null}
      </Card>

      {replay ? (
        <div className="space-y-4">
          <Alert variant="info" title="Practice Evaluation Notice" message={replay.disclaimer} />

          {replay.report_summary_md ? (
            <Card className="grid gap-3 p-4 md:grid-cols-4">
              <div>
                <p className="text-xs text-zinc-500">Technical Est.</p>
                <p className="text-xl font-semibold text-violet-400">
                  {replay.technical_score_est ?? 0}/100
                </p>
              </div>
              <div>
                <p className="text-xs text-zinc-500">Communication Est.</p>
                <p className="text-xl font-semibold text-blue-400">
                  {replay.communication_score_est ?? 0}/100
                </p>
              </div>
              <div>
                <p className="text-xs text-zinc-500">Audio Clips Stored</p>
                <p className="text-xl font-semibold">{replay.audio_artifact_count}</p>
              </div>
              <div>
                <p className="text-xs text-zinc-500">Status &amp; Bookmarks</p>
                <p className="text-sm font-medium">
                  {replay.session.status} · {replay.session.bookmark_count} bookmarked
                </p>
              </div>
            </Card>
          ) : null}

          {replay.session.turns.map((turn) => {
            const metric = replay.speech_metrics.find((m) => m.turn_id === turn.id);
            const isEditing = editingTurnId === turn.id;
            return (
              <Card key={turn.id} className="space-y-2.5 p-4">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div>
                    <div className="mb-1 flex flex-wrap gap-1.5">
                      <Badge tone="violet">Q{turn.turn_index}</Badge>
                      <Badge tone="neutral">{turn.question_category}</Badge>
                      {turn.is_bookmarked ? <Badge tone="amber">Bookmarked</Badge> : null}
                      {metric?.transcript_edited ? <Badge tone="blue">Transcript Edited</Badge> : null}
                    </div>
                    <p className="text-sm font-medium">{turn.question_text}</p>
                  </div>
                  {!isEditing ? (
                    <Button
                      size="sm"
                      variant="ghost"
                      onClick={() => {
                        setEditingTurnId(turn.id);
                        setEditDraft(turn.candidate_answer_text);
                      }}
                    >
                      <Edit3 className="h-3.5 w-3.5" />
                      Fix Transcript
                    </Button>
                  ) : null}
                </div>

                {isEditing ? (
                  <div className="space-y-2">
                    <Textarea
                      rows={3}
                      aria-label={`Edit transcript turn ${turn.turn_index}`}
                      value={editDraft}
                      onChange={(e) => setEditDraft(e.target.value)}
                    />
                    <div className="flex justify-end gap-2">
                      <Button size="sm" variant="outline" onClick={() => setEditingTurnId(null)}>
                        Cancel
                      </Button>
                      <Button
                        size="sm"
                        variant="primary"
                        disabled={busy}
                        onClick={() => void handleSaveCorrection(turn.id)}
                      >
                        Save &amp; Recalculate
                      </Button>
                    </div>
                  </div>
                ) : (
                  <p className="rounded-lg bg-zinc-50 p-2.5 text-xs dark:bg-white/5">
                    {turn.candidate_answer_text || "Skipped / no transcript recorded."}
                  </p>
                )}

                {metric ? (
                  <div className="rounded-lg border border-zinc-200/80 p-2.5 text-[11px] text-zinc-600 dark:border-white/10 dark:text-zinc-300">
                    <p className="font-medium">
                      Words: {metric.word_count} · Speed:{" "}
                      {metric.estimated_wpm !== null ? `${metric.estimated_wpm} WPM` : "Unavailable"} ·
                      Fillers: {metric.filler_word_count}
                    </p>
                    <p className="mt-0.5 text-zinc-500 dark:text-zinc-400">
                      {metric.methodology_note}
                    </p>
                  </div>
                ) : null}

                {turn.evaluation ? (
                  <div className="rounded-lg border border-violet-500/20 bg-violet-500/5 p-2.5 text-xs">
                    <p className="font-semibold text-violet-300">
                      Estimated Score: {turn.evaluation.overall_score_est}/100 (
                      {turn.evaluation.evaluation_mode})
                    </p>
                    {turn.evaluation.missing_concepts.length > 0 ? (
                      <p className="mt-0.5 text-amber-500 dark:text-amber-300">
                        Missing points: {turn.evaluation.missing_concepts.join("; ")}
                      </p>
                    ) : null}
                  </div>
                ) : null}
              </Card>
            );
          })}
        </div>
      ) : null}
    </div>
  );
}

export function InterviewMemoryTab({ voiceStatus }: { voiceStatus: VoiceCapabilityStatus | null }) {
  const [memories, setMemories] = useState<InterviewMemory[]>([]);
  const [searchQ, setSearchQ] = useState("");
  const [notice, setNotice] = useState<{ variant: "success" | "error" | "info"; text: string } | null>(
    null
  );

  const memoryConsent = Boolean(voiceStatus?.user_consents?.interview_memory);

  const loadMemories = useCallback(async (query?: string) => {
    const rows = await interviewsApi.listMemories(query, 25);
    setMemories(rows);
  }, []);

  useEffect(() => {
    void loadMemories().catch(() => undefined);
  }, [loadMemories]);

  return (
    <div className="space-y-4">
      <Alert
        variant="info"
        title="Consent-Gated Interview Memory (pgvector Semantic Recall)"
        message={
          memoryConsent
            ? "Interview Memory consent is ON. Only curated/verified insights stored here are recalled; you can verify, deactivate, edit, or delete all entries at any time."
            : "Interview Memory is OFF by default. Enable 'interview_memory' in Settings to allow capturing longitudinal topic notes across practice rounds."
        }
      />

      <Card className="space-y-3 p-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="relative flex-1 min-w-[220px]">
            <Search className="pointer-events-none absolute left-2.5 top-2.5 h-4 w-4 text-zinc-400" />
            <Input
              className="pl-8"
              aria-label="Search interview memory"
              placeholder="Semantic search topics (e.g., python GIL, SQL joins)..."
              value={searchQ}
              onChange={(e) => setSearchQ(e.target.value)}
            />
          </div>
          <div className="flex gap-2">
            <Button size="sm" variant="outline" onClick={() => void loadMemories(searchQ)}>
              <Sparkles className="h-3.5 w-3.5" />
              Search Recall
            </Button>
            {memories.length > 0 ? (
              <Button
                size="sm"
                variant="outline"
                onClick={() =>
                  void interviewsApi.purgeAllMemories().then((res) => {
                    setMemories([]);
                    setNotice({
                      variant: "success",
                      text: `Purged ${res.deleted_count} interview memory entries permanently.`,
                    });
                  })
                }
              >
                <Trash2 className="h-3.5 w-3.5 text-rose-400" />
                Purge All Memory
              </Button>
            ) : null}
          </div>
        </div>

        {notice ? <Alert variant={notice.variant} message={notice.text} /> : null}

        {memories.length === 0 ? (
          <p className="py-6 text-center text-xs text-zinc-500">
            No interview memory entries saved. Memories never capture automatically without opt-in
            consent.
          </p>
        ) : (
          <div className="space-y-2">
            {memories.map((mem) => (
              <div
                key={mem.id}
                className="flex flex-wrap items-start justify-between gap-2 rounded-lg border border-zinc-200/80 p-3 text-xs dark:border-white/10"
              >
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-1.5">
                    <Badge tone={mem.memory_type === "weak_topic" ? "amber" : "emerald"}>
                      {mem.memory_type}
                    </Badge>
                    <span className="font-semibold">{mem.topic}</span>
                    {mem.user_verified ? (
                      <Badge tone="blue">
                        <CheckCircle2 className="h-3 w-3" />
                        Verified by You
                      </Badge>
                    ) : null}
                    {!mem.is_active ? <Badge tone="neutral">Paused</Badge> : null}
                  </div>
                  <p>{mem.insight_text}</p>
                </div>
                <div className="flex gap-1.5">
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() =>
                      void interviewsApi
                        .updateMemory(mem.id, { user_verified: !mem.user_verified })
                        .then((upd) =>
                          setMemories((prev) => prev.map((x) => (x.id === upd.id ? upd : x)))
                        )
                    }
                  >
                    {mem.user_verified ? "Unverify" : "Verify"}
                  </Button>
                  <Button
                    size="sm"
                    variant="ghost"
                    onClick={() =>
                      void interviewsApi
                        .deleteMemory(mem.id)
                        .then(() =>
                          setMemories((prev) => prev.filter((x) => x.id !== mem.id))
                        )
                    }
                  >
                    <Trash2 className="h-3.5 w-3.5 text-rose-400" />
                  </Button>
                </div>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
}
