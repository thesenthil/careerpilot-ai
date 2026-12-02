"use client";

import {
  Bookmark,
  Calendar,
  CheckCircle2,
  Clock,
  Download,
  ExternalLink,
  Flag,
  FolderKanban,
  Layers,
  ListChecks,
  Pause,
  Play,
  RefreshCw,
  SlidersHorizontal,
  Sparkles,
  Trash2,
} from "lucide-react";
import { useCallback, useEffect, useMemo, useState } from "react";
import { SkillTreeView, type SkillTreeNodeData } from "@/components/skills/skill-tree-view";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Textarea } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { ApiError } from "@/lib/api/client";
import { profilesApi } from "@/lib/api/profiles";
import {
  roadmapApi,
  type AdaptationRecommendation,
  type LearningResource,
  type LearningRoadmapDetail,
  type LearningRoadmapSummary,
  type LearningTask,
  type ProgressSummary,
  type ProjectRecommendation,
  type TaskStatus,
} from "@/lib/api/roadmap";
import { LEARNING_MODES, skillsApi, type LearningMode, type SkillGapReport } from "@/lib/api/skills";

type WorkspaceTab =
  | "timeline"
  | "weekly"
  | "checklist"
  | "tree"
  | "resources"
  | "projects"
  | "progress";

const DURATION_PRESETS = [7, 14, 30, 60, 90];
const FOCUS_TRACK_OPTIONS = [
  { value: "dsa", label: "DSA" },
  { value: "aptitude", label: "Aptitude" },
  { value: "core_cs", label: "DBMS / OS / CN" },
  { value: "project_explanation", label: "Project Explanation" },
  { value: "hr_interview", label: "HR & Behavioral" },
  { value: "portfolio", label: "Portfolio / Docker" },
];

