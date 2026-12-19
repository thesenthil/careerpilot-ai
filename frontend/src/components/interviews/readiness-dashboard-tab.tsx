"use client";

import {
  BarChart3,
  BookOpen,
  Code2,
  Database,
  ExternalLink,
  Info,
  Map as MapIcon,
  Plus,
} from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import {
  InterviewCategoryMasteryChart,
  InterviewScoreTrendChart,
} from "@/components/charts/interview-charts";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { ApiError } from "@/lib/api/client";
import {
  interviewsApi,
  type InterviewAnalytics,
  type InterviewSessionSummary,
  type PostInterviewCoaching,
} from "@/lib/api/interviews";

interface ReadinessDashboardTabProps {
  initialSessionId?: string | null;
}

export function ReadinessDashboardTab({ initialSessionId }: ReadinessDashboardTabProps) {
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [analytics, setAnalytics] = useState<InterviewAnalytics | null>(null);
  const [sessions, setSessions] = useState<InterviewSessionSummary[]>([]);
  const [selectedSessionId, setSelectedSessionId] = useState<string>(initialSessionId || "");
  const [coaching, setCoaching] = useState<PostInterviewCoaching | null>(null);
  const [confidenceDraft, setConfidenceDraft] = useState<number>(3);
  const [addedTitles, setAddedTitles] = useState<Record<string, string>>({});

  const loadCoachingFor = useCallback(async (sid: string) => {
    if (!sid) {
      setCoaching(null);
      return;
    }
    try {
      const c = await interviewsApi.getSessionCoaching(sid);
      setCoaching(c);
      if (c.self_reported_confidence !== null) {
        setConfidenceDraft(c.self_reported_confidence);
      }
    } catch (err) {
      setCoaching(null);
      setError(err instanceof ApiError ? err.message : "Could not load session coaching.");
    }
  }, []);

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [stats, sessList] = await Promise.all([
        interviewsApi.getAnalytics(),
        interviewsApi.listSessions(25),
      ]);
      setAnalytics(stats);
      const completed = sessList.filter((s) => s.status === "completed");
      setSessions(completed);
      const targetSid =
        (initialSessionId && completed.some((s) => s.id === initialSessionId)
          ? initialSessionId
          : completed[0]?.id) || "";
      setSelectedSessionId(targetSid);
      if (targetSid) {
        await loadCoachingFor(targetSid);
      } else {
        setCoaching(null);
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load interview analytics.");
    } finally {
      setLoading(false);
    }
  }, [initialSessionId, loadCoachingFor]);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  async function handleSaveConfidence(val: number) {
    if (!selectedSessionId) return;
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      setConfidenceDraft(val);
      const res = await interviewsApi.setSessionConfidence(selectedSessionId, val);
      setNotice(res.note);
      const [stats, updatedCoaching] = await Promise.all([
        interviewsApi.getAnalytics(),
        interviewsApi.getSessionCoaching(selectedSessionId),
      ]);
      setAnalytics(stats);
      setCoaching(updatedCoaching);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save self-confidence.");
    } finally {
      setBusy(false);
    }
  }

  async function handleAddToRoadmap(task: {
    title: string;
    skill_slug: string;
    description: string;
    estimated_minutes: number;
  }) {
    if (!selectedSessionId) return;
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const out = await interviewsApi.addCoachingToRoadmap(selectedSessionId, task);
      setAddedTitles((prev) => ({ ...prev, [task.title]: out.roadmap_title }));
      setNotice(`${out.message} Status: '${out.task_status}'.`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not add task to roadmap.");
    } finally {
      setBusy(false);
    }
  }

  if (loading) return <Skeleton className="h-72 w-full" />;

  return (
    <div className="space-y-6">
      {error ? <Alert variant="error" message={error} /> : null}
      {notice ? <Alert variant="success" message={notice} /> : null}

      {analytics ? (
        <>
          {/* Separated Competency Summary Cards */}
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
            <Card className="p-4">
              <p className="text-xs text-zinc-500">Technical Practice Est.</p>
              <p className="mt-1 text-2xl font-bold text-violet-600 dark:text-violet-400">
                {analytics.technical_readiness_est}
                <span className="text-xs font-normal text-zinc-500">/100</span>
              </p>
              <p className="mt-1 text-[11px] text-zinc-500">
                {analytics.completed_sessions} completed · {analytics.total_answered_turns} turns
              </p>
            </Card>

            <Card className="p-4">
              <p className="text-xs text-zinc-500">Behavioral STAR Est.</p>
              <p className="mt-1 text-2xl font-bold text-emerald-600 dark:text-emerald-400">
                {analytics.behavioral_star_est}
                <span className="text-xs font-normal text-zinc-500">/100</span>
              </p>
              <p className="mt-1 text-[11px] text-zinc-500">HR &amp; STAR rubric sessions</p>
            </Card>

            <Card className="p-4">
              <p className="text-xs text-zinc-500">Communication &amp; Pacing</p>
              <p className="mt-1 text-2xl font-bold text-blue-600 dark:text-blue-400">
                {analytics.communication_pacing_est}
                <span className="text-xs font-normal text-zinc-500">/100</span>
              </p>
              <p className="mt-1 text-[11px] text-zinc-500">
                {analytics.avg_wpm !== null
                  ? `Avg ${analytics.avg_wpm} WPM · ${analytics.total_fillers} fillers`
                  : "Complete timed speech/text turns for WPM"}
              </p>
            </Card>

            <Card className="p-4">
              <p className="text-xs text-zinc-500">Topic Coverage</p>
              <p className="mt-1 text-2xl font-bold">{analytics.topic_coverage_pct}%</p>
              <p className="mt-1 text-[11px] text-zinc-500">
                {analytics.distinct_categories_practiced}/{analytics.total_categories} categories
                practiced
              </p>
            </Card>

            <Card className="border-amber-500/30 p-4">
              <div className="flex items-center justify-between gap-1">
                <p className="text-xs text-zinc-500">Self-Confidence Avg</p>
                <Badge tone="amber">Separate</Badge>
              </div>
              <p className="mt-1 text-2xl font-bold text-amber-600 dark:text-amber-400">
                {analytics.self_reported_confidence_avg !== null
                  ? `${analytics.self_reported_confidence_avg}/5`
                  : "Not rated"}
              </p>
              <p className="mt-1 text-[11px] text-zinc-500">Never inflates rubric estimates</p>
            </Card>
          </div>

          <Alert variant="info" message={analytics.limitations_notice} />

          {/* Charts */}
          <div className="grid gap-4 lg:grid-cols-2">
            <Card className="p-5">
              <CardHeader className="mb-3 p-0">
                <CardTitle className="flex items-center gap-2 text-base">
                  <BarChart3 className="h-4 w-4 text-violet-500" />
                  Category Rubric Performance
                </CardTitle>
                <CardDescription>
                  Estimated practice average per answered question category (zero prior inflation)
                </CardDescription>
              </CardHeader>
              {analytics.category_breakdown.length > 0 ? (
                <InterviewCategoryMasteryChart items={analytics.category_breakdown} />
              ) : (
                <p className="py-12 text-center text-xs text-zinc-500">
                  No answered interview categories yet. Start a text or voice mock session to see
                  category analytics.
                </p>
              )}
            </Card>

            <Card className="p-5">
              <CardHeader className="mb-3 p-0">
                <CardTitle className="text-base">Separated Competency Trend</CardTitle>
                <CardDescription>
                  Technical, Communication &amp; Behavioral STAR trends across completed sessions
                </CardDescription>
              </CardHeader>
              {analytics.recent_trend.length > 0 ? (
                <InterviewScoreTrendChart items={analytics.recent_trend} />
              ) : (
                <p className="py-12 text-center text-xs text-zinc-500">
                  Complete at least one interview session to visualize longitudinal progress.
                </p>
              )}
            </Card>
          </div>

          {/* Modality & Language Telemetry + Scoring Formula Documentation */}
          <div className="grid gap-4 lg:grid-cols-2">
            <Card className="p-5">
              <CardHeader className="mb-3 p-0">
                <CardTitle className="text-base">Practice Modality &amp; Languages</CardTitle>
                <CardDescription>{analytics.next_recommendation}</CardDescription>
              </CardHeader>
              <div className="flex flex-wrap gap-2">
                <Badge tone="violet">Text sessions: {analytics.mode_breakdown.text ?? 0}</Badge>
                <Badge tone="blue">Voice sessions: {analytics.mode_breakdown.voice ?? 0}</Badge>
                {analytics.language_breakdown.map((l) => (
                  <Badge key={l.language} tone="emerald">
                    {l.language.toUpperCase()}: {l.session_count} sessions ({l.answered_turns} turns)
                  </Badge>
                ))}
              </div>
            </Card>

            <Card className="p-5">
              <CardHeader className="mb-3 p-0">
                <CardTitle className="flex items-center gap-2 text-base">
                  <Info className="h-4 w-4 text-blue-500" />
                  Scoring Formulas &amp; Methodology
                </CardTitle>
              </CardHeader>
              <dl className="space-y-2 text-xs text-zinc-600 dark:text-zinc-300">
                {Object.entries(analytics.scoring_formulas).map(([k, desc]) => (
                  <div key={k}>
                    <dt className="font-mono font-semibold text-zinc-800 dark:text-zinc-100">
                      {k}
                    </dt>
                    <dd className="text-zinc-500 dark:text-zinc-400">{desc}</dd>
                  </div>
                ))}
              </dl>
            </Card>
          </div>
        </>
      ) : null}

      {/* Post-Interview Personalized Coaching & Cross-Module Integrations */}
      <Card className="space-y-4 p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-semibold">
              Post-Interview Coaching &amp; Cross-Module Integrations
            </h2>
            <p className="text-xs text-zinc-500">
              Select a completed session to rate self-confidence separately, launch matched Coding
              &amp; SQL drills, inspect free resources, or schedule pending Roadmap tasks.
            </p>
          </div>
          {sessions.length > 0 ? (
            <select
              aria-label="Completed session selector"
              value={selectedSessionId}
              onChange={(e) => {
                setSelectedSessionId(e.target.value);
                void loadCoachingFor(e.target.value);
              }}
              className="rounded-lg border border-zinc-200 bg-white px-3 py-1.5 text-xs dark:border-[#2A2A35] dark:bg-[#111116]"
            >
              {sessions.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.target_role} · {s.interview_type} ({s.mode}) · {s.created_at.slice(0, 10)}
                </option>
              ))}
            </select>
          ) : null}
        </div>

        {coaching ? (
          <div className="space-y-5">
            {/* Explicit Self-Confidence Reflection */}
            <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-amber-500/30 bg-amber-500/5 p-3">
              <div>
                <p className="text-xs font-semibold">Post-Interview Self-Confidence (1–5)</p>
                <p className="text-[11px] text-zinc-500">
                  Recorded strictly separately from technical &amp; behavioral rubric estimates.
                </p>
              </div>
              <div className="flex items-center gap-1.5">
                {[1, 2, 3, 4, 5].map((rating) => (
                  <Button
                    key={rating}
                    size="sm"
                    variant={confidenceDraft === rating ? "primary" : "outline"}
                    disabled={busy}
                    onClick={() => void handleSaveConfidence(rating)}
                  >
                    {rating}
                  </Button>
                ))}
              </div>
            </div>

            {coaching.missed_concepts.length > 0 ? (
              <div className="space-y-1">
                <p className="text-xs font-semibold">Missed Concepts &amp; Skill Gap Overlaps</p>
                <div className="flex flex-wrap gap-1.5">
                  {coaching.missed_concepts.map((c) => (
                    <Badge key={c} tone="rose">
                      {c}
                    </Badge>
                  ))}
                  {coaching.skill_gap_overlaps.map((g) => (
                    <Badge key={g} tone="amber">
                      Skill Gap: {g}
                    </Badge>
                  ))}
                </div>
              </div>
            ) : null}

            <div className="grid gap-4 lg:grid-cols-3">
              {/* Coding Prep Recommendations */}
              <div className="space-y-2 rounded-xl border border-zinc-200 p-3 dark:border-[#2A2A35]">
                <p className="flex items-center gap-1.5 text-xs font-semibold">
                  <Code2 className="h-3.5 w-3.5 text-violet-500" />
                  Recommended Coding Problems
                </p>
                <div className="space-y-2">
                  {coaching.coding_recommendations.map((c) => (
                    <Link
                      key={c.slug}
                      href={c.url_path}
                      className="block rounded-lg border border-zinc-200 p-2 text-xs hover:border-violet-500/40 dark:border-[#2A2A35]"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-medium">{c.title}</span>
                        <Badge tone="neutral">{c.difficulty}</Badge>
                      </div>
                      <p className="mt-0.5 text-[11px] text-zinc-500">{c.reason}</p>
                    </Link>
                  ))}
                </div>
              </div>

              {/* SQL Isolated Sandbox Recommendations */}
              <div className="space-y-2 rounded-xl border border-zinc-200 p-3 dark:border-[#2A2A35]">
                <p className="flex items-center gap-1.5 text-xs font-semibold">
                  <Database className="h-3.5 w-3.5 text-blue-500" />
                  Isolated SQL Practice
                </p>
                <div className="space-y-2">
                  {coaching.sql_recommendations.map((sq) => (
                    <Link
                      key={sq.slug}
                      href={sq.url_path}
                      className="block rounded-lg border border-zinc-200 p-2 text-xs hover:border-blue-500/40 dark:border-[#2A2A35]"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-medium">{sq.title}</span>
                        <Badge tone="blue">{sq.difficulty}</Badge>
                      </div>
                      <p className="mt-0.5 text-[11px] text-zinc-500">{sq.reason}</p>
                    </Link>
                  ))}
                </div>
              </div>

              {/* Verified Free Learning Resources */}
              <div className="space-y-2 rounded-xl border border-zinc-200 p-3 dark:border-[#2A2A35]">
                <p className="flex items-center gap-1.5 text-xs font-semibold">
                  <BookOpen className="h-3.5 w-3.5 text-emerald-500" />
                  Free Curated Resources
                </p>
                <div className="space-y-2">
                  {coaching.resource_recommendations.map((res) => (
                    <a
                      key={res.slug}
                      href={res.url}
                      target="_blank"
                      rel="noreferrer"
                      className="block rounded-lg border border-zinc-200 p-2 text-xs hover:border-emerald-500/40 dark:border-[#2A2A35]"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-medium">{res.title}</span>
                        <ExternalLink className="h-3 w-3 shrink-0 text-zinc-400" />
                      </div>
                      <p className="mt-0.5 text-[11px] text-zinc-500">
                        {res.provider_name} · {res.reason}
                      </p>
                    </a>
                  ))}
                </div>
              </div>
            </div>

            {/* Roadmap Task Integration */}
            <div className="space-y-2 rounded-xl border border-zinc-200 p-4 dark:border-[#2A2A35]">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p className="flex items-center gap-1.5 text-xs font-semibold">
                  <MapIcon className="h-3.5 w-3.5 text-violet-500" />
                  Add Follow-Up Study Tasks to Learning Roadmap
                </p>
                <div className="flex gap-2">
                  <Link href="/roadmap">
                    <Button size="sm" variant="outline">
                      Open Roadmap
                    </Button>
                  </Link>
                  {coaching.application_id ? (
                    <Link href="/applications">
                      <Button size="sm" variant="outline">
                        Back to Application Tracker
                      </Button>
                    </Link>
                  ) : null}
                </div>
              </div>
              <p className="text-[11px] text-zinc-500">{coaching.progress_warning}</p>
              <div className="space-y-2 pt-1">
                {coaching.roadmap_task_suggestions.map((task) => {
                  const savedIn = addedTitles[task.title];
                  return (
                    <div
                      key={task.title}
                      className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-zinc-200 p-2.5 text-xs dark:border-[#2A2A35]"
                    >
                      <div className="min-w-0 flex-1">
                        <p className="font-medium">{task.title}</p>
                        <p className="text-[11px] text-zinc-500">
                          {task.description} ({task.estimated_minutes} min · {task.reason})
                        </p>
                      </div>
                      <Button
                        size="sm"
                        variant={savedIn ? "outline" : "primary"}
                        disabled={busy || Boolean(savedIn)}
                        onClick={() => void handleAddToRoadmap(task)}
                      >
                        <Plus className="h-3.5 w-3.5" />
                        {savedIn ? `Added (${savedIn})` : "Add to Roadmap"}
                      </Button>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
        ) : (
          <p className="text-xs text-zinc-500">
            Complete an interview session in Text Practice Mock or Voice Room to generate
            personalized coding, SQL, resource, and roadmap recommendations.
          </p>
        )}
      </Card>
    </div>
  );
}
