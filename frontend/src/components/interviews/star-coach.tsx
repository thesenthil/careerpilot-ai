"use client";

import { AlertTriangle, CheckCircle2, ClipboardList, Sparkles } from "lucide-react";
import { useState } from "react";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Textarea } from "@/components/ui/input";
import { interviewsApi, type StarCoachResult } from "@/lib/api/interviews";

const STAR_PROMPTS = [
  "Tell me about a time you resolved a hard bug or outage under time pressure.",
  "Describe a technical disagreement with a teammate and how you reached resolution.",
  "Share an example of delivering a high-stakes feature when requirements shifted.",
  "Tell me about a mistake you made and the systemic guardrail you added afterward.",
];

export function StarCoachTab() {
  const [prompt, setPrompt] = useState(STAR_PROMPTS[0]);
  const [situation, setSituation] = useState("");
  const [task, setTask] = useState("");
  const [action, setAction] = useState("");
  const [result, setResult] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<StarCoachResult | null>(null);

  async function handleAnalyze(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const res = await interviewsApi.evaluateStar({
        prompt,
        situation,
        task,
        action,
        result,
      });
      setFeedback(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not analyze STAR story.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-4">
      <Card className="p-4">
        <CardHeader className="p-0 pb-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <CardTitle className="flex items-center gap-2 text-base">
                <ClipboardList className="h-4 w-4 text-violet-400" />
                Behavioral STAR Story Builder &amp; Truth-Guarded Coach
              </CardTitle>
              <CardDescription>
                Structure Situation, Task, personal &ldquo;I&rdquo; Action, and verified Result metrics.
                Never invents unverified numbers — flags missing impact transparently.
              </CardDescription>
            </div>
            <Badge tone="violet">STAR Coach</Badge>
          </div>
        </CardHeader>

        <form onSubmit={handleAnalyze} className="space-y-3">
          <div className="space-y-1">
            <label className="text-xs font-medium text-zinc-500 dark:text-zinc-400">
              Behavioral Prompt
            </label>
            <Input
              aria-label="Behavioral Prompt"
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
            />
            <div className="flex flex-wrap gap-1.5 pt-1">
              {STAR_PROMPTS.map((p, idx) => (
                <button
                  key={p}
                  type="button"
                  onClick={() => setPrompt(p)}
                  className="rounded border border-zinc-200 px-2 py-0.5 text-[11px] hover:border-violet-400 dark:border-white/10"
                >
                  Prompt #{idx + 1}
                </button>
              ))}
            </div>
          </div>

          <div className="grid gap-3 md:grid-cols-2">
            <div className="space-y-1">
              <label className="text-xs font-medium text-zinc-500 dark:text-zinc-400">
                1. Situation (Context &amp; Constraint — keep concise)
              </label>
              <Textarea
                rows={3}
                aria-label="Situation input"
                placeholder="Our FastAPI seed initializer failed intermittently during concurrent traffic spikes..."
                value={situation}
                onChange={(e) => setSituation(e.target.value)}
              />
            </div>

            <div className="space-y-1">
              <label className="text-xs font-medium text-zinc-500 dark:text-zinc-400">
                2. Task (Your Explicit Ownership)
              </label>
              <Textarea
                rows={3}
                aria-label="Task input"
                placeholder="I owned reproducing the race and guaranteeing idempotent startup within 48 hours..."
                value={task}
                onChange={(e) => setTask(e.target.value)}
              />
            </div>

            <div className="space-y-1">
              <label className="text-xs font-medium text-zinc-500 dark:text-zinc-400">
                3. Action (First-Person &ldquo;I&rdquo; Steps — Avoid passive &ldquo;we&rdquo;)
              </label>
              <Textarea
                rows={4}
                aria-label="Action input"
                placeholder="I isolated the race using async load tests, wrapped catalog seeding in asyncio.Lock + savepoints..."
                value={action}
                onChange={(e) => setAction(e.target.value)}
              />
            </div>

            <div className="space-y-1">
              <label className="text-xs font-medium text-zinc-500 dark:text-zinc-400">
                4. Result (Real Observed Outcome &amp; Verified Metric)
              </label>
              <Textarea
                rows={4}
                aria-label="Result input"
                placeholder="Eliminated duplicate-slug startup errors (0 failures across 50 parallel test runs)..."
                value={result}
                onChange={(e) => setResult(e.target.value)}
              />
            </div>
          </div>

          {error ? <Alert variant="error" message={error} /> : null}

          <div className="flex justify-end">
            <Button type="submit" variant="primary" size="sm" disabled={busy}>
              <Sparkles className="h-3.5 w-3.5" />
              {busy ? "Analyzing STAR Structure..." : "Analyze STAR Story"}
            </Button>
          </div>
        </form>
      </Card>

      {feedback ? (
        <Card className="space-y-3 border-violet-500/30 p-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h4 className="text-sm font-semibold">
              STAR Structure Assessment: {feedback.overall_star_score_est}/100 (Practice Estimate)
            </h4>
            <div className="flex flex-wrap gap-1.5">
              {Object.entries(feedback.component_scores).map(([key, score]) => (
                <Badge key={key} tone={score >= 80 ? "emerald" : score >= 50 ? "amber" : "rose"}>
                  {key.toUpperCase()}: {score}%
                </Badge>
              ))}
            </div>
          </div>

          {feedback.requires_metric_confirmation ? (
            <Alert
              variant="info"
              title="Metric Confirmation Required (Truth Guard)"
              message="No verified outcome number detected. Confirm actual measured impact rather than estimating or inventing metrics."
            />
          ) : null}

          {feedback.warnings.length > 0 ? (
            <div className="space-y-1 text-xs text-amber-600 dark:text-amber-300">
              {feedback.warnings.map((w, i) => (
                <p key={i} className="flex items-center gap-1.5">
                  <AlertTriangle className="h-3.5 w-3.5 shrink-0" />
                  {w}
                </p>
              ))}
            </div>
          ) : null}

          {feedback.strengths.length > 0 ? (
            <div className="space-y-1 text-xs text-emerald-600 dark:text-emerald-300">
              {feedback.strengths.map((s, i) => (
                <p key={i} className="flex items-center gap-1.5">
                  <CheckCircle2 className="h-3.5 w-3.5 shrink-0" />
                  {s}
                </p>
              ))}
            </div>
          ) : null}

          {feedback.suggestions.length > 0 ? (
            <div className="rounded-lg bg-zinc-50 p-3 text-xs dark:bg-white/5">
              <p className="mb-1 font-semibold">Targeted Refinements</p>
              <ul className="list-disc space-y-1 pl-4">
                {feedback.suggestions.map((sug, i) => (
                  <li key={i}>{sug}</li>
                ))}
              </ul>
            </div>
          ) : null}
        </Card>
      ) : null}
    </div>
  );
}
