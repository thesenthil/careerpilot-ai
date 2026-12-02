"use client";

import {
  ArrowRight,
  Compass,
  FolderGit2,
  Sparkles,
  Trash2,
} from "lucide-react";
import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { SkillRadarBreakdownChart } from "@/components/charts/skill-charts";
import { SkillTreeView, type SkillTreeNodeData } from "@/components/skills/skill-tree-view";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { ApiError } from "@/lib/api/client";
import { jobsApi, type JobPostingSummary } from "@/lib/api/jobs";
import { profilesApi } from "@/lib/api/profiles";
import { resumesApi, type ResumeSummary } from "@/lib/api/resumes";
import {
  LEARNING_MODES,
  skillsApi,
  type EvidenceStatus,
  type LearningMode,
  type SkillGapReport,
  type TaxonomyCatalog,
} from "@/lib/api/skills";
import type { ProfileSummary } from "@/lib/api/types";

const STATUS_META: Record<
  EvidenceStatus,
  { label: string; tone: "emerald" | "violet" | "blue" | "amber" | "neutral" }
> = {
  evidence_supported: { label: "Evidence Supported", tone: "emerald" },
  self_reported: { label: "Self-Reported", tone: "violet" },
  partially_matched: { label: "Partial / Transferable", tone: "blue" },
  missing: { label: "Missing Gap", tone: "amber" },
  unknown: { label: "Insufficient Evidence", tone: "neutral" },
};

