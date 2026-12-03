"use client";

import {
  Bookmark,
  Clock,
  HelpCircle,
  Pause,
  Play,
  Send,
  SkipForward,
  Square,
} from "lucide-react";
import { useState } from "react";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Textarea } from "@/components/ui/input";
import type { InterviewSession, TurnStepResult, TurnSubmitPayload } from "@/lib/api/interviews";

interface TextInterviewRoomProps {
  session: InterviewSession;
  busy?: boolean;
  clarificationText?: string | null;
  onSubmitTurn: (payload: TurnSubmitPayload) => Promise<TurnStepResult | void>;
  onPause: () => Promise<void>;
  onResume: () => Promise<void>;
  onBookmark: (turnId: string, nextState: boolean) => Promise<void>;
}

export function TextInterviewRoom({
  session,
  busy = false,
  clarificationText = null,
  onSubmitTurn,
  onPause,
  onResume,
  onBookmark,
}: TextInterviewRoomProps) {
  const [answerText, setAnswerText] = useState("");
  const [questionShownAt, setQuestionShownAt] = useState<number>(() => Date.now());

  const activeTurn = session.turns.find((t) => !t.answered_at && !t.is_skipped) || null;
  const completedTurns = session.turns.filter((t) => t.answered_at || t.is_skipped);
  const isCompleted = session.status === "completed" || session.status === "cancelled";

  async function dispatchAction(action: TurnSubmitPayload["action"]) {
    if (!activeTurn || busy) return;
    const now = Date.now();
    const latency = Math.max(0, now - questionShownAt);
    await onSubmitTurn({
      answer_text: answerText,
      answer_source: "text",
      action,
      client_turn_id: `${session.id}-${activeTurn.turn_index}-${action}-${now}`,
      response_latency_ms: latency,
      duration_seconds: Math.round((latency / 1000) * 10) / 10,
    });
    if (action !== "clarify") {
      setAnswerText("");
      setQuestionShownAt(Date.now());
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-zinc-200/80 bg-white/80 p-3 dark:border-white/10 dark:bg-zinc-950/60">
        <div className="flex flex-wrap items-center gap-2">
          <Badge tone="violet">{session.interview_type.replaceAll("_", " ")}</Badge>
          <Badge tone="blue">{session.language.toUpperCase()}</Badge>
          <Badge tone="neutral">Tier {session.current_difficulty_tier}</Badge>
          <span className="flex items-center gap-1 text-xs text-zinc-500 dark:text-zinc-400">
            <Clock className="h-3.5 w-3.5" />
            {completedTurns.length}/{session.question_count} turns · {session.elapsed_seconds}s
          </span>
        </div>

        <div className="flex items-center gap-2">
          {session.status === "in_progress" ? (
            <Button size="sm" variant="outline" disabled={busy} onClick={() => void onPause()}>
              <Pause className="h-3.5 w-3.5" />
              Pause
            </Button>
          ) : session.status === "paused" ? (
            <Button size="sm" variant="primary" disabled={busy} onClick={() => void onResume()}>
              <Play className="h-3.5 w-3.5" />
              Resume
            </Button>
          ) : null}
        </div>
      </div>

      {session.session_mode === "assessment" && session.status !== "completed" ? (
        <Alert
          variant="info"
          message="Assessment Mode active: rubric feedback and scoring remain hidden until you finish all prompts or end the session cleanly."
        />
      ) : null}

      {completedTurns.length > 0 ? (
        <div className="space-y-3">
          {completedTurns.map((turn) => (
            <Card key={turn.id} className="space-y-2 p-4">
              <div className="flex items-start justify-between gap-2">
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-1.5">
                    <Badge tone="neutral">Q{turn.turn_index}</Badge>
                    <span className="font-mono text-xs text-zinc-500">{turn.question_category}</span>
                    {turn.is_skipped ? <Badge tone="neutral">Skipped</Badge> : null}
                  </div>
                  <p className="text-sm font-medium">{turn.question_text}</p>
                </div>
                <Button
                  size="sm"
                  variant="ghost"
                  aria-label={`Bookmark turn ${turn.turn_index}`}
                  onClick={() => void onBookmark(turn.id, !turn.is_bookmarked)}
                >
                  <Bookmark
                    className={`h-4 w-4 ${turn.is_bookmarked ? "fill-amber-400 text-amber-400" : ""}`}
                  />
                </Button>
              </div>

              {turn.candidate_answer_text ? (
                <div className="rounded-lg bg-zinc-50 p-2.5 text-xs text-zinc-700 dark:bg-white/5 dark:text-zinc-300">
                  {turn.candidate_answer_text}
                </div>
              ) : null}

              {turn.evaluation ? (
                <div className="space-y-1 rounded-lg border border-violet-500/20 bg-violet-500/5 p-2.5 text-xs">
                  <p className="font-semibold text-violet-300">
                    Estimated Score: {turn.evaluation.overall_score_est}/100 (
                    {turn.evaluation.evaluation_mode})
                  </p>
                  {turn.evaluation.strengths.length > 0 ? (
                    <p className="text-emerald-500 dark:text-emerald-300">
                      Strengths: {turn.evaluation.strengths.join("; ")}
                    </p>
                  ) : null}
                  {turn.evaluation.missing_concepts.length > 0 ? (
                    <p className="text-amber-600 dark:text-amber-300">
                      To revise: {turn.evaluation.missing_concepts.join("; ")}
                    </p>
                  ) : null}
                </div>
              ) : null}
            </Card>
          ))}
        </div>
      ) : null}

      {activeTurn && !isCompleted ? (
        <Card className="space-y-3 border-violet-500/30 p-4">
          <div className="flex items-start justify-between gap-2">
            <div>
              <div className="mb-1 flex flex-wrap items-center gap-1.5">
                <Badge tone="violet">Question {activeTurn.turn_index}</Badge>
                <Badge tone="neutral">{activeTurn.question_category}</Badge>
                <Badge tone="blue">{activeTurn.adaptive_action}</Badge>
              </div>
              <h3 className="text-base font-semibold">{activeTurn.question_text}</h3>
            </div>
            <Button
              size="sm"
              variant="ghost"
              aria-label={`Bookmark turn ${activeTurn.turn_index}`}
              onClick={() => void onBookmark(activeTurn.id, !activeTurn.is_bookmarked)}
            >
              <Bookmark
                className={`h-4 w-4 ${activeTurn.is_bookmarked ? "fill-amber-400 text-amber-400" : ""}`}
              />
            </Button>
          </div>

          {clarificationText ? <Alert variant="info" message={clarificationText} /> : null}

          <Textarea
            rows={5}
            aria-label="Interview text answer"
            placeholder="Type your structured answer cleanly (Ctrl+Enter to submit)..."
            value={answerText}
            onChange={(e) => setAnswerText(e.target.value)}
            onKeyDown={(e) => {
              if ((e.ctrlKey || e.metaKey) && e.key === "Enter" && answerText.trim()) {
                e.preventDefault();
                void dispatchAction("answer");
              }
            }}
          />

          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex flex-wrap items-center gap-2">
              <Button
                size="sm"
                variant="outline"
                disabled={busy}
                onClick={() => void dispatchAction("clarify")}
              >
                <HelpCircle className="h-3.5 w-3.5" />
                Clarify Prompt
              </Button>
              <Button
                size="sm"
                variant="outline"
                disabled={busy}
                onClick={() => void dispatchAction("skip")}
              >
                <SkipForward className="h-3.5 w-3.5" />
                Skip
              </Button>
              <Button
                size="sm"
                variant="outline"
                disabled={busy}
                onClick={() => void dispatchAction("end_early")}
              >
                <Square className="h-3.5 w-3.5" />
                Finish Session
              </Button>
            </div>
            <Button
              size="sm"
              variant="primary"
              disabled={busy || !answerText.trim()}
              onClick={() => void dispatchAction("answer")}
            >
              <Send className="h-3.5 w-3.5" />
              {busy ? "Submitting..." : "Submit Answer"}
            </Button>
          </div>
        </Card>
      ) : (
        <Alert
          variant="success"
          message={`Session finished cleanly (${session.status}). Start another session anytime or inspect your completed turns above.`}
        />
      )}
    </div>
  );
}
