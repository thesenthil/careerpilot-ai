"use client";

import {
  AlertTriangle,
  ArrowRightLeft,
  CheckCircle2,
  FileSearch,
  Sparkles,
  Trash2,
  Upload,
  Wand2,
} from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Textarea } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import {
  atsApi,
  type ATSComparison,
  type ATSReportDetail,
  type ATSReportSummary,
} from "@/lib/api/ats";
import { ApiError } from "@/lib/api/client";
import { resumesApi, type ResumeSummary } from "@/lib/api/resumes";

const CATEGORY_LABELS: Array<{ key: keyof ATSReportDetail["category_scores_json"]; label: string }> = [
  { key: "required_skills", label: "Required Skills" },
  { key: "preferred_skills", label: "Preferred Skills" },
  { key: "keyword_relevance", label: "Keyword Relevance" },
  { key: "experience_relevance", label: "Experience Relevance" },
  { key: "project_relevance", label: "Project Relevance" },
  { key: "education_requirements", label: "Education Match" },
  { key: "structure", label: "Section Structure" },
  { key: "formatting", label: "ATS Formatting" },
  { key: "bullet_strength", label: "Bullet Impact" },
  { key: "readability", label: "Readability" },
];

export default function AtsPage() {
  const [loading, setLoading] = useState(true);
  const [resumes, setResumes] = useState<ResumeSummary[]>([]);
  const [history, setHistory] = useState<ATSReportSummary[]>([]);
  const [activeReport, setActiveReport] = useState<ATSReportDetail | null>(null);

  const [sourceMode, setSourceMode] = useState<"saved" | "upload">("saved");
  const [selectedResumeId, setSelectedResumeId] = useState("");
  const [uploadFile, setUploadFile] = useState<File | null>(null);
  const [jobTitle, setJobTitle] = useState("");
  const [companyName, setCompanyName] = useState("");
  const [jobDescription, setJobDescription] = useState("");
  const [useAi, setUseAi] = useState(true);
  const [running, setRunning] = useState(false);

  // Before / After Comparison state
  const [compareBeforeId, setCompareBeforeId] = useState("");
  const [compareAfterId, setCompareAfterId] = useState("");
  const [comparison, setComparison] = useState<ATSComparison | null>(null);

  const [feedback, setFeedback] = useState<{
    variant: "success" | "error";
    message: string;
    traceId?: string;
  } | null>(null);

  const loadWorkspace = useCallback(async () => {
    setLoading(true);
    try {
      const [resumeList, reportList] = await Promise.all([
        resumesApi.list(),
        atsApi.listReports(),
      ]);
      setResumes(resumeList);
      setHistory(reportList);
      const queryResumeId =
        typeof window !== "undefined"
          ? new URLSearchParams(window.location.search).get("resumeId")
          : null;
      if (queryResumeId && resumeList.some((r) => r.id === queryResumeId)) {
        setSelectedResumeId(queryResumeId);
      } else if (resumeList.length > 0 && !selectedResumeId) {
        setSelectedResumeId(resumeList[0].id);
      }
      if (reportList.length > 0) {
        setActiveReport(await atsApi.getReport(reportList[0].id));
        if (reportList.length >= 2) {
          setCompareBeforeId(reportList[1].id);
          setCompareAfterId(reportList[0].id);
        }
      }
    } catch (err) {
      setFeedback({
        variant: "error",
        message: err instanceof ApiError ? err.message : "Failed to load ATS workspace.",
        traceId: err instanceof ApiError ? err.traceId : undefined,
      });
    } finally {
      setLoading(false);
    }
  }, [selectedResumeId]);

  useEffect(() => {
    void loadWorkspace();
  }, [loadWorkspace]);

  async function handleRunAnalysis(e: React.FormEvent) {
    e.preventDefault();
    if (jobTitle.trim().length < 2 || jobDescription.trim().length < 20) {
      setFeedback({
        variant: "error",
        message: "Provide a target job title and at least 20 characters of job description.",
      });
      return;
    }
    setRunning(true);
    setFeedback(null);
    try {
      let report: ATSReportDetail;
      if (sourceMode === "upload") {
        if (!uploadFile) {
          setFeedback({ variant: "error", message: "Choose a PDF or DOCX resume file first." });
          setRunning(false);
          return;
        }
        report = await atsApi.analyzeDirectUpload({
          file: uploadFile,
          job_title: jobTitle.trim(),
          company_name: companyName.trim(),
          job_description: jobDescription.trim(),
          use_ai: useAi,
        });
      } else {
        if (!selectedResumeId) {
          setFeedback({
            variant: "error",
            message: "Create a resume first or switch to Direct PDF/DOCX Upload.",
          });
          setRunning(false);
          return;
        }
        report = await atsApi.analyzeSaved({
          resume_id: selectedResumeId,
          job_title: jobTitle.trim(),
          company_name: companyName.trim(),
          job_description: jobDescription.trim(),
          use_ai: useAi,
        });
      }
      setActiveReport(report);
      const updatedHistory = await atsApi.listReports();
      setHistory(updatedHistory);
      if (updatedHistory.length >= 2) {
        setCompareBeforeId(updatedHistory[1].id);
        setCompareAfterId(updatedHistory[0].id);
      }
      setFeedback({
        variant: "success",
        message: `ATS compatibility report complete (${report.overall_score}/100 · ${report.analysis_method}).`,
      });
    } catch (err) {
      setFeedback({
        variant: "error",
        message: err instanceof ApiError ? err.message : "ATS analysis failed.",
        traceId: err instanceof ApiError ? err.traceId : undefined,
      });
    } finally {
      setRunning(false);
    }
  }

  async function handleApplyAction(actionId: string) {
    if (!activeReport) return;
    setRunning(true);
    setFeedback(null);
    try {
      const res = await atsApi.applySuggestions(activeReport.id, {
        resume_id: activeReport.resume_id || selectedResumeId || undefined,
        action_ids: [actionId],
        reanalyze: true,
      });
      if (res.new_report) {
        const beforeId = activeReport.id;
        setActiveReport(res.new_report);
        setCompareBeforeId(beforeId);
        setCompareAfterId(res.new_report.id);
        setComparison(await atsApi.compareReports(beforeId, res.new_report.id));
      }
      setHistory(await atsApi.listReports());
      setFeedback({
        variant: "success",
        message: "Applied safe improvement to your resume and generated updated ATS score.",
      });
    } catch (err) {
      setFeedback({
        variant: "error",
        message: err instanceof ApiError ? err.message : "Could not apply improvement.",
        traceId: err instanceof ApiError ? err.traceId : undefined,
      });
    } finally {
      setRunning(false);
    }
  }

  async function handleCompare() {
    if (!compareBeforeId || !compareAfterId || compareBeforeId === compareAfterId) {
      setFeedback({ variant: "error", message: "Select two distinct reports to compare." });
      return;
    }
    try {
      setComparison(await atsApi.compareReports(compareBeforeId, compareAfterId));
    } catch (err) {
      setFeedback({
        variant: "error",
        message: err instanceof ApiError ? err.message : "Comparison failed.",
        traceId: err instanceof ApiError ? err.traceId : undefined,
      });
    }
  }

  async function handleDeleteReport(reportId: string) {
    try {
      await atsApi.deleteReport(reportId);
      const next = history.filter((h) => h.id !== reportId);
      setHistory(next);
      if (activeReport?.id === reportId) {
        setActiveReport(next.length > 0 ? await atsApi.getReport(next[0].id) : null);
      }
    } catch (err) {
      setFeedback({
        variant: "error",
        message: err instanceof ApiError ? err.message : "Delete failed.",
      });
    }
  }

  if (loading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-10 w-64" />
        <Skeleton className="h-64" />
      </div>
    );
  }

  return (
    <div className="space-y-6 pb-16">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-semibold tracking-tight">
            <FileSearch className="h-6 w-6 text-violet-500" />
            Hybrid ATS Resume Analyzer
          </h1>
          <p className="mt-1 text-sm text-zinc-600 dark:text-zinc-400">
            Deterministic skills, keyword, bullet impact &amp; structure scoring with optional
            evidence-grounded Gemini review.
          </p>
        </div>
        <Link href="/resumes">
          <Button variant="outline" size="sm">
            Open Resume Builder
          </Button>
        </Link>
      </div>

      {feedback && (
        <Alert variant={feedback.variant} message={feedback.message} traceId={feedback.traceId} />
      )}

      {/* Analysis Input Form */}
      <Card>
        <CardHeader>
          <CardTitle>Run New Compatibility Check</CardTitle>
          <CardDescription>
            Choose an authored resume or upload a PDF/DOCX directly, then paste the target job
            description.
          </CardDescription>
        </CardHeader>
        <form onSubmit={(e) => void handleRunAnalysis(e)} className="space-y-4">
          <div className="flex flex-wrap gap-2">
            <Button
              type="button"
              size="sm"
              variant={sourceMode === "saved" ? "primary" : "outline"}
              onClick={() => setSourceMode("saved")}
            >
              Saved Resume ({resumes.length})
            </Button>
            <Button
              type="button"
              size="sm"
              variant={sourceMode === "upload" ? "primary" : "outline"}
              onClick={() => setSourceMode("upload")}
            >
              <Upload className="h-3.5 w-3.5" />
              Direct PDF / DOCX Upload
            </Button>
          </div>

          {sourceMode === "saved" ? (
            resumes.length > 0 ? (
              <select
                value={selectedResumeId}
                onChange={(e) => setSelectedResumeId(e.target.value)}
                className="w-full rounded-lg border border-zinc-200 bg-white px-3 py-2 text-sm dark:border-white/10 dark:bg-[#111116]"
              >
                {resumes.map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.title} ({r.template_id})
                  </option>
                ))}
              </select>
            ) : (
              <p className="text-xs text-zinc-500">
                No saved resumes yet — switch to Direct PDF/DOCX Upload or{" "}
                <Link href="/resumes" className="text-violet-500 underline">
                  create one in Resume Builder
                </Link>
                .
              </p>
            )
          ) : (
            <input
              type="file"
              accept=".pdf,.docx"
              onChange={(e) => setUploadFile(e.target.files?.[0] || null)}
              className="block w-full rounded-lg border border-dashed border-zinc-300 p-3 text-sm dark:border-white/20"
            />
          )}

          <div className="grid gap-3 sm:grid-cols-2">
            <Input
              placeholder="Target Job Title (e.g. Backend Software Engineer)"
              value={jobTitle}
              onChange={(e) => setJobTitle(e.target.value)}
              required
            />
            <Input
              placeholder="Company Name (optional)"
              value={companyName}
              onChange={(e) => setCompanyName(e.target.value)}
            />
          </div>

          <Textarea
            placeholder="Paste target job description here (requirements, preferred skills, responsibilities)..."
            value={jobDescription}
            onChange={(e) => setJobDescription(e.target.value)}
            rows={5}
            required
          />

          <div className="flex flex-wrap items-center justify-between gap-3">
            <label className="flex items-center gap-2 text-xs text-zinc-600 dark:text-zinc-400">
              <input
                type="checkbox"
                checked={useAi}
                onChange={(e) => setUseAi(e.target.checked)}
                className="accent-violet-600"
              />
              Enable optional Gemini semantic &amp; 10s recruiter scan (requires AI consent in
              Settings)
            </label>
            <Button type="submit" disabled={running}>
              <Sparkles className="h-4 w-4" />
              {running ? "Analyzing..." : "Run ATS Compatibility Check"}
            </Button>
          </div>
        </form>
      </Card>

      {/* Active Report Breakdown */}
      {activeReport && (
        <div className="space-y-4">
          <Card className="cp-glass">
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <Badge tone="blue">{activeReport.source_label}</Badge>
                  <Badge tone={activeReport.analysis_method === "hybrid_ai" ? "violet" : "emerald"}>
                    {activeReport.analysis_method}
                  </Badge>
                  <span className="text-xs text-zinc-500">{activeReport.ai_status}</span>
                </div>
                <h2 className="mt-2 text-xl font-semibold">
                  {activeReport.job_title}
                  {activeReport.company_name ? ` — ${activeReport.company_name}` : ""}
                </h2>
                <p className="mt-1 text-xs font-medium text-amber-600 dark:text-amber-400">
                  {activeReport.report_json.score_label}
                </p>
                {activeReport.report_json.ai_notice && (
                  <p className="mt-1 text-xs text-zinc-600 dark:text-zinc-400">
                    {activeReport.report_json.ai_notice}
                  </p>
                )}
              </div>
              <div className="rounded-xl border border-violet-500/30 bg-white/80 px-5 py-3 text-center dark:bg-[#111116]">
                <p className="text-3xl font-bold text-violet-600 dark:text-violet-400">
                  {activeReport.overall_score}
                  <span className="text-sm font-normal text-zinc-500">/100</span>
                </p>
                <p className="text-[11px] text-zinc-500">Estimated Match</p>
              </div>
            </div>

            {activeReport.report_json.recruiter_10s_scan && (
              <div className="mt-4 rounded-lg border border-blue-500/30 bg-blue-500/5 p-3 text-xs">
                <p className="font-semibold text-blue-600 dark:text-blue-400">
                  10-Second Recruiter Scan (AI)
                </p>
                <p className="mt-1">{activeReport.report_json.recruiter_10s_scan}</p>
              </div>
            )}

            {/* Category Sub-Scores */}
            <div className="mt-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
              {CATEGORY_LABELS.map(({ key, label }) => {
                const val = activeReport.category_scores_json[key];
                return (
                  <div
                    key={key}
                    className="rounded-lg border border-zinc-200/80 bg-white/70 p-2.5 dark:border-white/10 dark:bg-[#111116]/70"
                  >
                    <div className="flex items-center justify-between text-xs">
                      <span className="text-zinc-600 dark:text-zinc-400">{label}</span>
                      <span className="font-semibold">{val}%</span>
                    </div>
                    <div className="mt-1.5 h-1.5 w-full overflow-hidden rounded-full bg-zinc-200 dark:bg-white/10">
                      <div
                        className="h-full rounded-full bg-violet-600"
                        style={{ width: `${val}%` }}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          </Card>

          {/* Skills & Keywords + Prioritized Actions */}
          <div className="grid gap-4 lg:grid-cols-2">
            <Card className="space-y-4">
              <CardTitle>Matched &amp; Missing Requirements</CardTitle>
              <div>
                <p className="mb-1.5 text-xs font-medium text-emerald-600 dark:text-emerald-400">
                  Matched Skills ({activeReport.matched_skills_json.length})
                </p>
                <div className="flex flex-wrap gap-1.5">
                  {activeReport.matched_skills_json.length > 0 ? (
                    activeReport.matched_skills_json.map((s) => (
                      <Badge key={s} tone="emerald">
                        {s}
                      </Badge>
                    ))
                  ) : (
                    <span className="text-xs text-zinc-500">No canonical required skills detected</span>
                  )}
                </div>
              </div>
              <div>
                <p className="mb-1.5 text-xs font-medium text-rose-600 dark:text-rose-400">
                  Missing Skills ({activeReport.missing_skills_json.length})
                </p>
                <div className="flex flex-wrap gap-1.5">
                  {activeReport.missing_skills_json.length > 0 ? (
                    activeReport.missing_skills_json.map((s) => (
                      <Badge key={s} tone="amber">
                        {s}
                      </Badge>
                    ))
                  ) : (
                    <span className="text-xs text-zinc-500">All detected JD skills covered!</span>
                  )}
                </div>
              </div>
              <div className="text-xs text-zinc-600 dark:text-zinc-400">
                <p className="font-semibold text-zinc-900 dark:text-zinc-100">Readability</p>
                <p className="mt-1">{activeReport.report_json.readability_summary}</p>
              </div>
              {activeReport.report_json.formatting_issues.length > 0 && (
                <div className="space-y-1 text-xs text-amber-600 dark:text-amber-400">
                  <p className="font-semibold">Formatting &amp; Parser Warnings</p>
                  {activeReport.report_json.formatting_issues.map((w, i) => (
                    <p key={i}>• {w}</p>
                  ))}
                </div>
              )}
            </Card>

            <Card className="space-y-3">
              <CardTitle className="flex items-center gap-2">
                <Wand2 className="h-4 w-4 text-violet-500" />
                Prioritized Improvement Plan
              </CardTitle>
              {activeReport.report_json.prioritized_actions.map((act) => (
                <div
                  key={act.id}
                  className="space-y-1.5 rounded-lg border border-zinc-200/80 p-3 text-xs dark:border-white/10"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-semibold">{act.title}</span>
                    <Badge tone={act.priority === "high" ? "amber" : "blue"}>{act.priority}</Badge>
                  </div>
                  <p className="text-zinc-600 dark:text-zinc-400">{act.description}</p>
                  {act.apply_mode !== "none" && activeReport.resume_id && (
                    <Button
                      size="sm"
                      variant="secondary"
                      onClick={() => void handleApplyAction(act.id)}
                      disabled={running}
                    >
                      <CheckCircle2 className="h-3.5 w-3.5" />
                      Apply Safely &amp; Re-score
                    </Button>
                  )}
                </div>
              ))}
            </Card>
          </div>

          {/* Evidence Citations & Weak Bullets */}
          <div className="grid gap-4 lg:grid-cols-2">
            <Card className="space-y-2.5">
              <CardTitle>Supporting Evidence Citations</CardTitle>
              {activeReport.report_json.evidence_citations.slice(0, 10).map((ev, idx) => (
                <div
                  key={idx}
                  className="rounded-lg border border-zinc-200/70 p-2.5 text-xs dark:border-white/10"
                >
                  <div className="flex items-center justify-between">
                    <span className="font-semibold">{ev.requirement}</span>
                    <Badge tone={ev.status === "matched" ? "emerald" : "amber"}>
                      {ev.requirement_type} · {ev.status}
                    </Badge>
                  </div>
                  {ev.evidence_snippet && (
                    <p className="mt-1 text-zinc-600 dark:text-zinc-400">
                      {ev.resume_section ? `[${ev.resume_section}] ` : ""}
                      {ev.evidence_snippet}
                    </p>
                  )}
                </div>
              ))}
            </Card>

            <Card className="space-y-2.5">
              <CardTitle className="flex items-center gap-2">
                <AlertTriangle className="h-4 w-4 text-amber-500" />
                Weak Bullets &amp; Completeness Checks
              </CardTitle>
              {activeReport.report_json.weak_bullets.length === 0 ? (
                <p className="text-xs text-emerald-600 dark:text-emerald-400">
                  No passive or unquantified bullet issues detected.
                </p>
              ) : (
                activeReport.report_json.weak_bullets.map((wb, i) => (
                  <div
                    key={i}
                    className="rounded-lg border border-amber-500/30 bg-amber-500/5 p-2.5 text-xs"
                  >
                    <p className="font-semibold">{wb.location}</p>
                    <p className="mt-0.5 text-zinc-700 dark:text-zinc-300">“{wb.bullet_text}”</p>
                    <p className="mt-1 text-amber-700 dark:text-amber-400">
                      {wb.reason} {wb.suggestion}
                    </p>
                  </div>
                ))
              )}
              {activeReport.report_json.missing_info.length > 0 && (
                <div className="pt-2 text-xs text-zinc-600 dark:text-zinc-400">
                  <p className="font-semibold text-zinc-900 dark:text-zinc-100">Missing Info</p>
                  {activeReport.report_json.missing_info.map((m, idx) => (
                    <p key={idx}>• {m}</p>
                  ))}
                </div>
              )}
            </Card>
          </div>
        </div>
      )}

      {/* Score History & Before/After Comparison */}
      <div className="grid gap-4 lg:grid-cols-2">
        <Card className="space-y-3">
          <CardTitle>Score History ({history.length})</CardTitle>
          {history.length === 0 ? (
            <p className="text-xs text-zinc-500">Run your first ATS scan above to record history.</p>
          ) : (
            <div className="space-y-2">
              {history.map((item) => (
                <div
                  key={item.id}
                  className="flex items-center justify-between gap-2 rounded-lg border border-zinc-200/80 p-2.5 text-xs dark:border-white/10"
                >
                  <button
                    type="button"
                    onClick={() => void atsApi.getReport(item.id).then(setActiveReport)}
                    className="flex-1 text-left"
                  >
                    <p className="font-semibold">
                      {item.overall_score}/100 · {item.job_title}
                    </p>
                    <p className="text-[11px] text-zinc-500">
                      {item.source_label} · {item.analysis_method} ·{" "}
                      {new Date(item.created_at).toLocaleString()}
                    </p>
                  </button>
                  <Button
                    size="sm"
                    variant="ghost"
                    className="text-rose-500"
                    onClick={() => void handleDeleteReport(item.id)}
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </Button>
                </div>
              ))}
            </div>
          )}
        </Card>

        <Card className="space-y-3">
          <CardTitle className="flex items-center gap-2">
            <ArrowRightLeft className="h-4 w-4 text-blue-500" />
            Before &amp; After Comparison
          </CardTitle>
          {history.length >= 2 ? (
            <>
              <div className="grid gap-2 sm:grid-cols-2">
                <select
                  value={compareBeforeId}
                  onChange={(e) => setCompareBeforeId(e.target.value)}
                  className="rounded-lg border border-zinc-200 bg-white px-2.5 py-2 text-xs dark:border-white/10 dark:bg-[#111116]"
                >
                  {history.map((h) => (
                    <option key={h.id} value={h.id}>
                      Before: {h.overall_score}/100 · {h.job_title}
                    </option>
                  ))}
                </select>
                <select
                  value={compareAfterId}
                  onChange={(e) => setCompareAfterId(e.target.value)}
                  className="rounded-lg border border-zinc-200 bg-white px-2.5 py-2 text-xs dark:border-white/10 dark:bg-[#111116]"
                >
                  {history.map((h) => (
                    <option key={h.id} value={h.id}>
                      After: {h.overall_score}/100 · {h.job_title}
                    </option>
                  ))}
                </select>
              </div>
              <Button size="sm" variant="secondary" onClick={() => void handleCompare()}>
                Compare Reports
              </Button>
              {comparison && (
                <div className="rounded-lg border border-violet-500/30 bg-violet-500/5 p-3 text-xs">
                  <p className="font-semibold">
                    Score Change: {comparison.before_score} → {comparison.after_score} (
                    {comparison.score_delta >= 0 ? `+${comparison.score_delta}` : comparison.score_delta})
                  </p>
                  {comparison.newly_matched_skills.length > 0 && (
                    <p className="mt-1 text-emerald-600 dark:text-emerald-400">
                      Newly matched: {comparison.newly_matched_skills.join(", ")}
                    </p>
                  )}
                  <p className="mt-1 text-zinc-600 dark:text-zinc-400">
                    Resolved header/format issues: {comparison.resolved_issues_count}
                  </p>
                </div>
              )}
            </>
          ) : (
            <p className="text-xs text-zinc-500">
              Run at least 2 ATS analyses to compare score progression side-by-side.
            </p>
          )}
        </Card>
      </div>
    </div>
  );
}