export default function SkillsPage() {
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);

  const [taxonomy, setTaxonomy] = useState<TaxonomyCatalog | null>(null);
  const [profiles, setProfiles] = useState<ProfileSummary[]>([]);
  const [resumes, setResumes] = useState<ResumeSummary[]>([]);
  const [jobs, setJobs] = useState<JobPostingSummary[]>([]);
  const [reports, setReports] = useState<SkillGapReport[]>([]);
  const [activeReport, setActiveReport] = useState<SkillGapReport | null>(null);

  const [targetRole, setTargetRole] = useState("Backend Software Engineer");
  const [careerGoal, setCareerGoal] = useState("");
  const [learningMode, setLearningMode] = useState<LearningMode>("college_student");
  const [selectedProfileId, setSelectedProfileId] = useState("");
  const [selectedResumeId, setSelectedResumeId] = useState("");
  const [selectedJobIds, setSelectedJobIds] = useState<string[]>([]);
  const [customSkillsInput, setCustomSkillsInput] = useState("");
  const [weeklyHours, setWeeklyHours] = useState(10);
  const [useAi, setUseAi] = useState(true);

  const [activeTab, setActiveTab] = useState<"matrix" | "tree">("matrix");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function init() {
      try {
        const [tax, profs, resList, jobList, repList] = await Promise.all([
          skillsApi.taxonomy(),
          profilesApi.list(),
          resumesApi.list(),
          jobsApi.list(),
          skillsApi.listReports(),
        ]);
        setTaxonomy(tax);
        setProfiles(profs);
        setResumes(resList);
        setJobs(jobList);
        setReports(repList);
        setActiveReport(repList[0] ?? null);
        const primary = profs.find((p) => p.is_default) ?? profs[0];
        if (primary) setSelectedProfileId(primary.id);
        if (resList[0]) setSelectedResumeId(resList[0].id);
      } catch (err) {
        setError(err instanceof ApiError ? err.message : "Failed to load Skill Gap Analyzer.");
      } finally {
        setLoading(false);
      }
    }
    void init();
  }, []);

  async function handleAnalyze(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    setMessage(null);
    try {
      const customList = customSkillsInput
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean);
      const rep = await skillsApi.analyze({
        target_role: targetRole.trim() || "Backend Software Engineer",
        career_goal_label: careerGoal.trim() || undefined,
        learning_mode: learningMode,
        profile_id: selectedProfileId || undefined,
        resume_id: selectedResumeId || undefined,
        job_posting_ids: selectedJobIds,
        custom_target_skills: customList,
        available_weekly_hours: weeklyHours,
        use_ai: useAi,
      });
      setReports((prev) => [rep, ...prev]);
      setActiveReport(rep);
      setMessage(
        `Analyzed ${rep.items.length} competencies (Coverage ${rep.coverage_pct}%, Estimate ${rep.readiness_score}/100).`
      );
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Skill gap analysis failed.");
    } finally {
      setBusy(false);
    }
  }

  async function handleDeleteReport(id: string) {
    setBusy(true);
    try {
      await skillsApi.removeReport(id);
      const next = reports.filter((r) => r.id !== id);
      setReports(next);
      if (activeReport?.id === id) setActiveReport(next[0] ?? null);
    } finally {
      setBusy(false);
    }
  }

  const radarData = useMemo(() => {
    if (!activeReport) return [];
    const buckets: Record<string, { earned: number; max: number }> = {};
    const scoreByStatus: Record<EvidenceStatus, number> = {
      evidence_supported: 100,
      self_reported: 65,
      partially_matched: 45,
      unknown: 15,
      missing: 0,
    };
    for (const item of activeReport.items) {
      const cat = item.category.replaceAll("_", " ");
      const cur = buckets[cat] ?? { earned: 0, max: 0 };
      cur.earned += scoreByStatus[item.evidence_status] ?? 0;
      cur.max += 100;
      buckets[cat] = cur;
    }
    return Object.entries(buckets).map(([category, v]) => ({
      category,
      score: Math.round((v.earned / v.max) * 100),
    }));
  }, [activeReport]);

  const treeNodes: SkillTreeNodeData[] = useMemo(() => {
    if (!activeReport) return [];
    return activeReport.items.map((item) => {
      let state: SkillTreeNodeData["state"] = "planned";
      if (item.evidence_status === "evidence_supported") state = "completed";
      else if (
        item.evidence_status === "self_reported" ||
        item.evidence_status === "partially_matched"
      )
        state = "in_progress";
      else if (item.importance === "preferred") state = "optional";
      return {
        slug: item.canonical_slug,
        label: item.skill_name,
        category: item.category,
        state,
        prerequisites: item.prerequisites_json,
        estimatedHours: item.estimated_hours,
        detail: item.rationale,
      };
    });
  }, [activeReport]);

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
            <h1 className="text-2xl font-semibold tracking-tight">AI Skill Gap Analyzer</h1>
            <Badge tone="violet">Phase 4 · Multi-Source Evidence</Badge>
          </div>
          <p className="mt-1 text-sm text-zinc-600 dark:text-zinc-400">
            Combines Master Profile, Resume, GitHub repos, ATS signals, and target JDs into a
            transparent prerequisite-aware readiness breakdown.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link href="/github">
            <Button size="sm" variant="outline">
              <FolderGit2 className="h-4 w-4" /> GitHub Analyzer
            </Button>
          </Link>
          <Link href={activeReport ? `/roadmap?gapId=${activeReport.id}` : "/roadmap"}>
            <Button size="sm">
              Generate Learning Roadmap <ArrowRight className="h-4 w-4" />
            </Button>
          </Link>
        </div>
      </div>

      {error && <Alert variant="error" title="Skill Gap Notice" message={error} />}
      {message && <Alert variant="success" title="Skill Gap Analysis" message={message} />}

      {/* Configuration Card */}
      <Card className="cp-glass space-y-4">
        <CardHeader className="p-0">
          <CardTitle>Analyze Gaps Against Roles &amp; Target Job Descriptions</CardTitle>
          <CardDescription>
            Keywords alone do not guarantee proficiency — gaps distinguish artifact-verified skills,
            self-reported skills, transferable foundations, and missing skills.
          </CardDescription>
        </CardHeader>

        <form onSubmit={(e) => void handleAnalyze(e)} className="space-y-3">
          <div className="grid gap-3 md:grid-cols-3">
            <div>
              <label className="mb-1 block text-xs font-medium text-zinc-500">Target Role</label>
              <Input
                value={targetRole}
                onChange={(e) => setTargetRole(e.target.value)}
                list="role-presets"
                placeholder="e.g. Backend Software Engineer"
              />
              <datalist id="role-presets">
                {taxonomy?.role_presets.map((r) => (
                  <option key={r} value={r} />
                ))}
              </datalist>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-zinc-500">
                Career Goal Label (Optional)
              </label>
              <Input
                value={careerGoal}
                onChange={(e) => setCareerGoal(e.target.value)}
                placeholder="e.g. Product Placement Drive 2027"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-zinc-500">
                Custom Target Skills (Comma-Separated)
              </label>
              <Input
                value={customSkillsInput}
                onChange={(e) => setCustomSkillsInput(e.target.value)}
                placeholder="e.g. Kubernetes, GraphQL, System Design"
              />
            </div>
          </div>

          <div className="grid gap-2 sm:grid-cols-3 lg:grid-cols-6">
            {LEARNING_MODES.map((m) => (
              <button
                key={m.value}
                type="button"
                onClick={() => setLearningMode(m.value)}
                className={`rounded-xl border p-2.5 text-left text-xs transition ${
                  learningMode === m.value
                    ? "border-violet-500 bg-violet-500/10 ring-1 ring-violet-500/30"
                    : "border-zinc-200 dark:border-[#2A2A35]"
                }`}
              >
                <p className="font-semibold">{m.label}</p>
                <p className="mt-0.5 text-[10px] text-zinc-500">{m.hint}</p>
              </button>
            ))}
          </div>

          <div className="grid gap-3 md:grid-cols-4">
            <select
              value={selectedProfileId}
              onChange={(e) => setSelectedProfileId(e.target.value)}
              aria-label="Profile"
              className="rounded-lg border border-zinc-200 bg-white px-3 py-2 text-xs dark:border-[#2A2A35] dark:bg-[#111116]"
            >
              {profiles.map((p) => (
                <option key={p.id} value={p.id}>
                  Profile: {p.name}
                </option>
              ))}
            </select>
            <select
              value={selectedResumeId}
              onChange={(e) => setSelectedResumeId(e.target.value)}
              aria-label="Resume"
              className="rounded-lg border border-zinc-200 bg-white px-3 py-2 text-xs dark:border-[#2A2A35] dark:bg-[#111116]"
            >
              <option value="">No attached resume</option>
              {resumes.map((r) => (
                <option key={r.id} value={r.id}>
                  Resume: {r.title}
                </option>
              ))}
            </select>
            <div className="flex items-center gap-2 text-xs">
              <span className="text-zinc-500">Hrs/wk:</span>
              <Input
                type="number"
                min={1}
                max={60}
                value={weeklyHours}
                onChange={(e) => setWeeklyHours(Number(e.target.value) || 10)}
              />
            </div>
            <label className="inline-flex items-center gap-1.5 text-xs">
              <input
                type="checkbox"
                checked={useAi}
                onChange={(e) => setUseAi(e.target.checked)}
                className="accent-violet-600"
              />
              Gemini AI Synthesis (consent-gated)
            </label>
          </div>

          {jobs.length > 0 && (
            <div className="space-y-1.5 text-xs">
              <p className="font-medium text-zinc-500">
                Compare Against Saved / Discovered Job Descriptions ({selectedJobIds.length} selected):
              </p>
              <div className="flex flex-wrap gap-2">
                {jobs.slice(0, 10).map((j) => {
                  const sel = selectedJobIds.includes(j.id);
                  return (
                    <button
                      key={j.id}
                      type="button"
                      onClick={() =>
                        setSelectedJobIds((prev) =>
                          prev.includes(j.id) ? prev.filter((x) => x !== j.id) : [...prev, j.id]
                        )
                      }
                      className={`rounded-lg border px-2.5 py-1 text-[11px] ${
                        sel
                          ? "border-violet-500 bg-violet-500/15 font-medium"
                          : "border-zinc-200 dark:border-[#2A2A35]"
                      }`}
                    >
                      {j.title} ({j.company || "Job"})
                    </button>
                  );
                })}
              </div>
            </div>
          )}

          <div className="flex justify-end">
            <Button type="submit" disabled={busy || profiles.length === 0}>
              <Compass className="h-4 w-4" /> Run Hybrid Skill Gap Analysis
            </Button>
          </div>
        </form>
      </Card>

      {reports.length > 0 && (
        <div className="flex flex-wrap gap-2 text-xs">
          {reports.map((rep) => (
            <div
              key={rep.id}
              className={`inline-flex items-center gap-2 rounded-lg border px-2.5 py-1 ${
                activeReport?.id === rep.id
                  ? "border-violet-500 bg-violet-500/10"
                  : "border-zinc-200 dark:border-[#2A2A35]"
              }`}
            >
              <button
                type="button"
                onClick={() => setActiveReport(rep)}
                className="font-medium"
              >
                {rep.target_role} ({rep.readiness_score}/100)
              </button>
              <button
                type="button"
                onClick={() => void handleDeleteReport(rep.id)}
                aria-label={`Delete report ${rep.target_role}`}
                className="text-rose-500"
              >
                <Trash2 className="h-3 w-3" />
              </button>
            </div>
          ))}
        </div>
      )}

      {activeReport && (
        <>
          {/* Dashboard Summary + Radar */}
          <div className="grid gap-5 lg:grid-cols-12">
            <Card className="cp-glass space-y-3 lg:col-span-7">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <h2 className="text-lg font-semibold">{activeReport.target_role}</h2>
                    <Badge tone="blue">{activeReport.generation_mode}</Badge>
                    <Badge tone="neutral">{activeReport.learning_mode.replaceAll("_", " ")}</Badge>
                  </div>
                  <p className="mt-1 text-xs font-medium text-amber-600 dark:text-amber-400">
                    {activeReport.score_disclaimer}
                  </p>
                </div>
                <div className="flex gap-2">
                  <div className="rounded-xl border border-violet-500/30 bg-white/80 px-3 py-2 text-center dark:bg-[#111116]">
                    <p className="text-xl font-bold text-violet-600 dark:text-violet-400">
                      {activeReport.readiness_score}
                    </p>
                    <p className="text-[10px] text-zinc-500">Readiness /100</p>
                  </div>
                  <div className="rounded-xl border border-blue-500/30 bg-white/80 px-3 py-2 text-center dark:bg-[#111116]">
                    <p className="text-xl font-bold text-blue-600 dark:text-blue-400">
                      {activeReport.coverage_pct}%
                    </p>
                    <p className="text-[10px] text-zinc-500">Coverage</p>
                  </div>
                </div>
              </div>

              <p className="text-xs text-zinc-700 dark:text-zinc-300">{activeReport.summary_text}</p>

              <div className="space-y-1 border-t border-zinc-200 pt-2 text-xs dark:border-[#2A2A35]">
                <p className="font-semibold text-zinc-500">Priority Next Actions:</p>
                {activeReport.next_actions_json.map((act, idx) => (
                  <p key={idx}>• {act}</p>
                ))}
              </div>

              <div className="rounded-lg bg-zinc-100/70 p-2.5 text-[11px] text-zinc-600 dark:bg-white/5 dark:text-zinc-400">
                <strong>Scoring Formula:</strong>{" "}
                {String(activeReport.scoring_methodology_json.formula || "")} · Model:{" "}
                {String(activeReport.scoring_methodology_json.embedding_model || "")}
              </div>
            </Card>

            <Card className="lg:col-span-5">
              <CardHeader className="p-0 pb-2">
                <CardTitle>Skill Category Radar</CardTitle>
                <CardDescription>Evidence-weighted coverage per taxonomy domain.</CardDescription>
              </CardHeader>
              <SkillRadarBreakdownChart data={radarData} />
            </Card>
          </div>

          {/* Matrix vs Interactive Skill Tree Switcher */}
          <div className="flex items-center justify-between">
            <div className="inline-flex rounded-lg border border-zinc-200 p-0.5 dark:border-[#2A2A35]">
              <button
                type="button"
                onClick={() => setActiveTab("matrix")}
                className={`rounded-md px-3 py-1.5 text-xs font-medium ${
                  activeTab === "matrix" ? "bg-violet-600 text-white" : "text-zinc-500"
                }`}
              >
                Gap Evidence Matrix ({activeReport.items.length})
              </button>
              <button
                type="button"
                onClick={() => setActiveTab("tree")}
                className={`rounded-md px-3 py-1.5 text-xs font-medium ${
                  activeTab === "tree" ? "bg-violet-600 text-white" : "text-zinc-500"
                }`}
              >
                Interactive Skill Tree
              </button>
            </div>
            <Link href={`/roadmap?gapId=${activeReport.id}`}>
              <Button size="sm">
                <Sparkles className="h-3.5 w-3.5" /> Create Roadmap From Gaps
              </Button>
            </Link>
          </div>

          {activeTab === "tree" ? (
            <SkillTreeView nodes={treeNodes} />
          ) : (
            <div className="grid gap-3 md:grid-cols-2">
              {activeReport.items.map((item) => {
                const stMeta = STATUS_META[item.evidence_status];
                return (
                  <Card key={item.id} className="space-y-2 text-xs">
                    <div className="flex flex-wrap items-start justify-between gap-2">
                      <div>
                        <p className="text-sm font-semibold">
                          #{item.priority_rank} {item.skill_name}
                        </p>
                        <p className="text-[11px] text-zinc-500">
                          {item.category.replaceAll("_", " ")} · {item.importance} · Est.{" "}
                          {item.estimated_hours}h · JD freq {item.frequency_across_jds}x
                        </p>
                      </div>
                      <Badge tone={stMeta.tone}>{stMeta.label}</Badge>
                    </div>
                    <p className="text-zinc-700 dark:text-zinc-300">{item.rationale}</p>
                    {item.evidence_sources_json.length > 0 && (
                      <p className="text-[11px] text-emerald-600 dark:text-emerald-400">
                        Sources: {item.evidence_sources_json.join(", ")}
                      </p>
                    )}
                    {item.transferable_from_json.length > 0 && (
                      <p className="text-[11px] text-blue-600 dark:text-blue-400">
                        Transferable Foundation: {item.transferable_from_json[0]}
                      </p>
                    )}
                  </Card>
                );
              })}
            </div>
          )}
        </>
      )}
    </div>
  );
}
