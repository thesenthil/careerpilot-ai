"use client";

import {
  AlertTriangle,
  BarChart3,
  BookOpen,
  Bug,
  CheckCircle2,
  Code2,
  Database,
  Eye,
  GraduationCap,
  History,
  Play,
  RotateCcw,
  Save,
  Search,
  Send,
  ShieldAlert,
  Sparkles,
  Timer,
  Trash2,
  Workflow,
  Wrench,
} from "lucide-react";
import { useCallback, useEffect, useMemo, useState } from "react";
import { AlgoVisualizer } from "@/components/coding/algo-visualizer";
import {
  CodingAnalyticsTab,
  MockAssessmentsTab,
} from "@/components/coding/assessments-analytics-tabs";
import { MonacoIDE } from "@/components/coding/monaco-ide";
import { PlacementTracksTab, SqlPracticeTab } from "@/components/coding/sql-placement-tabs";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Textarea } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { ApiError } from "@/lib/api/client";
import {
  codingApi,
  type CodingHint,
  type CodingLanguage,
  type CodingProblemDetail,
  type CodingProblemSummary,
  type CodingReview,
  type CodingSubmission,
  type CodingTopic,
  type RevealSolutionOut,
  type RuntimeInfo,
  type VerifyProblemOut,
  type WorkerHealth,
} from "@/lib/api/coding";

type CodingTab =
  | "library"
  | "playground"
  | "sql"
  | "visualizer"
  | "placement"
  | "assessments"
  | "analytics"
  | "submissions";
type ConsoleTab = "public" | "custom" | "output" | "mentor";

