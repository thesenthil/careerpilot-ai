"use client";

import {
  CheckCircle2,
  Clock,
  Flame,
  Plus,
  Send,
  ShieldAlert,
  Sparkles,
  Target,
  Timer,
  Trophy,
} from "lucide-react";
import { useEffect, useState } from "react";
import {
  CodingActivityHeatmap,
  DifficultyProgressChart,
  TopicReadinessChart,
} from "@/components/charts/coding-charts";
import { MonacoIDE } from "@/components/coding/monaco-ide";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { ApiError } from "@/lib/api/client";
import {
  codingApi,
  type AdaptiveRecommendationsOut,
  type AssessmentAttempt,
  type AssessmentDefinition,
  type CodingAnalyticsOut,
  type CodingLanguage,
  type CodingProblemDetail,
  type CodingTopic,
} from "@/lib/api/coding";

export function MockAssessmentsTab({ topics }: { topics: CodingTopic[] }) {
  const [definitions, setDefinitions] = useState<AssessmentDefinition[]>([]);
  const [attempts, setAttempts] = useState<AssessmentAttempt[]>([]);
  const [activeAttempt, setActiveAttempt] = useState<AssessmentAttempt | null>(null);
  const [activeProbIdx, setActiveProbIdx] = useState(0);
  const [probDetail, setProbDetail] = useState<CodingProblemDetail | null>(null);
  const [language, setLanguage] = useState<CodingLanguage>("python");
  const [code, setCode] = useState("");
  const [secondsLeft, setSecondsLeft] = useState(0);
  const [showBuilder, setShowBuilder] = useState(false);

  const [newTitle, setNewTitle] = useState("Custom Timed Mock (30m)");
  const [newDuration, setNewDuration] = useState(30);
  const [newCount, setNewCount] = useState(2);
  const [newTopic, setNewTopic] = useState("");
  const [allowHints, setAllowHints] = useState(false);

  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function refreshLists() {
    const [defs, atts] = await Promise.all([
      codingApi.listAssessments(),
      codingApi.listAssessmentAttempts(),
    ]);
    setDefinitions(defs);
    setAttempts(atts);
  }

  useEffect(() => {
    void refreshLists().catch((err) =>
      setError(err instanceof ApiError ? err.message : "Could not load assessments.")
    );
  }, []);

  useEffect(() => {
    if (!activeAttempt || activeAttempt.status !== "in_progress") return;
    setSecondsLeft(activeAttempt.remaining_seconds);
    const id = window.setInterval(() => {
      setSecondsLeft((s) => Math.max(0, s - 1));
    }, 1000);
    return () => window.clearInterval(id);
  }, [activeAttempt]);

  async function loadAssignedProblem(att: AssessmentAttempt, idx: number, lang: CodingLanguage) {
    const pid = att.assigned_problem_ids[idx];
    if (!pid) return;
    const det = await codingApi.getProblem(pid);
    setProbDetail(det);
    setActiveProbIdx(idx);
    const saved = att.autosave_state_json[`${pid}:${lang}`];
    setCode(saved ?? det.starters_by_language[lang] ?? "");
  }

  async function handleStart(defId: string) {
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const att = await codingApi.startAssessment(defId);
      setActiveAttempt(att);
      await loadAssignedProblem(att, 0, language);
      await refreshLists();
      setNotice(`Assessment started (${att.allow_ai_hints ? "AI allowed" : "AI locked"}).`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not start assessment.");
    } finally {
      setBusy(false);
    }
  }

  async function handleCreateCustom() {
    setBusy(true);
    setError(null);
    try {
      await codingApi.createAssessment({
        title: newTitle,
        duration_minutes: newDuration,
        problem_count: newCount,
        topics: newTopic ? [newTopic] : [],
        difficulties: [],
        allow_ai_hints: allowHints,
      });
      await refreshLists();
      setShowBuilder(false);
      setNotice("Created custom verified timed assessment blueprint.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to create assessment.");
    } finally {
      setBusy(false);
    }
  }

  async function handleAutosave() {
    if (!activeAttempt || !probDetail) return;
    setBusy(true);
    setError(null);
    try {
      const updated = await codingApi.autosaveAssessment(activeAttempt.attempt_id, {
        problem_id: probDetail.id,
        language,
        source_code: code,
      });
      setActiveAttempt(updated);
      setNotice("Assessment draft autosaved against server attempt.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save assessment draft.");
    } finally {
      setBusy(false);
    }
  }

  async function handleSubmitProblem() {
    if (!activeAttempt || !probDetail) return;
    setBusy(true);
    setError(null);
    try {
      const sub = await codingApi.submitSolution(probDetail.id, {
        language,
        source_code: code,
        assessment_attempt_id: activeAttempt.attempt_id,
      });
      setNotice(`Assessment submission recorded: ${sub.summary_text}`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Assessment execution notice.");
    } finally {
      setBusy(false);
    }
  }

  async function handleFinalize() {
    if (!activeAttempt) return;
    setBusy(true);
    setError(null);
    try {
      const fin = await codingApi.finalizeAssessment(activeAttempt.attempt_id);
      setActiveAttempt(fin);
      await refreshLists();
      setNotice(`Assessment finalized (${fin.status}): ${fin.score_pct}% internal completion.`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Finalize failed.");
    } finally {
      setBusy(false);
    }
  }

  const mins = Math.floor(secondsLeft / 60);
  const secs = String(secondsLeft % 60).padStart(2, "0");

  return (
    <div className="space-y-4 text-xs">
      <Alert
        variant="info"
        title="Timed Practice Assessment Simulator"
        message="Deadlines are enforced server-side (`expires_at`). Scored mode disables AI hints and reference reveals on both UI and backend (`HTTP 403`). Unverified AI drafts are excluded."
      />
      {error && <Alert variant="error" title="Assessment Notice" message={error} />}
      {notice && <Alert variant="success" title="Mock Assessment" message={notice} />}

      {!activeAttempt ? (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="text-sm font-semibold">Available Timed Assessments</h3>
            <Button size="sm" variant="outline" onClick={() => setShowBuilder((v) => !v)}>
              <Plus className="h-3.5 w-3.5" /> {showBuilder ? "Hide Custom Builder" : "Custom Assessment"}
            </Button>
          </div>

          {showBuilder && (
            <Card className="grid gap-2 md:grid-cols-5">
              <Input
                value={newTitle}
                onChange={(e) => setNewTitle(e.target.value)}
                placeholder="Assessment title"
                className="md:col-span-2 text-xs"
              />
              <Input
                type="number"
                min={10}
                max={180}
                value={newDuration}
                onChange={(e) => setNewDuration(Number(e.target.value) || 30)}
                aria-label="Duration minutes"
                className="text-xs"
              />
              <select
                value={newTopic}
                onChange={(e) => setNewTopic(e.target.value)}
                aria-label="Filter topic"
                className="rounded-lg border border-zinc-200 bg-white px-2 py-1.5 text-xs dark:border-[#2A2A35] dark:bg-[#111116]"
              >
                <option value="">Mixed Topics ({newCount} Qs)</option>
                {topics.map((t) => (
                  <option key={t.slug} value={t.slug}>
                    {t.name}
                  </option>
                ))}
              </select>
              <div className="flex items-center gap-2">
                <label className="flex items-center gap-1 text-[11px]">
                  <input
                    type="checkbox"
                    checked={allowHints}
                    onChange={(e) => setAllowHints(e.target.checked)}
                  />
                  Allow AI
                </label>
                <Input
                  type="number"
                  min={1}
                  max={6}
                  value={newCount}
                  onChange={(e) => setNewCount(Number(e.target.value) || 2)}
                  aria-label="Problem count"
                  className="w-16 text-xs"
                />
                <Button size="sm" onClick={() => void handleCreateCustom()} disabled={busy}>
                  Create
                </Button>
              </div>
            </Card>
          )}

          <div className="grid gap-3 md:grid-cols-3">
            {definitions.map((d) => (
              <Card key={d.id} className="flex flex-col justify-between space-y-3">
                <div className="space-y-1.5">
                  <div className="flex items-start justify-between gap-2">
                    <h4 className="text-sm font-semibold">{d.title}</h4>
                    <Badge tone={d.allow_ai_hints ? "blue" : "amber"}>
                      {d.allow_ai_hints ? "AI Guided" : "Strict Scored"}
                    </Badge>
                  </div>
                  <p className="text-[11px] text-zinc-500">
                    <Clock className="mr-1 inline h-3 w-3" />
                    {d.duration_minutes} mins · {d.problem_count} verified problems
                  </p>
                </div>
                <Button size="sm" onClick={() => void handleStart(d.id)} disabled={busy}>
                  <Timer className="h-3.5 w-3.5" /> Start / Resume Timed Test
                </Button>
              </Card>
            ))}
          </div>

          {attempts.length > 0 && (
            <Card className="space-y-2">
              <p className="font-semibold">Recent Assessment Attempts</p>
              {attempts.map((a) => (
                <div
                  key={a.attempt_id}
                  className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-zinc-200 p-2 dark:border-[#2A2A35]"
                >
                  <div>
                    <span className="font-medium">{a.title}</span>
                    <span className="ml-2 text-[11px] text-zinc-500">
                      Started {a.started_at.slice(0, 16).replace("T", " ")}
                    </span>
                  </div>
                  <div className="flex items-center gap-2">
                    <Badge tone={a.status === "in_progress" ? "blue" : a.score_pct >= 50 ? "emerald" : "rose"}>
                      {a.status} · {a.score_pct}%
                    </Badge>
                    {a.status === "in_progress" && (
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => {
                          setActiveAttempt(a);
                          void loadAssignedProblem(a, 0, language);
                        }}
                      >
                        Resume
                      </Button>
                    )}
                  </div>
                </div>
              ))}
            </Card>
          )}
        </div>
      ) : (
        <div className="space-y-3">
          <Card className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="text-sm font-semibold">{activeAttempt.title}</h3>
              <p className="text-[11px] text-zinc-500">
                {activeAttempt.allow_ai_hints
                  ? "Guided mode"
                  : "Strict scored mode: hints & editorial reveals are locked server-side."}
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <Badge tone={activeAttempt.status === "in_progress" ? "violet" : "emerald"}>
                <Timer className="h-3 w-3" />{" "}
                {activeAttempt.status === "in_progress" ? `${mins}:${secs} left` : `${activeAttempt.status} · ${activeAttempt.score_pct}%`}
              </Badge>
              {activeAttempt.status === "in_progress" && (
                <Button size="sm" variant="danger" onClick={() => void handleFinalize()} disabled={busy}>
                  Finalize &amp; Score
                </Button>
              )}
              <Button size="sm" variant="ghost" onClick={() => setActiveAttempt(null)}>
                Exit View
              </Button>
            </div>
          </Card>

          {activeAttempt.status === "in_progress" && probDetail ? (
            <div className="grid gap-3 lg:grid-cols-12">
              <Card className="space-y-3 lg:col-span-5">
                <div className="flex flex-wrap gap-1.5">
                  {activeAttempt.assigned_problem_ids.map((pid, idx) => (
                    <Button
                      key={pid}
                      size="sm"
                      variant={idx === activeProbIdx ? "primary" : "outline"}
                      onClick={() => void loadAssignedProblem(activeAttempt, idx, language)}
                    >
                      Problem {idx + 1}
                      {activeAttempt.accepted_problem_ids.includes(pid) && (
                        <CheckCircle2 className="h-3 w-3 text-emerald-400" />
                      )}
                    </Button>
                  ))}
                </div>
                <CardHeader className="p-0">
                  <CardTitle className="text-base">{probDetail.title}</CardTitle>
                  <CardDescription className="text-xs">
                    {probDetail.difficulty} · {probDetail.expected_time_complexity}
                  </CardDescription>
                </CardHeader>
                <p className="whitespace-pre-wrap leading-relaxed">{probDetail.statement_md}</p>
                {!activeAttempt.allow_ai_hints && (
                  <div className="flex items-center gap-1.5 rounded-lg border border-amber-500/30 bg-amber-500/10 p-2 text-[11px] text-amber-700 dark:text-amber-300">
                    <ShieldAlert className="h-4 w-4 shrink-0" />
                    AI mentor hints &amp; reference solution reveals are disabled during this timed session.
                  </div>
                )}
              </Card>

              <Card className="space-y-3 lg:col-span-7">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <select
                    value={language}
                    onChange={(e) => {
                      const nextL = e.target.value as CodingLanguage;
                      setLanguage(nextL);
                      void loadAssignedProblem(activeAttempt, activeProbIdx, nextL);
                    }}
                    className="rounded-lg border border-zinc-200 bg-white px-2.5 py-1.5 text-xs dark:border-[#2A2A35] dark:bg-[#111116]"
                  >
                    <option value="python">Python</option>
                    <option value="javascript">JavaScript</option>
                    <option value="typescript">TypeScript</option>
                    <option value="java">Java</option>
                    <option value="cpp">C++</option>
                    <option value="c">C</option>
                  </select>
                  <div className="flex gap-2">
                    <Button size="sm" variant="outline" onClick={() => void handleAutosave()} disabled={busy}>
                      Save Draft
                    </Button>
                    <Button size="sm" onClick={() => void handleSubmitProblem()} disabled={busy}>
                      <Send className="h-3.5 w-3.5" /> Submit Problem
                    </Button>
                  </div>
                </div>
                <MonacoIDE language={language} value={code} onChange={setCode} heightClass="h-[340px]" />
              </Card>
            </div>
          ) : (
            <Card className="space-y-2">
              <div className="flex items-center gap-2">
                <Trophy className="h-4 w-4 text-emerald-500" />
                <span className="text-sm font-semibold">
                  Final Score: {activeAttempt.accepted_problem_ids.length} /{" "}
                  {activeAttempt.assigned_problem_ids.length} accepted ({activeAttempt.score_pct}%)
                </span>
              </div>
              <p className="text-[11px] text-zinc-500">{activeAttempt.disclaimer}</p>
            </Card>
          )}
        </div>
      )}
    </div>
  );
}

export function CodingAnalyticsTab({
  onOpenProblem,
}: {
  onOpenProblem: (problemId: string) => void;
}) {
  const [analytics, setAnalytics] = useState<CodingAnalyticsOut | null>(null);
  const [recs, setRecs] = useState<AdaptiveRecommendationsOut | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    void (async () => {
      try {
        const [an, rc] = await Promise.all([
          codingApi.getAnalytics(),
          codingApi.getAdaptiveRecommendations(),
        ]);
        setAnalytics(an);
        setRecs(rc);
      } catch (err) {
        setError(err instanceof ApiError ? err.message : "Could not load coding analytics.");
      }
    })();
  }, []);

  async function handleAddRoadmap(topicSlug: string, title: string, reason: string) {
    setError(null);
    setNotice(null);
    try {
      const res = await codingApi.addRecommendationToRoadmap({
        topic_slug: topicSlug,
        title,
        description: reason,
        estimated_minutes: 45,
      });
      setNotice(res.message);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not add task to roadmap.");
    }
  }

  return (
    <div className="space-y-4 text-xs">
      {error && <Alert variant="error" title="Analytics Notice" message={error} />}
      {notice && <Alert variant="success" title="Roadmap Integration" message={notice} />}

      {analytics && (
        <>
          <Alert
            variant="info"
            title="Evidence-Based Coding Readiness Formula"
            message={analytics.formula_explanation}
          />

          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <Card className="space-y-1">
              <p className="text-[11px] text-zinc-500">Overall Readiness</p>
              <p className="text-2xl font-bold text-violet-600 dark:text-violet-400">
                {analytics.overall_readiness}%
              </p>
            </Card>
            <Card className="space-y-1">
              <p className="text-[11px] text-zinc-500">Curated DSA Solved</p>
              <p className="text-2xl font-bold">
                {analytics.total_problems_solved} / {analytics.total_curated_problems}
              </p>
            </Card>
            <Card className="space-y-1">
              <p className="text-[11px] text-zinc-500">SQL Sandbox &amp; Quizzes</p>
              <p className="text-2xl font-bold">
                {analytics.sql_solved_count} SQL · {analytics.placement_quizzes_taken} Quizzes
              </p>
            </Card>
            <Card className="space-y-1">
              <p className="text-[11px] text-zinc-500">Timed Assessments Finished</p>
              <p className="text-2xl font-bold">{analytics.assessments_completed}</p>
            </Card>
          </div>

          <div className="grid gap-4 lg:grid-cols-2">
            <Card className="space-y-2">
              <p className="font-semibold">Topic Mastery Readiness (%)</p>
              <TopicReadinessChart items={analytics.topic_mastery} />
            </Card>
            <Card className="space-y-2">
              <p className="font-semibold">Difficulty Progression (Solved vs Curated)</p>
              <DifficultyProgressChart items={analytics.difficulty_breakdown} />
            </Card>
          </div>

          <Card className="space-y-2">
            <p className="flex items-center gap-1.5 font-semibold">
              <Flame className="h-4 w-4 text-amber-500" /> 14-Day Coding Practice Heatmap
            </p>
            <CodingActivityHeatmap days={analytics.activity_heatmap} />
          </Card>
        </>
      )}

      {recs && (
        <Card className="space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="flex items-center gap-1.5 text-sm font-semibold">
                <Target className="h-4 w-4 text-violet-500" /> Adaptive Next Practice Recommendations
              </h3>
              <p className="text-[11px] text-zinc-500">
                Grounded in your judged coding history and Phase 4 Skill Gap Reports.
              </p>
            </div>
            {recs.linked_skill_gaps.length > 0 && (
              <Badge tone="blue">Skill gaps linked: {recs.linked_skill_gaps.slice(0, 3).join(", ")}</Badge>
            )}
          </div>
          <div className="grid gap-2 md:grid-cols-2">
            {recs.recommendations.map((r, idx) => (
              <div
                key={idx}
                className="flex flex-col justify-between space-y-2 rounded-xl border border-zinc-200 p-3 dark:border-[#2A2A35]"
              >
                <div className="space-y-1">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-semibold">{r.problem_title}</span>
                    <Badge tone={r.priority === "high" ? "rose" : "amber"}>{r.priority}</Badge>
                  </div>
                  <p className="text-[11px] text-zinc-500">{r.reason}</p>
                </div>
                <div className="flex flex-wrap gap-2">
                  {r.problem_id && (
                    <Button size="sm" variant="outline" onClick={() => onOpenProblem(r.problem_id!)}>
                      Solve Now
                    </Button>
                  )}
                  <Button
                    size="sm"
                    variant="secondary"
                    onClick={() => void handleAddRoadmap(r.topic_slug, `Practice ${r.problem_title}`, r.reason)}
                  >
                    <Sparkles className="h-3 w-3" /> Add to Roadmap
                  </Button>
                </div>
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  );
}
