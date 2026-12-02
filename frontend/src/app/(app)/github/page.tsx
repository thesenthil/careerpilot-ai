"use client";

import {
  AlertTriangle,
  CheckCircle2,
  ExternalLink,
  FolderGit2,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  Trash2,
} from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { PortfolioCategoryChart } from "@/components/charts/skill-charts";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { ApiError } from "@/lib/api/client";
import {
  githubApi,
  type GitHubConnectionDetail,
  type GitHubConnectionSummary,
  type PortfolioReportRecord,
} from "@/lib/api/github";
import { profilesApi } from "@/lib/api/profiles";
import type { ProfileSummary } from "@/lib/api/types";

export default function GitHubAnalyzerPage() {
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);

  const [profiles, setProfiles] = useState<ProfileSummary[]>([]);
  const [selectedProfileId, setSelectedProfileId] = useState("");
  const [connections, setConnections] = useState<GitHubConnectionSummary[]>([]);
  const [activeConn, setActiveConn] = useState<GitHubConnectionDetail | null>(null);
  const [reports, setReports] = useState<PortfolioReportRecord[]>([]);
  const [activeReport, setActiveReport] = useState<PortfolioReportRecord | null>(null);

  const [targetInput, setTargetInput] = useState("");
  const [selectedRepoNamesInput, setSelectedRepoNamesInput] = useState("");
  const [targetRole, setTargetRole] = useState("Backend Software Engineer");
  const [useAi, setUseAi] = useState(true);

  // Explicit user-approval import checkboxes
  const [approvedProjectRepos, setApprovedProjectRepos] = useState<string[]>([]);
  const [approvedSkills, setApprovedSkills] = useState<string[]>([]);

  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadConnectionDetail = useCallback(async (connId: string) => {
    const [detail, repList] = await Promise.all([
      githubApi.getConnection(connId),
      githubApi.listReports(connId),
    ]);
    setActiveConn(detail);
    setReports(repList);
    setActiveReport(repList[0] ?? null);
  }, []);

  useEffect(() => {
    async function init() {
      try {
        const [profs, conns] = await Promise.all([profilesApi.list(), githubApi.listConnections()]);
        setProfiles(profs);
        const primary = profs.find((p) => p.is_default) ?? profs[0];
        if (primary) setSelectedProfileId(primary.id);
        setConnections(conns);
        if (conns[0]) {
          await loadConnectionDetail(conns[0].id);
        }
      } catch (err) {
        setError(err instanceof ApiError ? err.message : "Failed to load GitHub intelligence.");
      } finally {
        setLoading(false);
      }
    }
    void init();
  }, [loadConnectionDetail]);

  async function handleAnalyze(e: React.FormEvent) {
    e.preventDefault();
    if (!targetInput.trim()) return;
    setBusy(true);
    setError(null);
    setMessage(null);
    try {
      const repoFilter = selectedRepoNamesInput
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean);
      const detail = await githubApi.analyze({
        github_target: targetInput.trim(),
        profile_id: selectedProfileId || undefined,
        selected_repos: repoFilter,
        max_repos: 8,
      });
      setConnections(await githubApi.listConnections());
      await loadConnectionDetail(detail.id);
      setMessage(
        `Inspected ${detail.repositories.length} public ${detail.repositories.length === 1 ? "repository" : "repositories"} for @${detail.github_username}.`
      );
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "GitHub inspection failed.");
    } finally {
      setBusy(false);
    }
  }

  async function handleRefresh() {
    if (!activeConn) return;
    setBusy(true);
    setError(null);
    try {
      const updated = await githubApi.refresh(activeConn.id);
      await loadConnectionDetail(updated.id);
      setMessage(`Refreshed public repository snapshots for @${updated.github_username}.`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Refresh failed.");
    } finally {
      setBusy(false);
    }
  }

  async function handleGenerateReport() {
    if (!activeConn) return;
    setBusy(true);
    setError(null);
    setMessage(null);
    try {
      const rep = await githubApi.generateReport(activeConn.id, {
        target_role: targetRole.trim() || "Software Engineer",
        profile_id: selectedProfileId || undefined,
        use_ai: useAi,
      });
      setReports((prev) => [rep, ...prev]);
      setActiveReport(rep);
      setApprovedProjectRepos([]);
      setApprovedSkills([]);
      setMessage(
        `Generated Portfolio Readiness Report (${rep.readiness_score}/100, ${rep.generation_mode}). Select items below to approve importing.`
      );
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to generate portfolio report.");
    } finally {
      setBusy(false);
    }
  }

  async function handleImportApproved() {
    if (!activeReport || !selectedProfileId) return;
    setBusy(true);
    setError(null);
    setMessage(null);
    try {
      const approvedProjs = activeReport.resume_project_suggestions_json
        .filter((p) => approvedProjectRepos.includes(p.repo_full_name))
        .map((p) => ({
          repo_full_name: p.repo_full_name,
          project_name: p.project_name,
          url: p.url,
          tech_stack: p.tech_stack,
          bullets_md: p.resume_bullets.map((b) => `- ${b}`).join("\n"),
        }));
      const res = await githubApi.importApprovedToProfile(activeReport.id, {
        profile_id: selectedProfileId,
        approved_projects: approvedProjs,
        approved_skills: approvedSkills,
      });
      setMessage(res.message);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Profile import failed.");
    } finally {
      setBusy(false);
    }
  }

  async function handleDeleteConnection(id: string) {
    setBusy(true);
    try {
      await githubApi.deleteConnection(id);
      const next = await githubApi.listConnections();
      setConnections(next);
      if (next[0]) await loadConnectionDetail(next[0].id);
      else {
        setActiveConn(null);
        setActiveReport(null);
        setReports([]);
      }
    } finally {
      setBusy(false);
    }
  }

  if (loading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-28 w-full" />
        <Skeleton className="h-96 w-full" />
      </div>
    );
  }

  const candidateStackSkills: string[] = [];
  if (activeConn) {
    for (const r of activeConn.repositories) {
      for (const arr of Object.values(r.detected_stack_json || {})) {
        for (const sk of arr) {
          if (!candidateStackSkills.includes(sk)) candidateStackSkills.push(sk);
        }
      }
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-semibold tracking-tight">GitHub Portfolio Intelligence</h1>
            <Badge tone="violet">Phase 4 · Public REST Inspection</Badge>
          </div>
          <p className="mt-1 text-sm text-zinc-600 dark:text-zinc-400">
            Analyze public GitHub repositories for verified architecture, testing, CI/CD, and
            security signals — never equating stars or followers with skill competence.
          </p>
        </div>
        <div className="flex gap-2">
          <Link href="/skills">
            <Button size="sm" variant="secondary">
              Skill Gap Analyzer
            </Button>
          </Link>
          <Link href="/profile">
            <Button size="sm" variant="outline">
              Master Profile
            </Button>
          </Link>
        </div>
      </div>

      {error && <Alert variant="error" title="GitHub Analyzer Notice" message={error} />}
      {message && <Alert variant="success" title="GitHub Intelligence" message={message} />}

      {/* Connect Form */}
      <Card className="cp-glass space-y-4">
        <CardHeader className="p-0">
          <CardTitle>Connect Public GitHub Profile or Repository</CardTitle>
          <CardDescription>
            Accepts a GitHub username (e.g. octocat), profile URL, or public repository URL. Private
            repos are blocked by default; repository contents are bounded and scrubbed for secrets.
          </CardDescription>
        </CardHeader>

        <form onSubmit={(e) => void handleAnalyze(e)} className="grid gap-3 md:grid-cols-12">
          <Input
            required
            placeholder="GitHub username, https://github.com/user, or repo URL..."
            value={targetInput}
            onChange={(e) => setTargetInput(e.target.value)}
            className="md:col-span-5"
          />
          <Input
            placeholder="Optional repos filter (comma-separated, e.g. api,web)"
            value={selectedRepoNamesInput}
            onChange={(e) => setSelectedRepoNamesInput(e.target.value)}
            className="md:col-span-3"
          />
          <select
            value={selectedProfileId}
            onChange={(e) => setSelectedProfileId(e.target.value)}
            aria-label="Target Master Profile"
            className="rounded-lg border border-zinc-200 bg-white px-3 py-2 text-xs md:col-span-2 dark:border-[#2A2A35] dark:bg-[#111116]"
          >
            <option value="">No profile link</option>
            {profiles.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name}
              </option>
            ))}
          </select>
          <Button type="submit" disabled={busy} className="md:col-span-2">
            <FolderGit2 className="h-4 w-4" /> Analyze
          </Button>
        </form>

        {connections.length > 0 && (
          <div className="flex flex-wrap gap-2 pt-1 text-xs">
            {connections.map((c) => (
              <div
                key={c.id}
                className={`inline-flex items-center gap-2 rounded-lg border px-2.5 py-1 ${
                  activeConn?.id === c.id
                    ? "border-violet-500 bg-violet-500/10"
                    : "border-zinc-200 dark:border-[#2A2A35]"
                }`}
              >
                <button
                  type="button"
                  onClick={() => void loadConnectionDetail(c.id)}
                  className="font-medium"
                >
                  @{c.github_username} ({c.repo_count})
                </button>
                <button
                  type="button"
                  onClick={() => void handleDeleteConnection(c.id)}
                  aria-label={`Delete ${c.github_username}`}
                  className="text-rose-500"
                >
                  <Trash2 className="h-3 w-3" />
                </button>
              </div>
            ))}
          </div>
        )}
      </Card>

      {activeConn && (
        <>
          {/* Connection Metadata & Portfolio Reviewer Trigger */}
          <Card className="space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <h2 className="text-lg font-semibold">
                    {activeConn.display_name || activeConn.github_username}
                  </h2>
                  <a
                    href={activeConn.profile_url}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 text-xs text-violet-600 underline"
                  >
                    @{activeConn.github_username} <ExternalLink className="h-3 w-3" />
                  </a>
                </div>
                <p className="text-xs text-zinc-500">
                  Public Repos: {activeConn.public_repos_count} · {activeConn.repo_notice}
                </p>
              </div>
              <Button size="sm" variant="outline" onClick={() => void handleRefresh()} disabled={busy}>
                <RefreshCw className="h-3.5 w-3.5" /> Refresh Snapshot
              </Button>
            </div>

            <div className="flex flex-wrap items-center gap-3 border-t border-zinc-200 pt-3 dark:border-[#2A2A35]">
              <Input
                value={targetRole}
                onChange={(e) => setTargetRole(e.target.value)}
                placeholder="Target Role for Portfolio Review"
                className="max-w-xs text-xs"
              />
              <label className="inline-flex items-center gap-1.5 text-xs">
                <input
                  type="checkbox"
                  checked={useAi}
                  onChange={(e) => setUseAi(e.target.checked)}
                  className="accent-violet-600"
                />
                Use Gemini AI Review (consent-gated)
              </label>
              <Button size="sm" onClick={() => void handleGenerateReport()} disabled={busy}>
                <Sparkles className="h-3.5 w-3.5" /> Run AI Portfolio Reviewer
              </Button>
            </div>
          </Card>

          {/* Repository Intelligence Cards */}
          <div className="grid gap-4 md:grid-cols-2">
            {activeConn.repositories.map((repo) => {
              const stackFlat = Object.entries(repo.detected_stack_json || {}).filter(
                ([, items]) => items.length > 0
              );
              return (
                <Card key={repo.id} className="space-y-3 text-xs">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <div className="flex flex-wrap items-center gap-1.5">
                        <a
                          href={repo.html_url}
                          target="_blank"
                          rel="noreferrer"
                          className="text-sm font-semibold text-violet-600 hover:underline dark:text-violet-400"
                        >
                          {repo.repo_full_name}
                        </a>
                        {repo.is_fork && <Badge tone="amber">Fork</Badge>}
                        {repo.primary_language && (
                          <Badge tone="blue">{repo.primary_language}</Badge>
                        )}
                      </div>
                      {repo.description && (
                        <p className="mt-0.5 text-zinc-600 dark:text-zinc-400">{repo.description}</p>
                      )}
                    </div>
                    <label className="inline-flex items-center gap-1 text-[11px]">
                      <input
                        type="checkbox"
                        checked={repo.selected_for_report}
                        onChange={(e) =>
                          void githubApi
                            .toggleRepoSelection(repo.id, e.target.checked)
                            .then(() => loadConnectionDetail(activeConn.id))
                        }
                        className="accent-violet-600"
                      />
                      Include
                    </label>
                  </div>

                  {repo.injection_flagged && (
                    <div className="flex items-center gap-1.5 rounded-lg border border-amber-500/40 bg-amber-500/10 p-2 text-amber-700 dark:text-amber-300">
                      <AlertTriangle className="h-3.5 w-3.5 shrink-0" />
                      Suspicious prompt-like pattern detected inside repository text; neutralized.
                    </div>
                  )}

                  <div className="flex flex-wrap gap-1.5">
                    <Badge tone={repo.has_readme ? "emerald" : "amber"}>
                      README: {repo.has_readme ? "Yes" : "Missing"}
                    </Badge>
                    <Badge tone={repo.has_tests ? "emerald" : "amber"}>
                      Tests: {repo.has_tests ? "Detected" : "None"}
                    </Badge>
                    <Badge tone={repo.has_ci ? "emerald" : "amber"}>
                      CI/CD: {repo.has_ci ? "Yes" : "None"}
                    </Badge>
                    <Badge tone={repo.has_docker ? "emerald" : "neutral"}>
                      Docker: {repo.has_docker ? "Yes" : "No"}
                    </Badge>
                  </div>

                  {stackFlat.length > 0 && (
                    <div className="space-y-1">
                      {stackFlat.map(([cat, vals]) => (
                        <p key={cat} className="text-[11px] text-zinc-600 dark:text-zinc-400">
                          <strong className="capitalize text-zinc-800 dark:text-zinc-200">
                            {cat.replaceAll("_", " ")}:
                          </strong>{" "}
                          {vals.join(", ")}
                        </p>
                      ))}
                    </div>
                  )}

                  {repo.security_hygiene_json.length > 0 && (
                    <div className="space-y-0.5 text-[11px] text-emerald-700 dark:text-emerald-400">
                      {repo.security_hygiene_json.map((note, idx) => (
                        <p key={idx} className="flex items-center gap-1">
                          <ShieldCheck className="h-3 w-3 shrink-0" /> {note}
                        </p>
                      ))}
                    </div>
                  )}

                  {repo.evidence_items_json.length > 0 && (
                    <div className="border-t border-zinc-200 pt-2 dark:border-[#2A2A35]">
                      <p className="mb-1 font-semibold text-zinc-500">Cited File Evidence:</p>
                      <ul className="space-y-0.5 text-[11px]">
                        {repo.evidence_items_json.slice(0, 4).map((ev, i) => (
                          <li key={i}>
                            • {ev.claim}{" "}
                            <a
                              href={ev.source_url}
                              target="_blank"
                              rel="noreferrer"
                              className="text-violet-600 underline"
                            >
                              [{ev.file_path}]
                            </a>
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
                </Card>
              );
            })}
          </div>

          {/* AI Portfolio Readiness Report & Explicit Approval Import */}
          {activeReport && (
            <Card className="cp-glass space-y-4">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <div className="flex items-center gap-2">
                    <h2 className="text-lg font-semibold">Portfolio Readiness Dashboard</h2>
                    <Badge tone="blue">{activeReport.generation_mode}</Badge>
                  </div>
                  <p className="text-xs font-medium text-amber-600 dark:text-amber-400">
                    {activeReport.score_disclaimer}
                  </p>
                  <p className="mt-1 text-xs text-zinc-700 dark:text-zinc-300">
                    {activeReport.ai_review_summary}
                  </p>
                </div>
                <div className="rounded-xl border border-violet-500/30 bg-white/80 px-4 py-2 text-center dark:bg-[#111116]">
                  <p className="text-2xl font-bold text-violet-600 dark:text-violet-400">
                    {activeReport.readiness_score}
                    <span className="text-xs text-zinc-500">/100</span>
                  </p>
                  <p className="text-[10px] text-zinc-500">Portfolio Score</p>
                </div>
              </div>

              {reports.length > 1 && (
                <div className="flex flex-wrap gap-1.5 text-xs">
                  {reports.map((r) => (
                    <button
                      key={r.id}
                      type="button"
                      onClick={() => setActiveReport(r)}
                      className={`rounded-lg border px-2.5 py-1 ${
                        activeReport.id === r.id
                          ? "border-violet-500 bg-violet-500/10 font-semibold"
                          : "border-zinc-200 dark:border-[#2A2A35]"
                      }`}
                    >
                      {r.target_role} ({r.readiness_score}/100)
                    </button>
                  ))}
                </div>
              )}

              <PortfolioCategoryChart
                data={Object.entries(activeReport.category_scores_json || {}).map(([k, v]) => ({
                  category: k.replaceAll("_", " "),
                  score: v,
                }))}
              />

              {/* 4-Tier Evidence Distinction */}
              <div className="grid gap-3 text-xs md:grid-cols-2 lg:grid-cols-4">
                <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/5 p-3">
                  <p className="font-semibold text-emerald-600 dark:text-emerald-400">
                    Verified Repository Evidence
                  </p>
                  <ul className="mt-1 space-y-1 text-[11px]">
                    {activeReport.evidence_breakdown_json.verified_repository
                      .slice(0, 5)
                      .map((item, i) => (
                        <li key={i}>• {item}</li>
                      ))}
                  </ul>
                </div>
                <div className="rounded-xl border border-blue-500/30 bg-blue-500/5 p-3">
                  <p className="font-semibold text-blue-600 dark:text-blue-400">
                    Inferred Architecture
                  </p>
                  <ul className="mt-1 space-y-1 text-[11px]">
                    {activeReport.evidence_breakdown_json.inferred_experience
                      .slice(0, 5)
                      .map((item, i) => (
                        <li key={i}>• {item}</li>
                      ))}
                  </ul>
                </div>
                <div className="rounded-xl border border-violet-500/30 bg-violet-500/5 p-3">
                  <p className="font-semibold text-violet-600 dark:text-violet-400">
                    Self-Reported Profile Only
                  </p>
                  <ul className="mt-1 space-y-1 text-[11px]">
                    {activeReport.evidence_breakdown_json.self_reported
                      .slice(0, 5)
                      .map((item, i) => (
                        <li key={i}>• {item}</li>
                      ))}
                  </ul>
                </div>
                <div className="rounded-xl border border-amber-500/30 bg-amber-500/5 p-3">
                  <p className="font-semibold text-amber-600 dark:text-amber-400">
                    Missing Evidence
                  </p>
                  <ul className="mt-1 space-y-1 text-[11px]">
                    {activeReport.evidence_breakdown_json.missing.slice(0, 5).map((item, i) => (
                      <li key={i}>• {item}</li>
                    ))}
                  </ul>
                </div>
              </div>

              {/* Explicit Approval Importer */}
              <div className="space-y-3 border-t border-zinc-200 pt-3 text-xs dark:border-[#2A2A35]">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <p className="font-semibold">
                      Approve Verified Repository Projects &amp; Skills for Master Profile
                    </p>
                    <p className="text-[11px] text-zinc-500">
                      CareerPilot AI never adds inferred GitHub items automatically — select items
                      you personally authored to import.
                    </p>
                  </div>
                  <Button
                    size="sm"
                    onClick={() => void handleImportApproved()}
                    disabled={
                      busy ||
                      !selectedProfileId ||
                      (approvedProjectRepos.length === 0 && approvedSkills.length === 0)
                    }
                  >
                    <CheckCircle2 className="h-3.5 w-3.5" /> Import Selected to Master Profile
                  </Button>
                </div>

                <div className="space-y-2">
                  {activeReport.resume_project_suggestions_json.map((sug) => (
                    <label
                      key={sug.repo_full_name}
                      className="flex cursor-pointer items-start gap-2 rounded-lg border border-zinc-200 p-2.5 dark:border-[#2A2A35]"
                    >
                      <input
                        type="checkbox"
                        checked={approvedProjectRepos.includes(sug.repo_full_name)}
                        onChange={(e) =>
                          setApprovedProjectRepos((prev) =>
                            e.target.checked
                              ? [...prev, sug.repo_full_name]
                              : prev.filter((x) => x !== sug.repo_full_name)
                          )
                        }
                        className="mt-0.5 accent-violet-600"
                      />
                      <div>
                        <p className="font-semibold">{sug.project_name}</p>
                        <p className="text-[11px] text-zinc-500">{sug.recruiter_summary}</p>
                      </div>
                    </label>
                  ))}
                </div>

                {candidateStackSkills.length > 0 && (
                  <div className="flex flex-wrap gap-2">
                    {candidateStackSkills.map((sk) => {
                      const active = approvedSkills.includes(sk);
                      return (
                        <button
                          key={sk}
                          type="button"
                          onClick={() =>
                            setApprovedSkills((prev) =>
                              prev.includes(sk) ? prev.filter((x) => x !== sk) : [...prev, sk]
                            )
                          }
                          className={`rounded-full border px-2.5 py-1 text-[11px] ${
                            active
                              ? "border-emerald-500 bg-emerald-500/15 font-medium"
                              : "border-zinc-200 dark:border-[#2A2A35]"
                          }`}
                        >
                          {active ? "✓ " : "+ "}
                          {sk}
                        </button>
                      );
                    })}
                  </div>
                )}
              </div>
            </Card>
          )}
        </>
      )}
    </div>
  );
}