export default function CodingWorkspacePage() {
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [tab, setTab] = useState<CodingTab>("library");
  const [consoleTab, setConsoleTab] = useState<ConsoleTab>("public");

  const [workerHealth, setWorkerHealth] = useState<WorkerHealth | null>(null);
  const [runtimes, setRuntimes] = useState<RuntimeInfo[]>([]);
  const [topics, setTopics] = useState<CodingTopic[]>([]);
  const [problems, setProblems] = useState<CodingProblemSummary[]>([]);
  const [submissions, setSubmissions] = useState<CodingSubmission[]>([]);

  const [topicFilter, setTopicFilter] = useState("");
  const [diffFilter, setDiffFilter] = useState("");
  const [searchQuery, setSearchQuery] = useState("");

  // Active Playground State
  const [activeProblem, setActiveProblem] = useState<CodingProblemDetail | null>(null);
  const [language, setLanguage] = useState<CodingLanguage>("python");
  const [sourceCode, setSourceCode] = useState("");
  const [customStdin, setCustomStdin] = useState("");
  const [fontSize, setFontSize] = useState(14);
  const [unlockedHints, setUnlockedHints] = useState(0);
  const [revealedSolution, setRevealedSolution] = useState<RevealSolutionOut | null>(null);
  const [confirmReset, setConfirmReset] = useState(false);
  const [draftSavedAt, setDraftSavedAt] = useState<string | null>(null);
  const [latestResult, setLatestResult] = useState<CodingSubmission | null>(null);

  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Phase 5D AI Mentor, Debugger, Reviewer & Generator state
  const [hintsHistory, setHintsHistory] = useState<CodingHint[]>([]);
  const [reviewsHistory, setReviewsHistory] = useState<CodingReview[]>([]);
  const [nextHintLevel, setNextHintLevel] = useState(1);
  const [showGenerator, setShowGenerator] = useState(false);
  const [genTopic, setGenTopic] = useState("arrays");
  const [genDifficulty, setGenDifficulty] = useState<"easy" | "medium" | "hard">("medium");
  const [genFocus, setGenFocus] = useState("");
  const [verifyResult, setVerifyResult] = useState<VerifyProblemOut | null>(null);

  const applyProblemLanguageState = useCallback(
    (detail: CodingProblemDetail, lang: CodingLanguage) => {
      const saved = detail.drafts.find((d) => d.language === lang);
      if (saved) {
        setSourceCode(saved.source_code);
        setCustomStdin(saved.custom_stdin);
        setDraftSavedAt(saved.updated_at);
      } else {
        setSourceCode(detail.starters_by_language[lang] ?? "");
        setCustomStdin(detail.public_test_cases[0]?.input_data ?? "");
        setDraftSavedAt(null);
      }
    },
    []
  );

  const openProblem = useCallback(
    async (problemId: string, preferredLang?: CodingLanguage) => {
      setBusy(true);
      setError(null);
      try {
        const detail = await codingApi.getProblem(problemId);
        setActiveProblem(detail);
        const nextLang = preferredLang ?? language;
        setLanguage(nextLang);
        applyProblemLanguageState(detail, nextLang);
        setUnlockedHints(0);
        setRevealedSolution(null);
        setConfirmReset(false);
        setLatestResult(null);
        setVerifyResult(null);
        const [hints, reviews] = await Promise.all([
          codingApi.listHints(problemId),
          codingApi.listReviews(problemId),
        ]);
        setHintsHistory(hints);
        setReviewsHistory(reviews);
        setNextHintLevel(Math.min(5, (hints[0]?.hint_level ?? 0) + 1));
        setTab("playground");
      } catch (err) {
        setError(err instanceof ApiError ? err.message : "Could not load problem.");
      } finally {
        setBusy(false);
      }
    },
    [applyProblemLanguageState, language]
  );

  useEffect(() => {
    let cancelled = false;
    async function init() {
      try {
        const [health, rtList, topicList, probRes, subList] = await Promise.all([
          codingApi.workerHealth(),
          codingApi.runtimes(),
          codingApi.listTopics(),
          codingApi.listProblems({ limit: 100 }),
          codingApi.listSubmissions(),
        ]);
        if (cancelled) return;
        setWorkerHealth(health);
        setRuntimes(rtList);
        setTopics(topicList);
        setProblems(probRes.items);
        setSubmissions(subList);
        if (probRes.items[0]) {
          const detail = await codingApi.getProblem(probRes.items[0].id);
          if (!cancelled) {
            setActiveProblem(detail);
            applyProblemLanguageState(detail, "python");
          }
        }
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof ApiError ? err.message : "Failed to initialize coding studio.");
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    void init();
    return () => {
      cancelled = true;
    };
  }, [applyProblemLanguageState]);

  const filteredProblems = useMemo(() => {
    return problems.filter((p) => {
      if (topicFilter && p.primary_topic_slug !== topicFilter) return false;
      if (diffFilter && p.difficulty !== diffFilter) return false;
      if (searchQuery.trim()) {
        const hay = `${p.title} ${p.slug} ${p.topic_tags.join(" ")}`.toLowerCase();
        if (!hay.includes(searchQuery.trim().toLowerCase())) return false;
      }
      return true;
    });
  }, [problems, topicFilter, diffFilter, searchQuery]);

  const activeRuntime = useMemo(
    () => runtimes.find((r) => r.language === language),
    [runtimes, language]
  );

  async function handleSaveDraft(silent = false) {
    if (!activeProblem) return;
    try {
      const saved = await codingApi.saveDraft(activeProblem.id, {
        language,
        source_code: sourceCode,
        custom_stdin: customStdin,
      });
      setDraftSavedAt(saved.updated_at);
      setActiveProblem((prev) => {
        if (!prev) return prev;
        const others = prev.drafts.filter((d) => d.language !== language);
        return { ...prev, drafts: [...others, saved] };
      });
      if (!silent) setNotice(`Saved ${language} draft.`);
    } catch (err) {
      if (!silent) setError(err instanceof ApiError ? err.message : "Could not save draft.");
    }
  }

  // Gentle autosave every 4s after code/stdin edits while on playground
  useEffect(() => {
    if (!activeProblem || tab !== "playground" || !sourceCode.trim()) return;
    const starter = activeProblem.starters_by_language[language] ?? "";
    const existing = activeProblem.drafts.find((d) => d.language === language);
    if (!existing && sourceCode === starter) return;
    const t = setTimeout(() => {
      void codingApi
        .saveDraft(activeProblem.id, {
          language,
          source_code: sourceCode,
          custom_stdin: customStdin,
        })
        .then((saved) => setDraftSavedAt(saved.updated_at))
        .catch(() => {});
    }, 4000);
    return () => clearTimeout(t);
  }, [activeProblem, tab, language, sourceCode, customStdin]);

  function handleLanguageSwitch(nextLang: CodingLanguage) {
    setLanguage(nextLang);
    if (activeProblem) {
      applyProblemLanguageState(activeProblem, nextLang);
    }
    setConfirmReset(false);
  }

  async function handleConfirmReset() {
    if (!activeProblem) return;
    setBusy(true);
    try {
      await codingApi.resetDraft(activeProblem.id, language);
      const fresh = activeProblem.starters_by_language[language] ?? "";
      setSourceCode(fresh);
      setCustomStdin(activeProblem.public_test_cases[0]?.input_data ?? "");
      setDraftSavedAt(null);
      setActiveProblem((prev) =>
        prev ? { ...prev, drafts: prev.drafts.filter((d) => d.language !== language) } : prev
      );
      setConfirmReset(false);
      setNotice(`Reset ${language} code back to starter template.`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not reset draft.");
    } finally {
      setBusy(false);
    }
  }

  async function handleRun(mode: "public" | "custom") {
    if (!activeProblem) return;
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const sub = await codingApi.runCode(activeProblem.id, {
        mode,
        language,
        source_code: sourceCode,
        custom_stdin: customStdin,
      });
      setLatestResult(sub);
      setConsoleTab("output");
      setSubmissions(await codingApi.listSubmissions());
      setNotice(sub.summary_text);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Execution failed.");
    } finally {
      setBusy(false);
    }
  }

  async function handleSubmit() {
    if (!activeProblem) return;
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const sub = await codingApi.submitSolution(activeProblem.id, {
        language,
        source_code: sourceCode,
      });
      setLatestResult(sub);
      setConsoleTab("output");
      const [subList, refreshedTopics] = await Promise.all([
        codingApi.listSubmissions(),
        codingApi.listTopics(),
      ]);
      setSubmissions(subList);
      setTopics(refreshedTopics);
      setNotice(sub.summary_text);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Submission failed.");
    } finally {
      setBusy(false);
    }
  }

  async function handleRevealSolution() {
    if (!activeProblem) return;
    setBusy(true);
    setError(null);
    try {
      const rev = await codingApi.revealSolution(activeProblem.id, {
        confirm_reveal: true,
        language,
      });
      setRevealedSolution(rev);
      setUnlockedHints(5);
      setNotice("Revealed reference solution & editorial (Learning Mode).");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not reveal reference solution.");
    } finally {
      setBusy(false);
    }
  }

  async function handleDeleteSubmission(id: string) {
    setBusy(true);
    try {
      await codingApi.deleteSubmission(id);
      setSubmissions((prev) => prev.filter((s) => s.id !== id));
      setNotice("Deleted submission record.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not delete submission.");
    } finally {
      setBusy(false);
    }
  }

  async function handleRequestHint(useAi: boolean) {
    if (!activeProblem) return;
    setBusy(true);
    setError(null);
    try {
      const hint = await codingApi.requestHint(activeProblem.id, {
        language,
        hint_level: nextHintLevel,
        source_code: sourceCode,
        use_ai: useAi,
      });
      setHintsHistory((prev) => [hint, ...prev]);
      setNextHintLevel((lvl) => Math.min(5, lvl + 1));
      setConsoleTab("mentor");
      setNotice(`Generated Level ${hint.hint_level} hint (${hint.generation_mode}).`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not generate hint.");
    } finally {
      setBusy(false);
    }
  }

  async function handleRequestReview(kind: "debug" | "review", useAi: boolean) {
    if (!activeProblem) return;
    setBusy(true);
    setError(null);
    try {
      const rev = await codingApi.requestReview(activeProblem.id, {
        review_kind: kind,
        language,
        source_code: sourceCode || " ",
        submission_id: latestResult?.id,
        use_ai: useAi,
      });
      setReviewsHistory((prev) => [rev, ...prev]);
      setConsoleTab("mentor");
      setNotice(`Completed ${kind} report (${rev.generation_mode}).`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not complete code review.");
    } finally {
      setBusy(false);
    }
  }

  async function handleGenerateProblem() {
    setBusy(true);
    setError(null);
    try {
      const created = await codingApi.generateProblem({
        topic_slug: genTopic,
        difficulty: genDifficulty,
        focus_concept: genFocus,
      });
      setProblems((await codingApi.listProblems({ limit: 100 })).items);
      setActiveProblem(created);
      applyProblemLanguageState(created, language);
      setHintsHistory([]);
      setReviewsHistory([]);
      setVerifyResult(null);
      setShowGenerator(false);
      setTab("playground");
      setNotice(
        `Generated "${created.title}" as unverified_draft (excluded from scored assessments until verified).`
      );
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not generate AI problem.");
    } finally {
      setBusy(false);
    }
  }

  async function handleVerifyProblem() {
    if (!activeProblem) return;
    setBusy(true);
    setError(null);
    try {
      const res = await codingApi.verifyProblem(activeProblem.id);
      setVerifyResult(res);
      setActiveProblem((prev) =>
        prev
          ? {
              ...prev,
              verification_status: res.verification_status,
              is_assessment_eligible: res.is_assessment_eligible,
            }
          : prev
      );
      setProblems((await codingApi.listProblems({ limit: 100 })).items);
      setNotice(res.message);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not verify problem.");
    } finally {
      setBusy(false);
    }
  }

  if (loading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-24 w-full" />
        <Skeleton className="h-96 w-full" />
      </div>
    );
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="text-2xl font-semibold tracking-tight">Coding Interview Preparation</h1>
            <Badge tone="violet">Phase 5 · Original DSA Library &amp; Monaco IDE</Badge>
          </div>
          <p className="mt-1 text-sm text-zinc-600 dark:text-zinc-400">
            63 verified original problems across all 21 DSA &amp; CS topics with strict hidden-test
            isolation and sidecar sandbox controls.
          </p>
        </div>
        <div className="flex flex-wrap gap-1.5 text-xs">
          <Badge tone={workerHealth?.worker_reachable ? "emerald" : "amber"}>
            {workerHealth?.worker_reachable
              ? `Sandbox Online (${workerHealth.available_languages.length} runtimes)`
              : "Sandbox Worker Offline (No Host Execution)"}
          </Badge>
        </div>
      </div>

      {workerHealth && !workerHealth.worker_reachable && (
        <Alert
          variant="info"
          title="Isolated Code Execution Worker Status"
          message={workerHealth.blocker_reason}
        />
      )}
      {error && <Alert variant="error" title="Execution Notice" message={error} />}
      {notice && <Alert variant="success" title="Coding Studio" message={notice} />}

      {/* Workspace Tabs */}
      <div className="flex flex-wrap gap-1.5 border-b border-zinc-200 pb-2 text-xs dark:border-[#2A2A35]">
        {(
          [
            ["library", `Problem Library (${problems.length})`, BookOpen],
            ["playground", "Monaco Playground", Code2],
            ["sql", "SQL Sandbox", Database],
            ["visualizer", "Algorithm Visualizer", Workflow],
            ["placement", "Placement Tracks", GraduationCap],
            ["assessments", "Mock Assessments", Timer],
            ["analytics", "Coding Analytics", BarChart3],
            ["submissions", `Submission History (${submissions.length})`, History],
          ] as const
        ).map(([id, label, Icon]) => (
          <button
            key={id}
            type="button"
            onClick={() => setTab(id)}
            className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 font-medium transition ${
              tab === id
                ? "bg-violet-600 text-white"
                : "text-zinc-600 hover:bg-zinc-100 dark:text-zinc-400 dark:hover:bg-white/5"
            }`}
          >
            <Icon className="h-3.5 w-3.5" /> {label}
          </button>
        ))}
      </div>

      {/* TAB 1: PROBLEM LIBRARY */}
      {tab === "library" && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="text-xs text-zinc-500">
              Showing {filteredProblems.length} of {problems.length} problems across 21 DSA topics.
            </p>
            <Button
              size="sm"
              variant="outline"
              onClick={() => setShowGenerator((v) => !v)}
            >
              <Sparkles className="h-3.5 w-3.5" />{" "}
              {showGenerator ? "Hide AI Problem Generator" : "AI Generate Practice Problem"}
            </Button>
          </div>

          {showGenerator && (
            <Card className="space-y-3 border-violet-500/30 text-xs">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <p className="font-semibold">AI Original Problem Generator</p>
                  <p className="text-[11px] text-zinc-500">
                    New drafts start as <code>unverified_draft</code> and stay excluded from timed
                    assessments until verified against sandbox tests.
                  </p>
                </div>
                <Badge tone="amber">Consent-Gated · Unverified Until Tested</Badge>
              </div>
              <div className="grid gap-2 md:grid-cols-4">
                <select
                  value={genTopic}
                  onChange={(e) => setGenTopic(e.target.value)}
                  aria-label="Generator topic"
                  className="rounded-lg border border-zinc-200 bg-white px-3 py-2 text-xs dark:border-[#2A2A35] dark:bg-[#111116]"
                >
                  {topics.map((t) => (
                    <option key={t.slug} value={t.slug}>
                      {t.name}
                    </option>
                  ))}
                </select>
                <select
                  value={genDifficulty}
                  onChange={(e) => setGenDifficulty(e.target.value as "easy" | "medium" | "hard")}
                  aria-label="Generator difficulty"
                  className="rounded-lg border border-zinc-200 bg-white px-3 py-2 text-xs dark:border-[#2A2A35] dark:bg-[#111116]"
                >
                  <option value="easy">Easy</option>
                  <option value="medium">Medium</option>
                  <option value="hard">Hard</option>
                </select>
                <Input
                  value={genFocus}
                  onChange={(e) => setGenFocus(e.target.value)}
                  placeholder="Optional concept (e.g. monotonic stack)"
                  className="text-xs"
                />
                <Button size="sm" onClick={() => void handleGenerateProblem()} disabled={busy}>
                  <Sparkles className="h-3.5 w-3.5" /> Generate Draft
                </Button>
              </div>
            </Card>
          )}

          <Card className="cp-glass space-y-3">
            <div className="grid gap-2 md:grid-cols-4">
              <div className="relative md:col-span-2">
                <Search className="pointer-events-none absolute top-2.5 left-3 h-4 w-4 text-zinc-400" />
                <Input
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="Search 63 curated problems by title, slug, or tag..."
                  className="pl-9 text-xs"
                />
              </div>
              <select
                value={topicFilter}
                onChange={(e) => setTopicFilter(e.target.value)}
                aria-label="Filter by topic"
                className="rounded-lg border border-zinc-200 bg-white px-3 py-2 text-xs dark:border-[#2A2A35] dark:bg-[#111116]"
              >
                <option value="">All 21 Topics</option>
                {topics.map((t) => (
                  <option key={t.slug} value={t.slug}>
                    {t.name} ({t.solved_problems}/{t.total_problems})
                  </option>
                ))}
              </select>
              <select
                value={diffFilter}
                onChange={(e) => setDiffFilter(e.target.value)}
                aria-label="Filter by difficulty"
                className="rounded-lg border border-zinc-200 bg-white px-3 py-2 text-xs dark:border-[#2A2A35] dark:bg-[#111116]"
              >
                <option value="">All Difficulties</option>
                <option value="easy">Easy</option>
                <option value="medium">Medium</option>
                <option value="hard">Hard</option>
              </select>
            </div>

            <div className="flex flex-wrap gap-1.5 text-[11px]">
              {topics.map((t) => (
                <button
                  key={t.slug}
                  type="button"
                  onClick={() => setTopicFilter(topicFilter === t.slug ? "" : t.slug)}
                  className={`rounded-full border px-2.5 py-0.5 transition ${
                    topicFilter === t.slug
                      ? "border-violet-500 bg-violet-600 text-white"
                      : "border-zinc-200 hover:border-violet-400 dark:border-[#2A2A35]"
                  }`}
                >
                  {t.name} ({t.solved_problems}/{t.total_problems})
                </button>
              ))}
            </div>
          </Card>

          <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-3">
            {filteredProblems.map((p) => (
              <Card key={p.id} className="flex flex-col justify-between space-y-3 text-xs">
                <div className="space-y-1.5">
                  <div className="flex items-start justify-between gap-2">
                    <h3 className="text-sm font-semibold">{p.title}</h3>
                    <Badge
                      tone={
                        p.difficulty === "easy"
                          ? "emerald"
                          : p.difficulty === "medium"
                            ? "amber"
                            : "rose"
                      }
                    >
                      {p.difficulty}
                    </Badge>
                  </div>
                  <p className="text-[11px] text-zinc-500">
                    Topic: {p.primary_topic_slug.replaceAll("_", " ")} · Time:{" "}
                    {p.expected_time_complexity}
                  </p>
                  <div className="flex flex-wrap gap-1">
                    {p.topic_tags.map((tg) => (
                      <Badge key={tg} tone="neutral">
                        {tg}
                      </Badge>
                    ))}
                    {p.is_solved && (
                      <Badge tone="emerald">
                        <CheckCircle2 className="h-3 w-3" /> Solved
                      </Badge>
                    )}
                  </div>
                </div>
                <Button size="sm" onClick={() => void openProblem(p.id)} disabled={busy}>
                  <Code2 className="h-3.5 w-3.5" /> Open in Playground
                </Button>
              </Card>
            ))}
          </div>
        </div>
      )}

      {/* TAB 2: MONACO PLAYGROUND */}
      {tab === "playground" && activeProblem && (
        <div className="grid gap-4 lg:grid-cols-12">
          {/* LEFT PANEL: Problem Spec, Examples, Hints & Learning Reveal */}
          <Card className="space-y-3 text-xs lg:col-span-5 lg:max-h-[760px] lg:overflow-y-auto">
            <CardHeader className="p-0">
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <CardTitle className="text-base">{activeProblem.title}</CardTitle>
                  <Badge
                    tone={
                      activeProblem.difficulty === "easy"
                        ? "emerald"
                        : activeProblem.difficulty === "medium"
                          ? "amber"
                          : "rose"
                    }
                  >
                    {activeProblem.difficulty}
                  </Badge>
                  {activeProblem.source_type === "ai_generated" && (
                    <Badge tone={activeProblem.is_assessment_eligible ? "emerald" : "amber"}>
                      {activeProblem.verification_status}
                    </Badge>
                  )}
                </div>
                {activeProblem.source_type === "ai_generated" && (
                  <div className="mt-1.5 flex flex-wrap items-center gap-2">
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={() => void handleVerifyProblem()}
                      disabled={busy}
                    >
                      <CheckCircle2 className="h-3.5 w-3.5" /> Verify Problem Against Sandbox
                    </Button>
                    {verifyResult && (
                      <span className="text-[11px] text-zinc-500">{verifyResult.message}</span>
                    )}
                  </div>
                )}
                <CardDescription className="text-[11px]">
                  v{activeProblem.current_version_number} · Target:{" "}
                  {activeProblem.expected_time_complexity} /{" "}
                  {activeProblem.expected_space_complexity} · Hidden tests:{" "}
                  {activeProblem.hidden_test_count}
                </CardDescription>
              </div>
            </CardHeader>

            <p className="leading-relaxed text-zinc-800 dark:text-zinc-200">
              {activeProblem.statement_md}
            </p>

            <div className="space-y-1 rounded-lg border border-zinc-200 p-2.5 dark:border-[#2A2A35]">
              <p>
                <strong>Input:</strong> {activeProblem.input_format_md}
              </p>
              <p>
                <strong>Output:</strong> {activeProblem.output_format_md}
              </p>
              <p>
                <strong>Constraints:</strong> {activeProblem.constraints_md}
              </p>
            </div>

            <div className="space-y-2">
              <p className="font-semibold text-zinc-500">Public Examples</p>
              {activeProblem.examples_json.map((ex, idx) => (
                <div
                  key={idx}
                  className="space-y-1 rounded-lg border border-zinc-200 bg-zinc-50 p-2.5 dark:border-[#2A2A35] dark:bg-[#0D0D12]"
                >
                  <p className="font-mono text-[11px]">
                    <strong>Input:</strong> {ex.input}
                  </p>
                  <p className="font-mono text-[11px]">
                    <strong>Output:</strong> {ex.output}
                  </p>
                  <p className="text-[11px] text-zinc-500">{ex.explanation}</p>
                </div>
              ))}
            </div>

            <div className="space-y-2 border-t border-zinc-200 pt-2 dark:border-[#2A2A35]">
              <div className="flex items-center justify-between">
                <p className="font-semibold">Progressive Socratic Hints</p>
                {unlockedHints < activeProblem.hints_level1_to_4.length && (
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => setUnlockedHints((n) => n + 1)}
                  >
                    Reveal Hint Level {unlockedHints + 1}
                  </Button>
                )}
              </div>
              {activeProblem.hints_level1_to_4.slice(0, unlockedHints).map((h, idx) => (
                <div
                  key={idx}
                  className="rounded-lg border border-violet-500/30 bg-violet-500/5 p-2 text-[11px]"
                >
                  <strong>Level {idx + 1}:</strong> {h}
                </div>
              ))}

              {!revealedSolution ? (
                <Button
                  size="sm"
                  variant="ghost"
                  onClick={() => void handleRevealSolution()}
                  disabled={busy}
                >
                  <Eye className="h-3.5 w-3.5" /> Reveal Editorial &amp; Reference Solution
                </Button>
              ) : (
                <div className="space-y-2 rounded-lg border border-amber-500/40 bg-amber-500/5 p-2.5 text-[11px]">
                  <p className="font-semibold">Editorial (Learning Mode)</p>
                  <p>{revealedSolution.editorial_md}</p>
                  <pre className="overflow-x-auto rounded bg-zinc-900 p-2 text-zinc-100">
                    {revealedSolution.source_code}
                  </pre>
                </div>
              )}
            </div>
          </Card>

          {/* RIGHT/CENTER PANEL: Toolbar, Monaco Editor & Bottom Execution Console */}
          <div className="space-y-3 lg:col-span-7">
            <Card className="space-y-3 p-3 text-xs">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap items-center gap-2">
                  <select
                    value={language}
                    onChange={(e) => handleLanguageSwitch(e.target.value as CodingLanguage)}
                    aria-label="Programming Language"
                    className="rounded-lg border border-zinc-200 bg-white px-2.5 py-1.5 text-xs dark:border-[#2A2A35] dark:bg-[#111116]"
                  >
                    {runtimes.map((r) => (
                      <option key={r.language} value={r.language}>
                        {r.display_name} {r.is_verified ? "✓" : "(Worker Offline)"}
                      </option>
                    ))}
                  </select>
                  <select
                    value={fontSize}
                    onChange={(e) => setFontSize(Number(e.target.value))}
                    aria-label="Editor Font Size"
                    className="rounded-lg border border-zinc-200 bg-white px-2 py-1.5 text-xs dark:border-[#2A2A35] dark:bg-[#111116]"
                  >
                    {[12, 14, 16, 18].map((sz) => (
                      <option key={sz} value={sz}>
                        {sz}px
                      </option>
                    ))}
                  </select>
                  <Button size="sm" variant="outline" onClick={() => void handleSaveDraft(false)}>
                    <Save className="h-3.5 w-3.5" /> Save
                  </Button>
                  {!confirmReset ? (
                    <Button size="sm" variant="ghost" onClick={() => setConfirmReset(true)}>
                      <RotateCcw className="h-3.5 w-3.5" /> Reset
                    </Button>
                  ) : (
                    <div className="flex items-center gap-1">
                      <Button size="sm" variant="danger" onClick={() => void handleConfirmReset()}>
                        Confirm Reset
                      </Button>
                      <Button size="sm" variant="ghost" onClick={() => setConfirmReset(false)}>
                        Cancel
                      </Button>
                    </div>
                  )}
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <Button
                    size="sm"
                    variant="secondary"
                    onClick={() =>
                      void handleRun(consoleTab === "custom" ? "custom" : "public")
                    }
                    disabled={busy}
                  >
                    <Play className="h-3.5 w-3.5" /> Run Code
                  </Button>
                  <Button size="sm" onClick={() => void handleSubmit()} disabled={busy}>
                    <Send className="h-3.5 w-3.5" /> Submit Solution
                  </Button>
                </div>
              </div>

              <div className="flex flex-wrap items-center justify-between text-[11px] text-zinc-500">
                <span>
                  Runtime: {activeRuntime?.version_label ?? language} —{" "}
                  {activeRuntime?.is_verified ? (
                    <span className="text-emerald-600 dark:text-emerald-400">Verified Sandbox</span>
                  ) : (
                    <span className="inline-flex items-center gap-1 text-amber-600 dark:text-amber-400">
                      <ShieldAlert className="h-3 w-3" /> Unverified / Worker Offline (HTTP 503 on execute)
                    </span>
                  )}
                </span>
                <span>
                  {draftSavedAt
                    ? `Draft autosaved (${draftSavedAt.slice(11, 19)})`
                    : "Starter scaffold loaded"}
                </span>
              </div>

              <MonacoIDE
                language={activeRuntime?.monaco_language ?? language}
                value={sourceCode}
                onChange={setSourceCode}
                fontSize={fontSize}
                onRunShortcut={() => void handleRun(consoleTab === "custom" ? "custom" : "public")}
                onSaveShortcut={() => void handleSaveDraft(false)}
              />
            </Card>

            {/* BOTTOM PANEL: Public Tests / Custom Input / Execution Results / AI Mentor */}
            <Card className="space-y-3 p-3 text-xs">
              <div className="flex flex-wrap gap-2 border-b border-zinc-200 pb-2 dark:border-[#2A2A35]">
                {(
                  [
                    ["public", "Public Test Cases"],
                    ["custom", "Custom Stdin Runner"],
                    ["output", "Console & Verdict"],
                    ["mentor", "AI Mentor & Debugger"],
                  ] as const
                ).map(([cid, label]) => (
                  <button
                    key={cid}
                    type="button"
                    onClick={() => setConsoleTab(cid)}
                    className={`rounded-md px-2.5 py-1 font-medium ${
                      consoleTab === cid
                        ? "bg-violet-600 text-white"
                        : "text-zinc-500 hover:bg-zinc-100 dark:hover:bg-white/5"
                    }`}
                  >
                    {label}
                  </button>
                ))}
              </div>

              {consoleTab === "public" && (
                <div className="grid gap-2 md:grid-cols-2">
                  {activeProblem.public_test_cases.map((tc, i) => (
                    <div
                      key={tc.id}
                      className="space-y-1 rounded-lg border border-zinc-200 p-2 dark:border-[#2A2A35]"
                    >
                      <p className="font-semibold">Case {i + 1}</p>
                      <p className="font-mono text-[11px]">Input: {tc.input_data}</p>
                      <p className="font-mono text-[11px]">Expected: {tc.expected_output}</p>
                    </div>
                  ))}
                </div>
              )}

              {consoleTab === "custom" && (
                <div className="space-y-2">
                  <p className="text-[11px] text-zinc-500">
                    Custom input runs in scratch mode and never modifies judged acceptance metrics.
                  </p>
                  <Textarea
                    rows={4}
                    value={customStdin}
                    onChange={(e) => setCustomStdin(e.target.value)}
                    placeholder="Enter stdin payload here..."
                    className="font-mono text-xs"
                  />
                </div>
              )}

              {consoleTab === "output" && (
                <div className="space-y-2">
                  {!latestResult ? (
                    <p className="text-zinc-500">
                      Click <strong>Run Code</strong> or <strong>Submit Solution</strong> to inspect
                      sandbox output and verdicts.
                    </p>
                  ) : (
                    <>
                      <div className="flex flex-wrap items-center gap-2">
                        <Badge
                          tone={latestResult.status === "accepted" ? "emerald" : "rose"}
                        >
                          {latestResult.status}
                        </Badge>
                        <span className="text-zinc-500">
                          {latestResult.summary_text}
                          {latestResult.runtime_ms !== null ? ` · ${latestResult.runtime_ms}ms` : ""}
                          {latestResult.memory_kb !== null ? ` · ${latestResult.memory_kb}KB` : ""}
                        </span>
                      </div>
                      {latestResult.compile_error && (
                        <pre className="rounded bg-rose-950/80 p-2 text-rose-200">
                          {latestResult.compile_error}
                        </pre>
                      )}
                      {latestResult.stderr_excerpt && (
                        <pre className="rounded bg-amber-950/80 p-2 text-amber-200">
                          {latestResult.stderr_excerpt}
                        </pre>
                      )}
                      {latestResult.stdout_excerpt && (
                        <pre className="rounded bg-zinc-900 p-2 text-zinc-100">
                          {latestResult.stdout_excerpt}
                        </pre>
                      )}
                    </>
                  )}
                </div>
              )}

              {consoleTab === "mentor" && (
                <div className="space-y-3">
                  <div className="flex flex-wrap items-center gap-2">
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={() => void handleRequestHint(true)}
                      disabled={busy}
                    >
                      <Sparkles className="h-3.5 w-3.5" /> AI Hint (Level {nextHintLevel}/5)
                    </Button>
                    <Button
                      size="sm"
                      variant="ghost"
                      onClick={() => void handleRequestHint(false)}
                      disabled={busy}
                    >
                      Offline Curated Hint
                    </Button>
                    <Button
                      size="sm"
                      variant="secondary"
                      onClick={() => void handleRequestReview("debug", true)}
                      disabled={busy}
                    >
                      <Bug className="h-3.5 w-3.5" /> AI Debugger
                    </Button>
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={() => void handleRequestReview("review", true)}
                      disabled={busy}
                    >
                      <Wrench className="h-3.5 w-3.5" /> AI Code Review
                    </Button>
                    <Button
                      size="sm"
                      variant="ghost"
                      onClick={() => void handleRequestReview("review", false)}
                      disabled={busy}
                    >
                      Offline AST Check
                    </Button>
                  </div>

                  {hintsHistory.length > 0 && (
                    <div className="space-y-1.5">
                      <p className="font-semibold text-zinc-700 dark:text-zinc-300">
                        Socratic Hint History
                      </p>
                      {hintsHistory.slice(0, 3).map((h) => (
                        <div
                          key={h.id}
                          className="rounded-lg border border-violet-500/30 bg-violet-500/5 p-2 text-[11px]"
                        >
                          <div className="mb-0.5 flex items-center gap-2">
                            <Badge tone="violet">Level {h.hint_level}</Badge>
                            <Badge tone="neutral">{h.generation_mode}</Badge>
                          </div>
                          <p className="whitespace-pre-wrap">{h.hint_text}</p>
                        </div>
                      ))}
                    </div>
                  )}

                  {reviewsHistory.length > 0 && (
                    <div className="space-y-2">
                      <p className="font-semibold text-zinc-700 dark:text-zinc-300">
                        Debugger &amp; Complexity Reviews
                      </p>
                      {reviewsHistory.slice(0, 2).map((r) => (
                        <div
                          key={r.id}
                          className="space-y-1.5 rounded-lg border border-zinc-200 p-2.5 text-[11px] dark:border-[#2A2A35]"
                        >
                          <div className="flex flex-wrap items-center gap-2">
                            <Badge tone="blue">{r.review_kind}</Badge>
                            <Badge tone="neutral">{r.generation_mode}</Badge>
                            {r.estimated_time_complexity && (
                              <Badge tone="amber">{r.estimated_time_complexity}</Badge>
                            )}
                          </div>
                          <p>{r.summary_md}</p>
                          {r.complexity_note && (
                            <p className="text-zinc-500">{r.complexity_note}</p>
                          )}
                          {r.issues.map((iss, idx) => (
                            <div
                              key={idx}
                              className="rounded bg-zinc-50 p-1.5 dark:bg-[#0D0D12]"
                            >
                              <strong>[{iss.severity}] {iss.title}:</strong> {iss.explanation}
                            </div>
                          ))}
                          {r.suggested_patch && (
                            <div className="space-y-1">
                              <p className="font-semibold text-amber-600 dark:text-amber-400">
                                Suggested Patch (Preview Only — Never Auto-Applied)
                              </p>
                              <pre className="overflow-x-auto rounded bg-zinc-900 p-2 text-zinc-100">
                                {r.suggested_patch}
                              </pre>
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </Card>
          </div>
        </div>
      )}

      {/* TAB 3: SUBMISSION HISTORY */}
      {tab === "submissions" && (
        <div className="space-y-2.5 text-xs">
          {submissions.length === 0 ? (
            <Card className="flex items-center gap-2 text-zinc-500">
              <AlertTriangle className="h-4 w-4 text-amber-500" />
              No run or judged submissions recorded yet. Open a problem in the Playground to begin.
            </Card>
          ) : (
            submissions.map((s) => (
              <Card
                key={s.id}
                className="flex flex-wrap items-center justify-between gap-2 p-3"
              >
                <div className="space-y-0.5">
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge tone={s.status === "accepted" ? "emerald" : "rose"}>{s.status}</Badge>
                    <Badge tone="blue">{s.submission_kind}</Badge>
                    <Badge tone="neutral">{s.language}</Badge>
                    <span className="text-zinc-400">
                      {s.created_at.slice(0, 16).replace("T", " ")}
                    </span>
                  </div>
                  <p className="text-zinc-700 dark:text-zinc-300">{s.summary_text}</p>
                </div>
                <div className="flex gap-2">
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => void openProblem(s.problem_id, s.language)}
                  >
                    Open Problem
                  </Button>
                  <Button
                    size="sm"
                    variant="ghost"
                    onClick={() => void handleDeleteSubmission(s.id)}
                    aria-label="Delete Submission"
                  >
                    <Trash2 className="h-3.5 w-3.5 text-rose-500" />
                  </Button>
                </div>
              </Card>
            ))
          )}
        </div>
      )}

      {tab === "sql" && <SqlPracticeTab />}
      {tab === "visualizer" && <AlgoVisualizer />}
      {tab === "placement" && <PlacementTracksTab />}
      {tab === "assessments" && <MockAssessmentsTab topics={topics} />}
      {tab === "analytics" && (
        <CodingAnalyticsTab onOpenProblem={(pid) => void openProblem(pid)} />
      )}
    </div>
  );
}
