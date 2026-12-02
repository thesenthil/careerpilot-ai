"use client";

import { CheckCircle2, Database, Eye, Play, ShieldCheck, Trophy } from "lucide-react";
import { useEffect, useState } from "react";
import { MonacoIDE } from "@/components/coding/monaco-ide";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { ApiError } from "@/lib/api/client";
import {
  codingApi,
  type PlacementEvaluateResult,
  type PlacementTrackDetail,
  type PlacementTrackSummary,
  type SQLChallengeDetail,
  type SQLChallengeSummary,
  type SQLExecuteResult,
  type SQLRevealResult,
} from "@/lib/api/coding";

export function SqlPracticeTab() {
  const [challenges, setChallenges] = useState<SQLChallengeSummary[]>([]);
  const [active, setActive] = useState<SQLChallengeDetail | null>(null);
  const [querySql, setQuerySql] = useState("SELECT * FROM employees LIMIT 5;");
  const [result, setResult] = useState<SQLExecuteResult | null>(null);
  const [reveal, setReveal] = useState<SQLRevealResult | null>(null);
  const [showHint, setShowHint] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    void (async () => {
      try {
        const list = await codingApi.listSqlChallenges();
        setChallenges(list);
        if (list[0]) {
          const det = await codingApi.getSqlChallenge(list[0].id);
          setActive(det);
          setQuerySql(`SELECT ${det.expected_columns.join(", ")}\nFROM employees\nLIMIT 5;`);
        }
      } catch (err) {
        setError(err instanceof ApiError ? err.message : "Could not load SQL challenges.");
      }
    })();
  }, []);

  async function selectChallenge(id: string) {
    setBusy(true);
    setError(null);
    setResult(null);
    setReveal(null);
    setShowHint(false);
    try {
      const det = await codingApi.getSqlChallenge(id);
      setActive(det);
      setQuerySql(`-- ${det.title}\nSELECT * FROM ${det.dataset_key === "hr_corp" ? "employees" : det.dataset_key === "campus_acad" ? "students" : "orders"} LIMIT 10;`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load challenge.");
    } finally {
      setBusy(false);
    }
  }

  async function handleExecute() {
    if (!active) return;
    setBusy(true);
    setError(null);
    try {
      const res = await codingApi.executeSql(active.id, querySql);
      setResult(res);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "SQL execution error.");
    } finally {
      setBusy(false);
    }
  }

  async function handleReveal() {
    if (!active) return;
    setBusy(true);
    try {
      setReveal(await codingApi.revealSqlSolution(active.id));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to reveal SQL.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-4 text-xs">
      <Alert
        variant="success"
        title="Isolated Read-Only SQLite Practice Sandbox"
        message="Queries run in a fresh per-request :memory: SQLite sandbox containing synthetic datasets only, protected by a strict SELECT/WITH authorizer and 1000ms query timeout. Never connected to CareerPilot PostgreSQL."
      />
      {error && <Alert variant="error" title="SQL Sandbox Error" message={error} />}

      <div className="grid gap-4 lg:grid-cols-12">
        <Card className="space-y-2 lg:col-span-4">
          <p className="font-semibold">12 Synthetic SQL Challenges</p>
          <div className="max-h-[540px] space-y-1.5 overflow-y-auto pr-1">
            {challenges.map((c) => (
              <button
                key={c.id}
                type="button"
                onClick={() => void selectChallenge(c.id)}
                className={`flex w-full items-center justify-between rounded-lg border px-2.5 py-2 text-left transition ${
                  active?.id === c.id
                    ? "border-violet-500 bg-violet-600/10"
                    : "border-zinc-200 hover:border-violet-400 dark:border-[#2A2A35]"
                }`}
              >
                <div>
                  <p className="font-medium">{c.title}</p>
                  <p className="text-[10px] text-zinc-500">
                    {c.category.replaceAll("_", " ")} · {c.dataset_key}
                  </p>
                </div>
                <Badge tone={c.difficulty === "easy" ? "emerald" : c.difficulty === "medium" ? "amber" : "rose"}>
                  {c.difficulty}
                </Badge>
              </button>
            ))}
          </div>
        </Card>

        <div className="space-y-3 lg:col-span-8">
          {active && (
            <Card className="space-y-3">
              <CardHeader className="p-0">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <CardTitle className="flex items-center gap-2 text-base">
                    <Database className="h-4 w-4 text-violet-500" /> {active.title}
                  </CardTitle>
                  <Badge tone="blue">Expected cols: {active.expected_columns.join(", ")}</Badge>
                </div>
                <CardDescription className="text-xs">{active.prompt_md}</CardDescription>
              </CardHeader>

              <details className="rounded-lg border border-zinc-200 p-2 dark:border-[#2A2A35]">
                <summary className="cursor-pointer font-semibold">View Synthetic Schema &amp; Sample Seed</summary>
                <pre className="mt-2 max-h-48 overflow-auto rounded bg-zinc-900 p-2 text-[11px] text-zinc-100">
                  {active.schema_sql}
                  {"\n\n"}
                  {active.seed_preview_sql}
                </pre>
              </details>

              <MonacoIDE
                language="sql"
                value={querySql}
                onChange={setQuerySql}
                heightClass="h-[220px]"
                onRunShortcut={() => void handleExecute()}
              />

              <div className="flex flex-wrap gap-2">
                <Button size="sm" onClick={() => void handleExecute()} disabled={busy}>
                  <Play className="h-3.5 w-3.5" /> Execute Read-Only Query
                </Button>
                <Button size="sm" variant="outline" onClick={() => setShowHint((v) => !v)}>
                  {showHint ? "Hide Hint" : "Show Hint"}
                </Button>
                <Button size="sm" variant="ghost" onClick={() => void handleReveal()} disabled={busy}>
                  <Eye className="h-3.5 w-3.5" /> Reveal Reference SQL
                </Button>
              </div>

              {showHint && (
                <div className="rounded-lg border border-violet-500/30 bg-violet-500/5 p-2">
                  <strong>Hint:</strong> {active.hint_text}
                </div>
              )}
              {reveal && (
                <div className="space-y-1 rounded-lg border border-amber-500/30 bg-amber-500/5 p-2">
                  <p className="font-semibold">Reference Query (Learning Reveal)</p>
                  <pre className="overflow-x-auto rounded bg-zinc-900 p-2 text-zinc-100">
                    {reveal.expected_query_sql}
                  </pre>
                  <p className="text-[11px] text-zinc-500">{reveal.explanation_md}</p>
                </div>
              )}

              {result && (
                <div className="space-y-2 border-t border-zinc-200 pt-2 dark:border-[#2A2A35]">
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge tone={result.passed ? "emerald" : result.status === "security_blocked" ? "amber" : "rose"}>
                      {result.status}
                    </Badge>
                    <span className="font-medium">{result.feedback}</span>
                    <span className="ml-auto text-[11px] text-zinc-500">
                      {result.row_count} rows · {result.runtime_ms}ms
                    </span>
                  </div>
                  {result.columns.length > 0 && (
                    <div className="max-h-60 overflow-auto rounded-lg border border-zinc-200 dark:border-[#2A2A35]">
                      <table className="w-full text-left font-mono text-[11px]">
                        <thead className="bg-zinc-100 dark:bg-white/5">
                          <tr>
                            {result.columns.map((col, idx) => (
                              <th key={idx} className="px-2.5 py-1.5 font-semibold">
                                {col}
                              </th>
                            ))}
                          </tr>
                        </thead>
                        <tbody>
                          {result.rows.map((row, rIdx) => (
                            <tr key={rIdx} className="border-t border-zinc-200 dark:border-[#2A2A35]">
                              {row.map((cell, cIdx) => (
                                <td key={cIdx} className="px-2.5 py-1">
                                  {cell === null ? <span className="text-zinc-400">NULL</span> : String(cell)}
                                </td>
                              ))}
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                </div>
              )}
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}

export function PlacementTracksTab() {
  const [tracks, setTracks] = useState<PlacementTrackSummary[]>([]);
  const [selectedSlug, setSelectedSlug] = useState<string>("");
  const [detail, setDetail] = useState<PlacementTrackDetail | null>(null);
  const [answers, setAnswers] = useState<Record<string, number>>({});
  const [evaluation, setEvaluation] = useState<PlacementEvaluateResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    void (async () => {
      try {
        const list = await codingApi.listPlacementTracks();
        setTracks(list);
        if (list[0]) {
          setSelectedSlug(list[0].slug);
          setDetail(await codingApi.getPlacementTrack(list[0].slug));
        }
      } catch (err) {
        setError(err instanceof ApiError ? err.message : "Could not load placement tracks.");
      }
    })();
  }, []);

  async function selectTrack(slug: string) {
    setBusy(true);
    setSelectedSlug(slug);
    setEvaluation(null);
    setAnswers({});
    setError(null);
    try {
      setDetail(await codingApi.getPlacementTrack(slug));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load track.");
    } finally {
      setBusy(false);
    }
  }

  async function handleSubmitQuiz() {
    if (!detail) return;
    const payload = Object.entries(answers).map(([question_id, selected_index]) => ({
      question_id,
      selected_index,
    }));
    if (payload.length === 0) {
      setError("Select at least one answer before checking results.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      setEvaluation(await codingApi.evaluatePlacementTrack(detail.slug, payload));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Evaluation failed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-4 text-xs">
      <Alert
        variant="info"
        title="Original Educational Placement & Role Prep Tracks"
        message={
          detail?.disclaimer ??
          "Original educational practice content inspired by general engineering hiring themes. No affiliation with any employer is claimed."
        }
      />
      {error && <Alert variant="error" title="Placement Practice" message={error} />}

      <div className="grid gap-4 lg:grid-cols-12">
        <Card className="space-y-2 lg:col-span-4">
          <p className="font-semibold">13 Campus &amp; Role Preparation Tracks</p>
          <div className="max-h-[540px] space-y-1.5 overflow-y-auto pr-1">
            {tracks.map((t) => (
              <button
                key={t.id}
                type="button"
                onClick={() => void selectTrack(t.slug)}
                className={`flex w-full items-center justify-between rounded-lg border px-2.5 py-2 text-left transition ${
                  selectedSlug === t.slug
                    ? "border-violet-500 bg-violet-600/10"
                    : "border-zinc-200 hover:border-violet-400 dark:border-[#2A2A35]"
                }`}
              >
                <div>
                  <p className="font-medium">{t.title}</p>
                  <p className="text-[10px] text-zinc-500">
                    {t.track_type.replaceAll("_", " ")} · {t.question_count} questions
                  </p>
                </div>
                <Badge tone="neutral">{t.question_count}</Badge>
              </button>
            ))}
          </div>
        </Card>

        <div className="space-y-3 lg:col-span-8">
          {detail && (
            <Card className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h3 className="text-base font-semibold">{detail.title}</h3>
                  <p className="text-[11px] text-zinc-500">{detail.description}</p>
                </div>
                {evaluation && (
                  <Badge tone="emerald">
                    <Trophy className="h-3 w-3" /> Score: {evaluation.correct_count}/{evaluation.total_answered} ({evaluation.score_pct}%)
                  </Badge>
                )}
              </div>

              {detail.questions.map((q, qIdx) => {
                const res = evaluation?.results.find((r) => r.question_id === q.id);
                return (
                  <div
                    key={q.id}
                    className="space-y-2 rounded-xl border border-zinc-200 p-3 dark:border-[#2A2A35]"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-semibold">
                        Q{qIdx + 1}. {q.prompt_md}
                      </span>
                      <Badge tone="violet">{q.question_type.replaceAll("_", " ")}</Badge>
                    </div>
                    {q.code_snippet && (
                      <pre className="overflow-x-auto rounded bg-zinc-900 p-2 font-mono text-[11px] text-zinc-100">
                        {q.code_snippet}
                      </pre>
                    )}
                    <div className="grid gap-1.5 sm:grid-cols-2">
                      {q.options.map((opt, oIdx) => {
                        const chosen = answers[q.id] === oIdx;
                        const isCorrectOpt = res && res.correct_index === oIdx;
                        const isWrongChosen = res && chosen && !res.correct;
                        return (
                          <button
                            key={oIdx}
                            type="button"
                            onClick={() => setAnswers((prev) => ({ ...prev, [q.id]: oIdx }))}
                            className={`rounded-lg border px-3 py-2 text-left transition ${
                              isCorrectOpt
                                ? "border-emerald-500 bg-emerald-500/10 font-semibold"
                                : isWrongChosen
                                  ? "border-rose-500 bg-rose-500/10"
                                  : chosen
                                    ? "border-violet-500 bg-violet-600/10 font-medium"
                                    : "border-zinc-200 hover:border-violet-400 dark:border-[#2A2A35]"
                            }`}
                          >
                            {String.fromCharCode(65 + oIdx)}. {opt}
                          </button>
                        );
                      })}
                    </div>
                    {res && (
                      <div className="flex items-start gap-1.5 rounded bg-zinc-50 p-2 text-[11px] dark:bg-[#0D0D12]">
                        <CheckCircle2 className={`mt-0.5 h-3.5 w-3.5 shrink-0 ${res.correct ? "text-emerald-500" : "text-rose-500"}`} />
                        <span>{res.explanation_md}</span>
                      </div>
                    )}
                  </div>
                );
              })}

              <div className="flex justify-end">
                <Button size="sm" onClick={() => void handleSubmitQuiz()} disabled={busy}>
                  <ShieldCheck className="h-3.5 w-3.5" /> Check Answers &amp; Explanations
                </Button>
              </div>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