export default function RoadmapPage() {
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [tab, setTab] = useState<WorkspaceTab>("timeline");

  const [gapReports, setGapReports] = useState<SkillGapReport[]>([]);
  const [roadmaps, setRoadmaps] = useState<LearningRoadmapSummary[]>([]);
  const [activeRoadmap, setActiveRoadmap] = useState<LearningRoadmapDetail | null>(null);
  const [adaptCheck, setAdaptCheck] = useState<AdaptationRecommendation | null>(null);
  const [progressSummary, setProgressSummary] = useState<ProgressSummary | null>(null);

  const [resources, setResources] = useState<LearningResource[]>([]);
  const [resSearch, setResSearch] = useState("");
  const [resAccessFilter, setResAccessFilter] = useState("");
  const [projects, setProjects] = useState<ProjectRecommendation[]>([]);

  // Generator fields
  const [targetRole, setTargetRole] = useState("Backend Software Engineer");
  const [learningMode, setLearningMode] = useState<LearningMode>("campus_placement");
  const [selectedProfileId, setSelectedProfileId] = useState("");
  const [selectedGapId, setSelectedGapId] = useState("");
  const [durationDays, setDurationDays] = useState(30);
  const [dailyMinutes, setDailyMinutes] = useState(90);
  const [weeklyDays, setWeeklyDays] = useState(5);
  const [preferredFormat, setPreferredFormat] = useState("balanced");
  const [focusTracks, setFocusTracks] = useState<string[]>(["dsa", "project_explanation"]);
  const [useAi, setUseAi] = useState(true);

  // Project recommendation fields
  const [projDiff, setProjDiff] = useState<"beginner" | "intermediate" | "advanced">("intermediate");
  const [projAudience, setProjAudience] = useState<
    "placement" | "final_year" | "open_source" | "resume_worthy"
  >("resume_worthy");

  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadRoadmapDetail = useCallback(async (id: string) => {
    const [detail, summary] = await Promise.all([roadmapApi.get(id), roadmapApi.progressSummary()]);
    setActiveRoadmap(detail);
    setProgressSummary(summary);
  }, []);

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const gapFromQuery = params.get("gapId") ?? "";

    async function init() {
      try {
        const [profs, gaps, rms, resList, projList, progSum] = await Promise.all([
          profilesApi.list(),
          skillsApi.listReports(),
          roadmapApi.list(),
          roadmapApi.listResources(),
          roadmapApi.listProjects(),
          roadmapApi.progressSummary(),
        ]);
        setGapReports(gaps);
        setRoadmaps(rms);
        setResources(resList);
        setProjects(projList);
        setProgressSummary(progSum);

        const primary = profs.find((p) => p.is_default) ?? profs[0];
        if (primary) setSelectedProfileId(primary.id);
        if (gapFromQuery) setSelectedGapId(gapFromQuery);
        else if (gaps[0]) setSelectedGapId(gaps[0].id);

        if (rms[0]) await loadRoadmapDetail(rms[0].id);
      } catch (err) {
        setError(err instanceof ApiError ? err.message : "Failed to load learning workspace.");
      } finally {
        setLoading(false);
      }
    }
    void init();
  }, [loadRoadmapDetail]);

  async function handleGenerateRoadmap(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    setMessage(null);
    try {
      const created = await roadmapApi.create({
        target_role: targetRole.trim() || "Backend Software Engineer",
        learning_mode: learningMode,
        profile_id: selectedProfileId || undefined,
        skill_gap_report_id: selectedGapId || undefined,
        duration_days: durationDays,
        daily_minutes: dailyMinutes,
        weekly_days: weeklyDays,
        preferred_format: preferredFormat,
        budget_preference: "free_only",
        focus_tracks: focusTracks,
        use_ai: useAi,
      });
      setRoadmaps(await roadmapApi.list());
      setActiveRoadmap(created);
      setMessage(`Generated "${created.title}" (${created.tasks.length} study tasks).`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not generate roadmap.");
    } finally {
      setBusy(false);
    }
  }

  async function handleUpdateTask(
    task: LearningTask,
    updates: {
      status?: TaskStatus;
      scheduled_date?: string;
      study_notes?: string;
      actual_minutes?: number;
      difficulty_feedback?: "" | "easy" | "balanced" | "challenging";
    }
  ) {
    if (!activeRoadmap) return;
    setBusy(true);
    setError(null);
    try {
      await roadmapApi.updateTask(activeRoadmap.id, task.id, updates);
      await loadRoadmapDetail(activeRoadmap.id);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not update task.");
    } finally {
      setBusy(false);
    }
  }

  async function handleRegenerate() {
    if (!activeRoadmap) return;
    setBusy(true);
    setError(null);
    try {
      const updated = await roadmapApi.regenerate(activeRoadmap.id, {
        daily_minutes: activeRoadmap.daily_minutes,
        weekly_days: activeRoadmap.weekly_days,
        change_reason: "User-requested plan refresh preserving completed work",
        use_ai: useAi,
      });
      setActiveRoadmap(updated);
      setMessage(`Regenerated roadmap v${updated.current_version_number}, preserving completed tasks.`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Regeneration failed.");
    } finally {
      setBusy(false);
    }
  }

  async function handleTogglePause() {
    if (!activeRoadmap) return;
    const nextStatus = activeRoadmap.status === "paused" ? "active" : "paused";
    const updated = await roadmapApi.update(activeRoadmap.id, { status: nextStatus });
    setActiveRoadmap(updated);
    setMessage(`Roadmap ${nextStatus}.`);
  }

  async function handleCheckAdaptation() {
    if (!activeRoadmap) return;
    setBusy(true);
    setError(null);
    try {
      const rec = await roadmapApi.checkAdaptation(activeRoadmap.id);
      setAdaptCheck(rec);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not check adaptive status.");
    } finally {
      setBusy(false);
    }
  }

  async function handleApproveAdaptation() {
    if (!activeRoadmap || !adaptCheck) return;
    setBusy(true);
    setError(null);
    try {
      const updated = await roadmapApi.applyAdaptation(activeRoadmap.id, {
        approved: true,
        daily_minutes: adaptCheck.suggested_daily_minutes,
        reason: "User-approved adaptive schedule refresh preserving completed tasks",
      });
      setActiveRoadmap(updated);
      setAdaptCheck(null);
      setRoadmaps(await roadmapApi.list());
      setProgressSummary(await roadmapApi.progressSummary());
      setMessage(
        `Applied approved adaptation (v${updated.current_version_number}), preserving ${adaptCheck.completed_tasks_preserved} completed task(s).`
      );
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to apply roadmap adaptation.");
    } finally {
      setBusy(false);
    }
  }

  async function handleExportMarkdown() {
    if (!activeRoadmap) return;
    setBusy(true);
    setError(null);
    try {
      const { blob, filename } = await roadmapApi.exportMarkdown(activeRoadmap.id);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      setMessage(`Exported portable Markdown plan (${filename}).`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not export Markdown plan.");
    } finally {
      setBusy(false);
    }
  }

  async function handleRecommendProject() {
    setBusy(true);
    setError(null);
    try {
      const rec = await roadmapApi.recommendProject({
        target_role: activeRoadmap?.target_role ?? targetRole,
        difficulty: projDiff,
        audience_tag: projAudience,
        skill_gap_report_id: selectedGapId || undefined,
        roadmap_id: activeRoadmap?.id,
        available_hours: 16,
        use_ai: useAi,
      });
      setProjects((prev) => [rec, ...prev]);
      setMessage(`Generated original project idea: "${rec.title}".`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to recommend project.");
    } finally {
      setBusy(false);
    }
  }

  async function handleAddProjectToRoadmap(projId: string) {
    if (!activeRoadmap) {
      setError("Generate or select a Roadmap first to attach project milestones.");
      return;
    }
    setBusy(true);
    try {
      await roadmapApi.addProjectToRoadmap(projId, activeRoadmap.id);
      setProjects(await roadmapApi.listProjects());
      await loadRoadmapDetail(activeRoadmap.id);
      setMessage("Project milestones added as tasks to your active roadmap.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to add project to roadmap.");
    } finally {
      setBusy(false);
    }
  }

  const filteredResources = useMemo(() => {
    return resources.filter((r) => {
      if (resAccessFilter && r.access_model !== resAccessFilter) return false;
      if (resSearch.trim()) {
        const hay = `${r.title} ${r.provider_name} ${r.skill_tags.join(" ")}`.toLowerCase();
        if (!hay.includes(resSearch.trim().toLowerCase())) return false;
      }
      return true;
    });
  }, [resources, resSearch, resAccessFilter]);

  const weeklyGroups = useMemo(() => {
    if (!activeRoadmap) return [];
    const map = new Map<number, LearningTask[]>();
    for (const t of activeRoadmap.tasks) {
      const arr = map.get(t.week_number) ?? [];
      arr.push(t);
      map.set(t.week_number, arr);
    }
    return Array.from(map.entries()).sort((a, b) => a[0] - b[0]);
  }, [activeRoadmap]);

  const treeNodes: SkillTreeNodeData[] = useMemo(() => {
    if (!activeRoadmap) return [];
    const bySkill = new Map<string, LearningTask[]>();
    for (const t of activeRoadmap.tasks) {
      const arr = bySkill.get(t.skill_slug) ?? [];
      arr.push(t);
      bySkill.set(t.skill_slug, arr);
    }
    return Array.from(bySkill.entries()).map(([slug, tasks]) => {
      const allDone = tasks.every((t) => t.status === "completed");
      const anyActive = tasks.some((t) => t.status === "in_progress" || t.status === "completed");
      const state: SkillTreeNodeData["state"] = allDone
        ? "completed"
        : anyActive
          ? "in_progress"
          : "planned";
      const totalMins = tasks.reduce((s, t) => s + t.estimated_minutes, 0);
      return {
        slug,
        label: slug.replaceAll("-", " ").toUpperCase(),
        category: "roadmap_skill",
        state,
        prerequisites: [],
        estimatedHours: Math.max(1, Math.round(totalMins / 60)),
        detail: `${tasks.filter((t) => t.status === "completed").length}/${tasks.length} study tasks completed.`,
      };
    });
  }, [activeRoadmap]);

  const stats = useMemo(() => {
    if (!activeRoadmap) return { completed: 0, total: 0, pct: 0, loggedMins: 0 };
    const completed = activeRoadmap.tasks.filter((t) => t.status === "completed").length;
    const total = activeRoadmap.tasks.length;
    const loggedMins = activeRoadmap.tasks.reduce((acc, t) => acc + t.actual_minutes, 0);
    return {
      completed,
      total,
      pct: total > 0 ? Math.round((completed / total) * 100) : 0,
      loggedMins,
    };
  }, [activeRoadmap]);

  if (loading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-28 w-full" />
        <Skeleton className="h-96 w-full" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-semibold tracking-tight">Interactive Learning Workspace</h1>
            <Badge tone="violet">Phase 4 · Adaptive Roadmap, Resources &amp; Projects</Badge>
          </div>
          <p className="mt-1 text-sm text-zinc-600 dark:text-zinc-400">
            Prerequisite-ordered study plans fitted cleanly inside your schedule — supported by verified
            free resources and scoped portfolio projects.
          </p>
        </div>
      </div>

      {error && <Alert variant="error" title="Roadmap Notice" message={error} />}
      {message && <Alert variant="success" title="Learning Workspace" message={message} />}

      {/* Generator Card */}
      <Card className="cp-glass space-y-4">
        <CardHeader className="p-0">
          <CardTitle>Generate Personalized Study Roadmap</CardTitle>
          <CardDescription>
            Supports 7/14/30/60/90 or custom day timelines across college, placement &amp; transition modes.
          </CardDescription>
        </CardHeader>

        <form onSubmit={(e) => void handleGenerateRoadmap(e)} className="space-y-3">
          <div className="grid gap-3 md:grid-cols-4">
            <Input
              value={targetRole}
              onChange={(e) => setTargetRole(e.target.value)}
              placeholder="Target Role"
            />
            <select
              value={learningMode}
              onChange={(e) => setLearningMode(e.target.value as LearningMode)}
              aria-label="Learning Mode"
              className="rounded-lg border border-zinc-200 bg-white px-3 py-2 text-xs dark:border-[#2A2A35] dark:bg-[#111116]"
            >
              {LEARNING_MODES.map((m) => (
                <option key={m.value} value={m.value}>
                  Mode: {m.label}
                </option>
              ))}
            </select>
            <select
              value={selectedGapId}
              onChange={(e) => setSelectedGapId(e.target.value)}
              aria-label="Linked Skill Gap Report"
              className="rounded-lg border border-zinc-200 bg-white px-3 py-2 text-xs dark:border-[#2A2A35] dark:bg-[#111116]"
            >
              <option value="">Role Benchmark Only</option>
              {gapReports.map((g) => (
                <option key={g.id} value={g.id}>
                  Gap Report: {g.target_role} ({g.readiness_score}/100)
                </option>
              ))}
            </select>
            <select
              value={preferredFormat}
              onChange={(e) => setPreferredFormat(e.target.value)}
              aria-label="Study Format"
              className="rounded-lg border border-zinc-200 bg-white px-3 py-2 text-xs dark:border-[#2A2A35] dark:bg-[#111116]"
            >
              <option value="balanced">Format: Balanced Study + Labs</option>
              <option value="hands_on">Format: Hands-On Practice</option>
              <option value="reading">Format: Official Docs Focus</option>
            </select>
          </div>

          <div className="flex flex-wrap items-center gap-3 text-xs">
            <span className="font-medium text-zinc-500">Duration:</span>
            {DURATION_PRESETS.map((d) => (
              <button
                key={d}
                type="button"
                onClick={() => setDurationDays(d)}
                className={`rounded-full px-3 py-1 ${
                  durationDays === d
                    ? "bg-violet-600 text-white"
                    : "border border-zinc-200 dark:border-[#2A2A35]"
                }`}
              >
                {d}d
              </button>
            ))}
            <Input
              type="number"
              min={5}
              max={365}
              value={durationDays}
              onChange={(e) => setDurationDays(Number(e.target.value) || 30)}
              className="w-20 text-xs"
              aria-label="Custom Duration Days"
            />
            <span className="text-zinc-500">Mins/day:</span>
            <Input
              type="number"
              min={15}
              max={480}
              value={dailyMinutes}
              onChange={(e) => setDailyMinutes(Number(e.target.value) || 60)}
              className="w-20 text-xs"
            />
            <span className="text-zinc-500">Days/wk:</span>
            <Input
              type="number"
              min={1}
              max={7}
              value={weeklyDays}
              onChange={(e) => setWeeklyDays(Number(e.target.value) || 5)}
              className="w-16 text-xs"
            />
          </div>

          <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
            <div className="flex flex-wrap gap-2">
              {FOCUS_TRACK_OPTIONS.map((ft) => {
                const active = focusTracks.includes(ft.value);
                return (
                  <button
                    key={ft.value}
                    type="button"
                    onClick={() =>
                      setFocusTracks((prev) =>
                        prev.includes(ft.value)
                          ? prev.filter((x) => x !== ft.value)
                          : [...prev, ft.value]
                      )
                    }
                    className={`rounded-lg border px-2.5 py-1 ${
                      active
                        ? "border-violet-500 bg-violet-500/15 font-medium"
                        : "border-zinc-200 dark:border-[#2A2A35]"
                    }`}
                  >
                    {ft.label}
                  </button>
                );
              })}
            </div>
            <div className="flex items-center gap-3">
              <label className="inline-flex items-center gap-1.5">
                <input
                  type="checkbox"
                  checked={useAi}
                  onChange={(e) => setUseAi(e.target.checked)}
                  className="accent-violet-600"
                />
                Gemini AI Polish
              </label>
              <Button type="submit" disabled={busy}>
                <Sparkles className="h-4 w-4" /> Build Roadmap
              </Button>
            </div>
          </div>
        </form>
      </Card>

      {roadmaps.length > 0 && (
        <div className="flex flex-wrap gap-2 text-xs">
          {roadmaps.map((rm) => (
            <div
              key={rm.id}
              className={`inline-flex items-center gap-2 rounded-lg border px-2.5 py-1 ${
                activeRoadmap?.id === rm.id
                  ? "border-violet-500 bg-violet-500/10"
                  : "border-zinc-200 dark:border-[#2A2A35]"
              }`}
            >
              <button
                type="button"
                onClick={() => void loadRoadmapDetail(rm.id)}
                className="font-medium"
              >
                {rm.title} (v{rm.current_version_number})
              </button>
              <button
                type="button"
                onClick={() =>
                  void roadmapApi.remove(rm.id).then(async () => {
                    const next = await roadmapApi.list();
                    setRoadmaps(next);
                    if (next[0]) await loadRoadmapDetail(next[0].id);
                    else setActiveRoadmap(null);
                  })
                }
                aria-label={`Delete roadmap ${rm.title}`}
                className="text-rose-500"
              >
                <Trash2 className="h-3 w-3" />
              </button>
            </div>
          ))}
        </div>
      )}

      {/* Workspace Navigation Tabs */}
      <div className="flex flex-wrap gap-1.5 border-b border-zinc-200 pb-2 text-xs dark:border-[#2A2A35]">
        {(
          [
            ["timeline", "Timeline", Layers],
            ["weekly", "Weekly & Calendar", Calendar],
            ["checklist", "Checklist & Notes", ListChecks],
            ["tree", "Skill Tree", Sparkles],
            ["resources", `Free Resources (${resources.length})`, Bookmark],
            ["projects", `Project Ideas (${projects.length})`, FolderKanban],
            ["progress", "Progress & Versions", Clock],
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

      {/* Tab Content */}
      {tab === "timeline" && activeRoadmap && (
        <div className="space-y-4">
          <Card className="cp-glass space-y-2 text-xs">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <h2 className="text-base font-semibold">{activeRoadmap.title}</h2>
                <Badge tone={activeRoadmap.status === "paused" ? "amber" : "emerald"}>
                  {activeRoadmap.status}
                </Badge>
                <Badge tone="blue">v{activeRoadmap.current_version_number}</Badge>
              </div>
              <div className="flex flex-wrap gap-2">
                <Button size="sm" variant="outline" onClick={() => void handleTogglePause()}>
                  {activeRoadmap.status === "paused" ? (
                    <>
                      <Play className="h-3.5 w-3.5" /> Resume
                    </>
                  ) : (
                    <>
                      <Pause className="h-3.5 w-3.5" /> Pause
                    </>
                  )}
                </Button>
                <Button size="sm" variant="secondary" onClick={() => void handleRegenerate()} disabled={busy}>
                  <RefreshCw className="h-3.5 w-3.5" /> Regenerate
                </Button>
                <Button size="sm" variant="secondary" onClick={() => void handleCheckAdaptation()} disabled={busy}>
                  <SlidersHorizontal className="h-3.5 w-3.5" /> Check Adaptive Updates
                </Button>
                <Button size="sm" variant="outline" onClick={() => void handleExportMarkdown()} disabled={busy}>
                  <Download className="h-3.5 w-3.5" /> Export Plan (.md)
                </Button>
              </div>
            </div>
            <p className="text-zinc-700 dark:text-zinc-300">{activeRoadmap.schedule_fit_summary}</p>
            <p className="text-[11px] text-amber-600 dark:text-amber-400">
              {activeRoadmap.progress_disclaimer}
            </p>
          </Card>

          {adaptCheck && (
            <Card className="border-violet-500/40 bg-violet-500/5 space-y-2 text-xs">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <CardTitle className="text-sm">Adaptive Schedule Recommendation</CardTitle>
                  <Badge tone={adaptCheck.needs_adaptation ? "amber" : "emerald"}>
                    {adaptCheck.needs_adaptation ? "Adjustment Suggested" : "On Track"}
                  </Badge>
                </div>
                <div className="flex gap-2">
                  <Button size="sm" onClick={() => void handleApproveAdaptation()} disabled={busy}>
                    Approve &amp; Apply Adaptation
                  </Button>
                  <Button size="sm" variant="ghost" onClick={() => setAdaptCheck(null)}>
                    Dismiss
                  </Button>
                </div>
              </div>
              <p className="text-zinc-600 dark:text-zinc-400">
                Completed tasks preserved: <strong>{adaptCheck.completed_tasks_preserved}</strong> ·
                Overdue/Skipped: <strong>{adaptCheck.missed_or_overdue_tasks}</strong> · Challenging:{" "}
                <strong>{adaptCheck.challenging_tasks}</strong> · Suggested pace:{" "}
                <strong>{adaptCheck.suggested_daily_minutes} mins/day</strong>
              </p>
              <div className="grid gap-2 md:grid-cols-2">
                <div>
                  <p className="font-semibold text-zinc-500">Detected Signals:</p>
                  <ul className="space-y-0.5">
                    {adaptCheck.reasons.map((r, i) => (
                      <li key={i}>• {r}</li>
                    ))}
                  </ul>
                </div>
                <div>
                  <p className="font-semibold text-zinc-500">Proposed Changes (Approval Required):</p>
                  <ul className="space-y-0.5">
                    {adaptCheck.proposed_changes.map((c, i) => (
                      <li key={i}>• {c}</li>
                    ))}
                  </ul>
                </div>
              </div>
            </Card>
          )}

          <div className="space-y-3">
            {activeRoadmap.milestones.map((ms) => (
              <Card key={ms.id} className="space-y-2 text-xs">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <p className="text-sm font-semibold">{ms.title}</p>
                  <Badge tone="violet">
                    Week {ms.week_number} · ~{ms.estimated_hours}h
                  </Badge>
                </div>
                <p className="text-zinc-600 dark:text-zinc-400">{ms.objective}</p>
                {ms.prerequisite_skills.length > 0 && (
                  <p className="text-[11px] text-zinc-500">
                    Prerequisites: {ms.prerequisite_skills.join(", ")}
                  </p>
                )}
              </Card>
            ))}
          </div>
        </div>
      )}

      {tab === "weekly" && activeRoadmap && (
        <div className="space-y-4">
          {weeklyGroups.map(([week, wTasks]) => (
            <Card key={week} className="space-y-2.5 text-xs">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-semibold">Week {week} Schedule</h3>
                <Badge tone="blue">{wTasks.length} tasks</Badge>
              </div>
              <div className="grid gap-2 md:grid-cols-2">
                {wTasks.map((t) => (
                  <div
                    key={t.id}
                    className="rounded-lg border border-zinc-200 p-2.5 dark:border-[#2A2A35]"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-semibold">{t.title}</span>
                      <Badge tone={t.status === "completed" ? "emerald" : "neutral"}>
                        {t.scheduled_date}
                      </Badge>
                    </div>
                    <p className="mt-1 text-[11px] text-zinc-500">
                      {t.task_type} · {t.estimated_minutes}m · {t.status.replaceAll("_", " ")}
                    </p>
                  </div>
                ))}
              </div>
            </Card>
          ))}
        </div>
      )}

      {tab === "checklist" && activeRoadmap && (
        <div className="space-y-3">
          {activeRoadmap.tasks.map((task) => (
            <Card key={task.id} className="space-y-2.5 text-xs">
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div>
                  <p className="text-sm font-semibold">{task.title}</p>
                  <p className="text-[11px] text-zinc-500">
                    {task.scheduled_date} · {task.estimated_minutes}m planned · Logged{" "}
                    {task.actual_minutes}m
                  </p>
                  <p className="mt-1 text-zinc-600 dark:text-zinc-400">{task.description}</p>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <select
                    value={task.status}
                    onChange={(e) =>
                      void handleUpdateTask(task, { status: e.target.value as TaskStatus })
                    }
                    aria-label={`Status for ${task.title}`}
                    className="rounded-lg border border-zinc-200 bg-white px-2.5 py-1 text-xs dark:border-[#2A2A35] dark:bg-[#111116]"
                  >
                    <option value="not_started">Not Started</option>
                    <option value="in_progress">In Progress</option>
                    <option value="completed">Completed</option>
                    <option value="needs_revision">Needs Revision</option>
                    <option value="skipped">Skipped</option>
                  </select>
                  <select
                    value={task.difficulty_feedback}
                    onChange={(e) =>
                      void handleUpdateTask(task, {
                        difficulty_feedback: e.target.value as
                          | ""
                          | "easy"
                          | "balanced"
                          | "challenging",
                      })
                    }
                    aria-label={`Difficulty for ${task.title}`}
                    className="rounded-lg border border-zinc-200 bg-white px-2 py-1 text-xs dark:border-[#2A2A35] dark:bg-[#111116]"
                  >
                    <option value="">Difficulty: unset</option>
                    <option value="easy">Easy</option>
                    <option value="balanced">Balanced</option>
                    <option value="challenging">Challenging</option>
                  </select>
                </div>
              </div>

              {task.resources_json.length > 0 && (
                <div className="flex flex-wrap gap-2 text-[11px]">
                  {task.resources_json.map((r, i) => (
                    <a
                      key={i}
                      href={r.url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 rounded-md border border-blue-500/30 bg-blue-500/10 px-2 py-0.5 text-blue-600 underline dark:text-blue-400"
                    >
                      {r.title} <ExternalLink className="h-3 w-3" />
                    </a>
                  ))}
                </div>
              )}

              <div className="flex flex-wrap items-center gap-2">
                <Textarea
                  rows={1}
                  placeholder="Study notes / takeaways..."
                  defaultValue={task.study_notes}
                  onBlur={(e) => {
                    if (e.target.value !== task.study_notes) {
                      void handleUpdateTask(task, { study_notes: e.target.value });
                    }
                  }}
                  className="flex-1 text-xs"
                />
              </div>
            </Card>
          ))}
        </div>
      )}

      {tab === "tree" && <SkillTreeView nodes={treeNodes} />}

      {tab === "resources" && (
        <div className="space-y-4">
          <div className="flex flex-wrap gap-2">
            <Input
              value={resSearch}
              onChange={(e) => setResSearch(e.target.value)}
              placeholder="Search Python, React, NPTEL, Docker..."
              className="max-w-xs text-xs"
            />
            <select
              value={resAccessFilter}
              onChange={(e) => setResAccessFilter(e.target.value)}
              className="rounded-lg border border-zinc-200 bg-white px-3 py-2 text-xs dark:border-[#2A2A35] dark:bg-[#111116]"
            >
              <option value="">All Free &amp; Audit Models</option>
              <option value="fully_free">100% Free Resources Only</option>
              <option value="free_audit_paid_cert">Free Learning / Optional Paid Cert</option>
            </select>
          </div>

          <div className="grid gap-3 md:grid-cols-2">
            {filteredResources.map((r) => (
              <Card key={r.id} className="space-y-2 text-xs">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <a
                      href={r.url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 text-sm font-semibold text-violet-600 hover:underline dark:text-violet-400"
                    >
                      {r.title} <ExternalLink className="h-3.5 w-3.5" />
                    </a>
                    <p className="text-[11px] text-zinc-500">
                      {r.source_attribution} · Verified {r.last_verified_date}
                    </p>
                  </div>
                  <Badge tone={r.access_model === "fully_free" ? "emerald" : "blue"}>
                    {r.access_model === "fully_free" ? "100% Free" : "Free Audit"}
                  </Badge>
                </div>
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap gap-1">
                    {r.skill_tags.map((t) => (
                      <Badge key={t} tone="neutral">
                        {t}
                      </Badge>
                    ))}
                  </div>
                  <div className="flex gap-1.5">
                    <Button
                      size="sm"
                      variant={r.bookmarked ? "primary" : "outline"}
                      onClick={() =>
                        void roadmapApi
                          .bookmarkResource(r.id, {
                            bookmarked: !r.bookmarked,
                            is_completed: r.completed,
                          })
                          .then(async () => setResources(await roadmapApi.listResources()))
                      }
                    >
                      <Bookmark className="h-3 w-3" /> {r.bookmarked ? "Saved" : "Save"}
                    </Button>
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={() =>
                        void roadmapApi
                          .bookmarkResource(r.id, {
                            bookmarked: true,
                            is_completed: !r.completed,
                          })
                          .then(async () => setResources(await roadmapApi.listResources()))
                      }
                    >
                      <CheckCircle2 className="h-3 w-3" /> {r.completed ? "Done" : "Mark Done"}
                    </Button>
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={() =>
                        void roadmapApi
                          .reportBrokenResource(r.id)
                          .then(async () => setResources(await roadmapApi.listResources()))
                      }
                      aria-label={`Report broken link for ${r.title}`}
                    >
                      <Flag className="h-3 w-3" />
                    </Button>
                  </div>
                </div>
              </Card>
            ))}
          </div>
        </div>
      )}

      {tab === "projects" && (
        <div className="space-y-4">
          <Card className="cp-glass flex flex-wrap items-center gap-3 text-xs">
            <select
              value={projDiff}
              onChange={(e) =>
                setProjDiff(e.target.value as "beginner" | "intermediate" | "advanced")
              }
              className="rounded-lg border border-zinc-200 bg-white px-3 py-2 text-xs dark:border-[#2A2A35] dark:bg-[#111116]"
            >
              <option value="beginner">Beginner Project</option>
              <option value="intermediate">Intermediate Project</option>
              <option value="advanced">Advanced Project</option>
            </select>
            <select
              value={projAudience}
              onChange={(e) =>
                setProjAudience(
                  e.target.value as "placement" | "final_year" | "open_source" | "resume_worthy"
                )
              }
              className="rounded-lg border border-zinc-200 bg-white px-3 py-2 text-xs dark:border-[#2A2A35] dark:bg-[#111116]"
            >
              <option value="resume_worthy">Resume-Worthy</option>
              <option value="placement">Campus Placement</option>
              <option value="final_year">Final-Year Capstone</option>
              <option value="open_source">Open Source Prep</option>
            </select>
            <Button size="sm" onClick={() => void handleRecommendProject()} disabled={busy}>
              <Sparkles className="h-3.5 w-3.5" /> Generate Original Project Brief
            </Button>
          </Card>

          <div className="grid gap-4 md:grid-cols-2">
            {projects.map((p) => (
              <Card key={p.id} className="space-y-2.5 text-xs">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div>
                    <h3 className="text-sm font-semibold">{p.title}</h3>
                    <p className="text-[11px] text-zinc-500">
                      {p.difficulty} · {p.audience_tag.replaceAll("_", " ")} · ~{p.estimated_hours}h
                    </p>
                  </div>
                  <Button
                    size="sm"
                    variant={p.added_to_roadmap ? "secondary" : "primary"}
                    disabled={busy || p.added_to_roadmap}
                    onClick={() => void handleAddProjectToRoadmap(p.id)}
                  >
                    {p.added_to_roadmap ? "Added to Roadmap" : "Add Milestones to Roadmap"}
                  </Button>
                </div>
                <p className="text-zinc-700 dark:text-zinc-300">{p.problem_statement}</p>
                <div className="flex flex-wrap gap-1">
                  {p.tech_stack.map((st) => (
                    <Badge key={st} tone="violet">
                      {st}
                    </Badge>
                  ))}
                </div>
                <div>
                  <p className="font-semibold text-zinc-500">Implementation Milestones:</p>
                  <ul className="space-y-0.5">
                    {p.milestones.map((m, i) => (
                      <li key={i}>• {m}</li>
                    ))}
                  </ul>
                </div>
              </Card>
            ))}
          </div>
        </div>
      )}

      {tab === "progress" && activeRoadmap && (
        <div className="grid gap-4 md:grid-cols-2">
          <Card className="space-y-2 text-xs">
            <CardTitle>Study Completion Summary</CardTitle>
            <p className="text-2xl font-bold text-violet-600 dark:text-violet-400">
              {stats.pct}% ({stats.completed}/{stats.total} tasks)
            </p>
            <p className="text-zinc-500">
              Active Roadmap Logged Minutes: {stats.loggedMins}m
              {progressSummary &&
                ` · All Roadmaps: ${progressSummary.completed_tasks}/${progressSummary.total_tasks} tasks (${progressSummary.total_logged_minutes}m)`}
            </p>
            <p className="text-[11px] text-amber-600 dark:text-amber-400">
              {activeRoadmap.progress_disclaimer}
            </p>
          </Card>

          <Card className="space-y-2 text-xs">
            <CardTitle>Roadmap Version History</CardTitle>
            {activeRoadmap.versions.map((v) => (
              <div
                key={v.id}
                className="flex items-center justify-between rounded-lg border border-zinc-200 px-3 py-1.5 dark:border-[#2A2A35]"
              >
                <span>
                  <strong>v{v.version_number}</strong> — {v.change_reason}
                </span>
                <span className="text-zinc-400">{v.created_at.slice(0, 10)}</span>
              </div>
            ))}
          </Card>

          {progressSummary && progressSummary.recent_events.length > 0 && (
            <Card className="space-y-2 text-xs md:col-span-2">
              <CardTitle>Recent Learning Activity Log</CardTitle>
              <div className="grid gap-1.5 md:grid-cols-2">
                {progressSummary.recent_events.slice(0, 8).map((ev) => (
                  <div
                    key={ev.id}
                    className="flex items-center justify-between rounded-lg border border-zinc-200 px-3 py-1.5 dark:border-[#2A2A35]"
                  >
                    <span>
                      <strong className="uppercase">{ev.event_type.replaceAll("_", " ")}</strong>
                      {ev.minutes_logged > 0 ? ` · ${ev.minutes_logged}m` : ""}
                    </span>
                    <span className="text-zinc-400">{ev.created_at.slice(0, 16).replace("T", " ")}</span>
                  </div>
                ))}
              </div>
            </Card>
          )}
        </div>
      )}
    </div>
  );
}
