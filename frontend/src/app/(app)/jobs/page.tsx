"use client";

import {
  AlertTriangle,
  ArrowRightLeft,
  Bookmark,
  Briefcase,
  CheckCircle2,
  Clock,
  ExternalLink,
  Globe,
  Link2,
  Plus,
  Search,
  Sparkles,
  Trash2,
} from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Textarea } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { applicationsApi } from "@/lib/api/applications";
import { ApiError } from "@/lib/api/client";
import {
  jobsApi,
  type DiscoveredJob,
  type JobCompareItem,
  type JobMatch,
  type JobPostingDetail,
  type JobPostingSummary,
  type JobRecommendationItem,
  type ProviderStatus,
} from "@/lib/api/jobs";
import { profilesApi } from "@/lib/api/profiles";
import { resumesApi, type ResumeSummary } from "@/lib/api/resumes";
import type { ProfileSummary } from "@/lib/api/types";

type ActiveTab = "saved" | "discover" | "import" | "recommendations";

export default function JobsPage() {
  const [tab, setTab] = useState<ActiveTab>("discover");
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);

  const [profiles, setProfiles] = useState<ProfileSummary[]>([]);
  const [resumes, setResumes] = useState<ResumeSummary[]>([]);
  const [selectedProfileId, setSelectedProfileId] = useState("");
  const [selectedResumeId, setSelectedResumeId] = useState("");

  // Saved / ingested jobs
  const [savedJobs, setSavedJobs] = useState<JobPostingSummary[]>([]);
  const [activeJob, setActiveJob] = useState<JobPostingDetail | null>(null);
  const [activeMatch, setActiveMatch] = useState<JobMatch | null>(null);
  const [filterQuery, setFilterQuery] = useState("");
  const [filterSavedOnly, setFilterSavedOnly] = useState(false);
  const [filterIndia, setFilterIndia] = useState(false);
  const [filterFresher, setFilterFresher] = useState(false);
  const [filterRemote, setFilterRemote] = useState(false);

  // Live discovery state
  const [discQuery, setDiscQuery] = useState("Python");
  const [discIndia, setDiscIndia] = useState(true);
  const [discFresher, setDiscFresher] = useState(false);
  const [discRemote, setDiscRemote] = useState(false);
  const [discSources, setDiscSources] = useState<
    Array<"remotive" | "arbeitnow" | "greenhouse" | "lever">
  >(["remotive", "arbeitnow", "greenhouse", "lever"]);
  const [discResults, setDiscResults] = useState<DiscoveredJob[]>([]);
  const [providerStatuses, setProviderStatuses] = useState<ProviderStatus[]>([]);

  // URL import & manual paste state
  const [importUrl, setImportUrl] = useState("");
  const [manualTitle, setManualTitle] = useState("");
  const [manualCompany, setManualCompany] = useState("");
  const [manualLocation, setManualLocation] = useState("Bengaluru, India");
  const [manualWorkMode, setManualWorkMode] = useState<"remote" | "hybrid" | "onsite" | "unknown">(
    "remote"
  );
  const [manualEmpType, setManualEmpType] = useState<"internship" | "full_time" | "contract">(
    "internship"
  );
  const [manualDesc, setManualDesc] = useState("");
  const [manualApplyUrl, setManualApplyUrl] = useState("");

  // Recommendations & Comparison
  const [recommendations, setRecommendations] = useState<JobRecommendationItem[]>([]);
  const [compareIds, setCompareIds] = useState<string[]>([]);
  const [compareItems, setCompareItems] = useState<JobCompareItem[]>([]);

  const [feedback, setFeedback] = useState<{
    variant: "success" | "error";
    message: string;
    traceId?: string;
  } | null>(null);

  useEffect(() => {
    let cancelled = false;
    async function init() {
      setLoading(true);
      try {
        const [jobsList, profList, resList] = await Promise.all([
          jobsApi.list(),
          profilesApi.list(),
          resumesApi.list(),
        ]);
        if (cancelled) return;
        setSavedJobs(jobsList);
        setProfiles(profList);
        setResumes(resList);
        if (profList.length > 0) setSelectedProfileId(profList[0].id);
        if (resList.length > 0) setSelectedResumeId(resList[0].id);
        if (jobsList.length > 0) {
          const detail = await jobsApi.get(jobsList[0].id);
          if (!cancelled) setActiveJob(detail);
        }
      } catch (err) {
        if (!cancelled) {
          setFeedback({
            variant: "error",
            message: err instanceof ApiError ? err.message : "Failed to load jobs workspace.",
            traceId: err instanceof ApiError ? err.traceId : undefined,
          });
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    void init();
    return () => {
      cancelled = true;
    };
  }, []);

  async function inspectJob(jobId: string, computeMatch = false) {
    setBusy(true);
    setFeedback(null);
    try {
      const detail = await jobsApi.get(jobId);
      setActiveJob(detail);
      if (computeMatch || !detail.latest_match_json?.compatibility_score) {
        const m = await jobsApi.match(jobId, {
          profile_id: selectedProfileId || undefined,
          resume_id: selectedResumeId || undefined,
        });
        setActiveMatch(m);
        setSavedJobs(await jobsApi.list());
      } else {
        setActiveMatch(detail.latest_match_json as unknown as JobMatch);
      }
    } catch (err) {
      setFeedback({
        variant: "error",
        message: err instanceof ApiError ? err.message : "Could not load job details.",
        traceId: err instanceof ApiError ? err.traceId : undefined,
      });
    } finally {
      setBusy(false);
    }
  }

  async function handleDiscover(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setFeedback(null);
    try {
      const res = await jobsApi.discover({
        query: discQuery,
        sources: discSources,
        india_only: discIndia,
        fresher_only: discFresher,
        remote_only: discRemote,
        save_top_n: 0,
      });
      setDiscResults(res.results);
      setProviderStatuses(res.provider_statuses);
      setFeedback({
        variant: "success",
        message: `Fetched ${res.total_count} real public postings across ${res.provider_statuses.length} adapter(s).`,
      });
    } catch (err) {
      setFeedback({
        variant: "error",
        message: err instanceof ApiError ? err.message : "Discovery query failed.",
        traceId: err instanceof ApiError ? err.traceId : undefined,
      });
    } finally {
      setBusy(false);
    }
  }

  async function handleIngestAndMatch(item: DiscoveredJob) {
    setBusy(true);
    setFeedback(null);
    try {
      const saved = await jobsApi.ingestDiscovered(item);
      setActiveJob(saved);
      const m = await jobsApi.match(saved.id, {
        profile_id: selectedProfileId || undefined,
        resume_id: selectedResumeId || undefined,
      });
      setActiveMatch(m);
      setSavedJobs(await jobsApi.list());
      setTab("saved");
      setFeedback({
        variant: "success",
        message: `Saved "${saved.title}" (${m.compatibility_score}/100 estimated match).`,
      });
    } catch (err) {
      setFeedback({
        variant: "error",
        message: err instanceof ApiError ? err.message : "Could not ingest job.",
        traceId: err instanceof ApiError ? err.traceId : undefined,
      });
    } finally {
      setBusy(false);
    }
  }

  async function handleImportUrl(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setFeedback(null);
    try {
      const imported = await jobsApi.importUrl({ url: importUrl.trim(), auto_decode: true });
      setImportUrl("");
      setSavedJobs(await jobsApi.list());
      setTab("saved");
      await inspectJob(imported.id, true);
      setFeedback({ variant: "success", message: `Imported "${imported.title}".` });
    } catch (err) {
      setFeedback({
        variant: "error",
        message: err instanceof ApiError ? err.message : "URL import failed.",
        traceId: err instanceof ApiError ? err.traceId : undefined,
      });
    } finally {
      setBusy(false);
    }
  }

  async function handleTrackActiveJob() {
    if (!activeJob) return;
    setBusy(true);
    setFeedback(null);
    try {
      const tracked = await applicationsApi.create({
        job_posting_id: activeJob.id,
        profile_id: selectedProfileId || undefined,
        resume_id: selectedResumeId || undefined,
        status: "saved",
      });
      setFeedback({
        variant: "success",
        message: `Tracked "${tracked.role_title}" in Smart Application Tracker (${tracked.status}).`,
      });
    } catch (err) {
      setFeedback({
        variant: "error",
        message: err instanceof ApiError ? err.message : "Failed to track job.",
      });
    } finally {
      setBusy(false);
    }
  }

  async function handleCreateManual(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setFeedback(null);
    try {
      const created = await jobsApi.createManual({
        title: manualTitle.trim(),
        company: manualCompany.trim(),
        location: manualLocation.trim(),
        work_mode: manualWorkMode,
        employment_type: manualEmpType,
        raw_description: manualDesc.trim(),
        apply_url: manualApplyUrl.trim(),
        auto_decode: true,
      });
      setManualTitle("");
      setManualCompany("");
      setManualDesc("");
      setManualApplyUrl("");
      setSavedJobs(await jobsApi.list());
      setTab("saved");
      await inspectJob(created.id, true);
      setFeedback({ variant: "success", message: `Added & decoded "${created.title}".` });
    } catch (err) {
      setFeedback({
        variant: "error",
        message: err instanceof ApiError ? err.message : "Could not save job.",
        traceId: err instanceof ApiError ? err.traceId : undefined,
      });
    } finally {
      setBusy(false);
    }
  }

  async function handleDecodeAI() {
    if (!activeJob) return;
    setBusy(true);
    setFeedback(null);
    try {
      const dec = await jobsApi.decode(activeJob.id, true);
      setActiveJob({ ...activeJob, decoding: dec });
      setFeedback({
        variant: "success",
        message: dec.ai_notice || "JD decoding refreshed.",
      });
    } catch (err) {
      setFeedback({
        variant: "error",
        message: err instanceof ApiError ? err.message : "JD decode failed.",
        traceId: err instanceof ApiError ? err.traceId : undefined,
      });
    } finally {
      setBusy(false);
    }
  }

  async function handleLoadRecommendations() {
    setTab("recommendations");
    setBusy(true);
    setFeedback(null);
    try {
      const recs = await jobsApi.recommendations({
        profile_id: selectedProfileId || undefined,
        resume_id: selectedResumeId || undefined,
      });
      setRecommendations(recs);
    } catch (err) {
      setFeedback({
        variant: "error",
        message: err instanceof ApiError ? err.message : "Failed to score recommendations.",
        traceId: err instanceof ApiError ? err.traceId : undefined,
      });
    } finally {
      setBusy(false);
    }
  }

  async function handleCompare() {
    if (compareIds.length < 2) {
      setFeedback({ variant: "error", message: "Select 2 to 4 jobs to compare." });
      return;
    }
    setBusy(true);
    try {
      setCompareItems(
        await jobsApi.compare(compareIds, {
          profile_id: selectedProfileId || undefined,
          resume_id: selectedResumeId || undefined,
        })
      );
    } catch (err) {
      setFeedback({
        variant: "error",
        message: err instanceof ApiError ? err.message : "Comparison failed.",
      });
    } finally {
      setBusy(false);
    }
  }

  const filteredSavedJobs = savedJobs.filter((j) => {
    if (filterSavedOnly && !j.is_saved) return false;
    if (filterIndia && !j.is_india_friendly) return false;
    if (filterFresher && !j.is_fresher_friendly) return false;
    if (filterRemote && j.work_mode !== "remote") return false;
    if (filterQuery.trim()) {
      const q = filterQuery.trim().toLowerCase();
      return (
        j.title.toLowerCase().includes(q) ||
        j.company.toLowerCase().includes(q) ||
        j.location.toLowerCase().includes(q)
      );
    }
    return true;
  });

  if (loading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-10 w-72" />
        <Skeleton className="h-64" />
      </div>
    );
  }

  return (
    <div className="space-y-6 pb-16">
      {/* Header & Active Matching Context */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-semibold tracking-tight">
            <Briefcase className="h-6 w-6 text-violet-500" />
            Jobs Discovery &amp; JD Decoder
          </h1>
          <p className="mt-1 text-sm text-zinc-600 dark:text-zinc-400">
            Discover verified openings, decode requirements safely, and score compatibility against
            your profile &amp; resume evidence.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {profiles.length > 0 && (
            <select
              aria-label="Match Profile"
              value={selectedProfileId}
              onChange={(e) => setSelectedProfileId(e.target.value)}
              className="rounded-lg border border-zinc-200 bg-white px-2.5 py-1.5 text-xs dark:border-white/10 dark:bg-[#111116]"
            >
              {profiles.map((p) => (
                <option key={p.id} value={p.id}>
                  Profile: {p.name}
                </option>
              ))}
            </select>
          )}
          {resumes.length > 0 && (
            <select
              aria-label="Match Resume"
              value={selectedResumeId}
              onChange={(e) => setSelectedResumeId(e.target.value)}
              className="rounded-lg border border-zinc-200 bg-white px-2.5 py-1.5 text-xs dark:border-white/10 dark:bg-[#111116]"
            >
              {resumes.map((r) => (
                <option key={r.id} value={r.id}>
                  Resume: {r.title}
                </option>
              ))}
            </select>
          )}
        </div>
      </div>

      {feedback && (
        <Alert variant={feedback.variant} message={feedback.message} traceId={feedback.traceId} />
      )}

      {/* Navigation Tabs */}
      <div className="flex flex-wrap gap-2">
        <Button
          size="sm"
          variant={tab === "discover" ? "primary" : "outline"}
          onClick={() => setTab("discover")}
        >
          <Globe className="h-4 w-4" />
          Discover Real Jobs
        </Button>
        <Button
          size="sm"
          variant={tab === "import" ? "primary" : "outline"}
          onClick={() => setTab("import")}
        >
          <Plus className="h-4 w-4" />
          Paste JD / Import URL
        </Button>
        <Button
          size="sm"
          variant={tab === "saved" ? "primary" : "outline"}
          onClick={() => setTab("saved")}
        >
          <Bookmark className="h-4 w-4" />
          My Jobs ({savedJobs.length})
        </Button>
        <Button
          size="sm"
          variant={tab === "recommendations" ? "primary" : "outline"}
          onClick={() => void handleLoadRecommendations()}
        >
          <Sparkles className="h-4 w-4" />
          Recommendations
        </Button>
      </div>

      {/* TAB 1: REAL JOB DISCOVERY */}
      {tab === "discover" && (
        <div className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>Live Public Job Discovery</CardTitle>
              <CardDescription>
                Queries keyless public feeds (Remotive, Arbeitnow, Greenhouse, Lever) — never
                fabricating vacancies.
              </CardDescription>
            </CardHeader>
            <form onSubmit={(e) => void handleDiscover(e)} className="space-y-3">
              <div className="flex flex-wrap gap-2">
                <Input
                  placeholder="Keyword (e.g. Python, Backend, Intern, React)"
                  value={discQuery}
                  onChange={(e) => setDiscQuery(e.target.value)}
                  className="flex-1"
                />
                <Button type="submit" disabled={busy}>
                  <Search className="h-4 w-4" />
                  {busy ? "Searching..." : "Search Public Boards"}
                </Button>
              </div>
              <div className="flex flex-wrap gap-4 text-xs text-zinc-600 dark:text-zinc-400">
                <label className="flex items-center gap-1.5">
                  <input
                    type="checkbox"
                    checked={discIndia}
                    onChange={(e) => setDiscIndia(e.target.checked)}
                    className="accent-violet-600"
                  />
                  India / APAC / Remote friendly
                </label>
                <label className="flex items-center gap-1.5">
                  <input
                    type="checkbox"
                    checked={discFresher}
                    onChange={(e) => setDiscFresher(e.target.checked)}
                    className="accent-violet-600"
                  />
                  Freshers &amp; Internships only
                </label>
                <label className="flex items-center gap-1.5">
                  <input
                    type="checkbox"
                    checked={discRemote}
                    onChange={(e) => setDiscRemote(e.target.checked)}
                    className="accent-violet-600"
                  />
                  Remote only
                </label>
                {(["remotive", "arbeitnow", "greenhouse", "lever"] as const).map((src) => (
                  <label key={src} className="flex items-center gap-1 capitalize">
                    <input
                      type="checkbox"
                      checked={discSources.includes(src)}
                      onChange={(e) =>
                        setDiscSources((prev) =>
                          e.target.checked ? [...prev, src] : prev.filter((x) => x !== src)
                        )
                      }
                      className="accent-violet-600"
                    />
                    {src}
                  </label>
                ))}
              </div>
            </form>

            {providerStatuses.length > 0 && (
              <div className="mt-4 flex flex-wrap gap-2">
                {providerStatuses.map((ps) => (
                  <Badge
                    key={ps.provider}
                    tone={
                      ps.status === "ok" || ps.status === "cached" ? "emerald" : "amber"
                    }
                  >
                    {ps.provider}: {ps.status} ({ps.count})
                  </Badge>
                ))}
              </div>
            )}
          </Card>

          <div className="grid gap-3 md:grid-cols-2">
            {discResults.map((item) => (
              <Card key={item.dedupe_hash} className="space-y-2.5">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <h3 className="font-semibold">{item.title}</h3>
                    <p className="text-xs text-zinc-500">
                      {item.company} · {item.location || "Remote / Flexible"}
                    </p>
                  </div>
                  <Badge tone="blue">{item.source_attribution}</Badge>
                </div>
                <div className="flex flex-wrap gap-1.5">
                  <Badge tone="violet">{item.freshness_label}</Badge>
                  <Badge tone="emerald">{item.work_mode}</Badge>
                  {item.is_india_friendly && <Badge tone="emerald">India Friendly</Badge>}
                  {item.is_fresher_friendly && <Badge tone="violet">Fresher/Intern</Badge>}
                </div>
                <p className="line-clamp-2 text-xs text-zinc-600 dark:text-zinc-400">
                  {item.description}
                </p>
                <div className="flex items-center justify-between pt-1">
                  {item.apply_url && (
                    <a
                      href={item.apply_url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 text-xs text-blue-500 hover:underline"
                    >
                      Source Link <ExternalLink className="h-3 w-3" />
                    </a>
                  )}
                  <Button
                    size="sm"
                    onClick={() => void handleIngestAndMatch(item)}
                    disabled={busy}
                  >
                    Save, Decode &amp; Match
                  </Button>
                </div>
              </Card>
            ))}
          </div>
        </div>
      )}

      {/* TAB 2: PASTE JD / SSRF SAFE URL IMPORT */}
      {tab === "import" && (
        <div className="grid gap-4 lg:grid-cols-2">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Link2 className="h-4 w-4 text-blue-500" />
                Secure Job URL Import
              </CardTitle>
              <CardDescription>
                SSRF-hardened importer extracting JSON-LD / HTML job pages (private/local IPs
                blocked).
              </CardDescription>
            </CardHeader>
            <form onSubmit={(e) => void handleImportUrl(e)} className="space-y-3">
              <Input
                type="url"
                placeholder="https://boards.greenhouse.io/company/jobs/12345"
                value={importUrl}
                onChange={(e) => setImportUrl(e.target.value)}
                required
              />
              <Button type="submit" disabled={busy}>
                {busy ? "Importing..." : "Fetch, Sanitize & Decode"}
              </Button>
            </form>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Paste Job Description Manually</CardTitle>
              <CardDescription>
                Ideal for campus placement portals, PDFs, emails, or WhatsApp internship postings.
              </CardDescription>
            </CardHeader>
            <form onSubmit={(e) => void handleCreateManual(e)} className="space-y-3">
              <div className="grid gap-2 sm:grid-cols-2">
                <Input
                  placeholder="Job Title *"
                  value={manualTitle}
                  onChange={(e) => setManualTitle(e.target.value)}
                  required
                />
                <Input
                  placeholder="Company"
                  value={manualCompany}
                  onChange={(e) => setManualCompany(e.target.value)}
                />
              </div>
              <div className="grid gap-2 sm:grid-cols-3">
                <Input
                  placeholder="Location"
                  value={manualLocation}
                  onChange={(e) => setManualLocation(e.target.value)}
                />
                <select
                  value={manualWorkMode}
                  onChange={(e) =>
                    setManualWorkMode(e.target.value as "remote" | "hybrid" | "onsite" | "unknown")
                  }
                  className="rounded-lg border border-zinc-200 bg-white px-2.5 py-2 text-xs dark:border-white/10 dark:bg-[#111116]"
                >
                  <option value="remote">Remote</option>
                  <option value="hybrid">Hybrid</option>
                  <option value="onsite">Onsite</option>
                  <option value="unknown">Flexible</option>
                </select>
                <select
                  value={manualEmpType}
                  onChange={(e) =>
                    setManualEmpType(e.target.value as "internship" | "full_time" | "contract")
                  }
                  className="rounded-lg border border-zinc-200 bg-white px-2.5 py-2 text-xs dark:border-white/10 dark:bg-[#111116]"
                >
                  <option value="internship">Internship</option>
                  <option value="full_time">Full-time</option>
                  <option value="contract">Contract</option>
                </select>
              </div>
              <Input
                placeholder="Apply URL (optional)"
                value={manualApplyUrl}
                onChange={(e) => setManualApplyUrl(e.target.value)}
              />
              <Textarea
                placeholder="Paste full job description (requirements, responsibilities, stipend/CTC if stated)..."
                value={manualDesc}
                onChange={(e) => setManualDesc(e.target.value)}
                rows={5}
                required
              />
              <Button type="submit" disabled={busy}>
                <Plus className="h-4 w-4" />
                Save, Decode &amp; Score Match
              </Button>
            </form>
          </Card>
        </div>
      )}

      {/* TAB 3: SAVED & MATCHED JOBS + DETAIL / COMPARE */}
      {tab === "saved" && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center gap-3">
            <Input
              placeholder="Filter saved jobs..."
              value={filterQuery}
              onChange={(e) => setFilterQuery(e.target.value)}
              className="max-w-xs"
            />
            <label className="flex items-center gap-1.5 text-xs">
              <input
                type="checkbox"
                checked={filterSavedOnly}
                onChange={(e) => setFilterSavedOnly(e.target.checked)}
                className="accent-violet-600"
              />
              Bookmarked only
            </label>
            <label className="flex items-center gap-1.5 text-xs">
              <input
                type="checkbox"
                checked={filterIndia}
                onChange={(e) => setFilterIndia(e.target.checked)}
                className="accent-violet-600"
              />
              India
            </label>
            <label className="flex items-center gap-1.5 text-xs">
              <input
                type="checkbox"
                checked={filterFresher}
                onChange={(e) => setFilterFresher(e.target.checked)}
                className="accent-violet-600"
              />
              Fresher/Intern
            </label>
            <label className="flex items-center gap-1.5 text-xs">
              <input
                type="checkbox"
                checked={filterRemote}
                onChange={(e) => setFilterRemote(e.target.checked)}
                className="accent-violet-600"
              />
              Remote
            </label>
            {compareIds.length >= 2 && (
              <Button size="sm" variant="secondary" onClick={() => void handleCompare()}>
                <ArrowRightLeft className="h-3.5 w-3.5" />
                Compare Selected ({compareIds.length})
              </Button>
            )}
          </div>

          {compareItems.length >= 2 && (
            <Card className="overflow-x-auto">
              <CardTitle className="mb-3">Side-by-Side Comparison</CardTitle>
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-zinc-200 dark:border-white/10">
                    <th className="py-2 pr-3">Role / Company</th>
                    <th className="py-2 pr-3">Fit Score</th>
                    <th className="py-2 pr-3">Mode &amp; Location</th>
                    <th className="py-2 pr-3">Salary Info</th>
                    <th className="py-2 pr-3">Matched Skills</th>
                    <th className="py-2">Missing Skills</th>
                  </tr>
                </thead>
                <tbody>
                  {compareItems.map((c) => (
                    <tr key={c.id} className="border-b border-zinc-100 dark:border-white/5">
                      <td className="py-2 pr-3 font-medium">
                        {c.title} <span className="text-zinc-500">· {c.company}</span>
                      </td>
                      <td className="py-2 pr-3 font-semibold text-violet-500">
                        {c.compatibility_score}/100
                      </td>
                      <td className="py-2 pr-3">
                        {c.work_mode} · {c.location}
                      </td>
                      <td className="py-2 pr-3">{c.salary_info}</td>
                      <td className="py-2 pr-3 text-emerald-500">
                        {c.matched_requirements.join(", ") || "—"}
                      </td>
                      <td className="py-2 text-amber-500">
                        {c.missing_requirements.join(", ") || "None"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </Card>
          )}

          <div className="grid gap-5 lg:grid-cols-12">
            {/* Job List */}
            <div className="space-y-2.5 lg:col-span-5">
              {filteredSavedJobs.length === 0 ? (
                <Card className="text-xs text-zinc-500">
                  No jobs ingested yet. Search public feeds or paste a JD to begin.
                </Card>
              ) : (
                filteredSavedJobs.map((j) => (
                  <Card
                    key={j.id}
                    className={`cursor-pointer space-y-1.5 transition ${
                      activeJob?.id === j.id ? "border-violet-500 ring-1 ring-violet-500/40" : ""
                    }`}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex items-start gap-2">
                        <input
                          type="checkbox"
                          checked={compareIds.includes(j.id)}
                          onChange={(e) =>
                            setCompareIds((prev) =>
                              e.target.checked
                                ? [...prev.slice(-3), j.id]
                                : prev.filter((x) => x !== j.id)
                            )
                          }
                          className="mt-1 accent-violet-600"
                          aria-label={`Compare ${j.title}`}
                        />
                        <button
                          type="button"
                          onClick={() => void inspectJob(j.id, true)}
                          className="text-left"
                        >
                          <p className="text-sm font-semibold">{j.title}</p>
                          <p className="text-xs text-zinc-500">
                            {j.company || "Company unlisted"} · {j.location || j.work_mode}
                          </p>
                        </button>
                      </div>
                      {j.latest_match_score !== null && (
                        <Badge tone="violet">{j.latest_match_score}/100</Badge>
                      )}
                    </div>
                    <div className="flex flex-wrap items-center justify-between gap-2 pt-1 text-[11px] text-zinc-500">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <Badge tone="blue">{j.source}</Badge>
                        {j.last_viewed_at && (
                          <span className="inline-flex items-center gap-0.5">
                            <Clock className="h-3 w-3" /> Viewed
                          </span>
                        )}
                      </div>
                      <button
                        type="button"
                        aria-label={`Delete ${j.title}`}
                        onClick={() =>
                          void jobsApi.remove(j.id).then(async () => {
                            setSavedJobs(await jobsApi.list());
                            if (activeJob?.id === j.id) setActiveJob(null);
                          })
                        }
                        className="text-rose-500 hover:underline"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </Card>
                ))
              )}
            </div>

            {/* Active Inspector: JD Decoder + Explainable Match */}
            <div className="space-y-4 lg:col-span-7">
              {activeJob ? (
                <>
                  {activeMatch && (
                    <Card className="cp-glass space-y-3">
                      <div className="flex flex-wrap items-start justify-between gap-3">
                        <div>
                          <h2 className="text-lg font-semibold">{activeJob.title}</h2>
                          <p className="text-xs font-medium text-amber-600 dark:text-amber-400">
                            {activeMatch.score_disclaimer}
                          </p>
                          <p className="mt-0.5 text-[11px] text-zinc-500">
                            Embeddings: {activeMatch.embedding_model} · pgvector:{" "}
                            {activeMatch.pgvector_used ? "SQL cosine" : "in-app cosine"}
                          </p>
                        </div>
                        <div className="rounded-xl border border-violet-500/30 bg-white/80 px-4 py-2 text-center dark:bg-[#111116]">
                          <p className="text-2xl font-bold text-violet-600 dark:text-violet-400">
                            {activeMatch.compatibility_score}
                            <span className="text-xs text-zinc-500">/100</span>
                          </p>
                          <p className="text-[10px] text-zinc-500">Estimated Match</p>
                        </div>
                      </div>

                      <div className="grid grid-cols-2 gap-2 text-xs sm:grid-cols-4">
                        <div className="rounded-lg bg-white/60 p-2 dark:bg-[#111116]/70">
                          Skills: <strong>{activeMatch.skill_overlap_score}%</strong>
                        </div>
                        <div className="rounded-lg bg-white/60 p-2 dark:bg-[#111116]/70">
                          Semantic: <strong>{activeMatch.semantic_similarity_score}%</strong>
                        </div>
                        <div className="rounded-lg bg-white/60 p-2 dark:bg-[#111116]/70">
                          Experience: <strong>{activeMatch.experience_alignment_score}%</strong>
                        </div>
                        <div className="rounded-lg bg-white/60 p-2 dark:bg-[#111116]/70">
                          Preferences: <strong>{activeMatch.preference_fit_score}%</strong>
                        </div>
                      </div>

                      <div className="flex flex-wrap gap-1.5 text-xs">
                        {activeMatch.matched_requirements.map((req) => (
                          <Badge key={req} tone="emerald">
                            <CheckCircle2 className="h-3 w-3" /> {req}
                          </Badge>
                        ))}
                        {activeMatch.missing_requirements.map((req) => (
                          <Badge key={req} tone="amber">
                            Missing: {req}
                          </Badge>
                        ))}
                      </div>

                      {activeMatch.improvement_suggestions.length > 0 && (
                        <div className="space-y-1 text-xs text-zinc-700 dark:text-zinc-300">
                          {activeMatch.improvement_suggestions.map((s, idx) => (
                            <p key={idx}>• {s}</p>
                          ))}
                        </div>
                      )}

                      <div className="flex flex-wrap gap-2 pt-1">
                        <Button
                          size="sm"
                          onClick={() => void handleTrackActiveJob()}
                          disabled={busy}
                        >
                          <Bookmark className="h-3.5 w-3.5" /> Track in Pipeline
                        </Button>
                        <Link href={`/copilot?jobId=${activeJob.id}`}>
                          <Button size="sm" variant="secondary">
                            Draft Cover Letter &amp; Outreach
                          </Button>
                        </Link>
                        <Link
                          href={selectedResumeId ? `/ats?resumeId=${selectedResumeId}` : "/ats"}
                        >
                          <Button size="sm" variant="outline">
                            Run Detailed ATS Check
                          </Button>
                        </Link>
                        <Link href="/resumes">
                          <Button size="sm" variant="outline">
                            Tailor Resume
                          </Button>
                        </Link>
                      </div>
                    </Card>
                  )}

                  {activeJob.decoding && (
                    <Card className="space-y-3 text-xs">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <CardTitle>Decoded JD Breakdown</CardTitle>
                        <div className="flex items-center gap-2">
                          <Badge tone="blue">{activeJob.decoding.decode_method}</Badge>
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={() => void handleDecodeAI()}
                            disabled={busy}
                          >
                            <Sparkles className="h-3.5 w-3.5" />
                            Enrich with Gemini AI
                          </Button>
                        </div>
                      </div>
                      <div className="grid gap-2 sm:grid-cols-2">
                        <div>
                          <p className="font-semibold">Eligibility</p>
                          <p className="text-zinc-600 dark:text-zinc-400">
                            {activeJob.decoding.eligibility_summary}
                          </p>
                        </div>
                        <div>
                          <p className="font-semibold">Salary / Stipend</p>
                          <p className="text-zinc-600 dark:text-zinc-400">
                            {activeJob.decoding.salary_info}
                          </p>
                        </div>
                      </div>
                      {activeJob.decoding.terminology_explained.length > 0 && (
                        <div>
                          <p className="mb-1 font-semibold">Terminology Explained</p>
                          <div className="space-y-1">
                            {activeJob.decoding.terminology_explained.map((t, i) => (
                              <p key={i} className="text-zinc-600 dark:text-zinc-400">
                                <strong>{t.term}:</strong> {t.plain_english}
                              </p>
                            ))}
                          </div>
                        </div>
                      )}
                      {activeJob.decoding.interview_topics.length > 0 && (
                        <div>
                          <p className="mb-1 font-semibold">Recommended Interview Prep Topics</p>
                          <div className="flex flex-wrap gap-1.5">
                            {activeJob.decoding.interview_topics.map((t, i) => (
                              <Badge key={i} tone="violet">
                                {t}
                              </Badge>
                            ))}
                          </div>
                        </div>
                      )}
                      {activeJob.decoding.red_flags.length > 0 && (
                        <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-2 text-amber-600 dark:text-amber-400">
                          <p className="flex items-center gap-1 font-semibold">
                            <AlertTriangle className="h-3.5 w-3.5" /> Cautionary Signals
                          </p>
                          {activeJob.decoding.red_flags.map((rf, i) => (
                            <p key={i}>• {rf}</p>
                          ))}
                        </div>
                      )}
                    </Card>
                  )}
                </>
              ) : (
                <Card className="text-xs text-zinc-500">
                  Select any saved or discovered job on the left to inspect its decoded JD &amp;
                  match score.
                </Card>
              )}
            </div>
          </div>
        </div>
      )}

      {/* TAB 4: PERSONALIZED RECOMMENDATIONS */}
      {tab === "recommendations" && (
        <div className="grid gap-3 md:grid-cols-2">
          {recommendations.length === 0 ? (
            <Card className="text-xs text-zinc-500">
              No recommendations yet — save or discover jobs first, then return here.
            </Card>
          ) : (
            recommendations.map((rec) => (
              <Card key={rec.job.id} className="space-y-2">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <h3 className="font-semibold">{rec.job.title}</h3>
                    <p className="text-xs text-zinc-500">
                      {rec.job.company} · {rec.job.location}
                    </p>
                  </div>
                  <Badge tone="violet">{rec.match.compatibility_score}/100</Badge>
                </div>
                <p className="text-[11px] text-amber-600 dark:text-amber-400">
                  {rec.match.score_disclaimer}
                </p>
                <div className="flex flex-wrap gap-1.5">
                  {rec.match.matched_requirements.slice(0, 5).map((s) => (
                    <Badge key={s} tone="emerald">
                      {s}
                    </Badge>
                  ))}
                  {rec.match.missing_requirements.slice(0, 3).map((s) => (
                    <Badge key={s} tone="amber">
                      Missing: {s}
                    </Badge>
                  ))}
                </div>
                <Button
                  size="sm"
                  variant="secondary"
                  onClick={() => {
                    setTab("saved");
                    void inspectJob(rec.job.id, false);
                  }}
                >
                  Open Match Details
                </Button>
              </Card>
            ))
          )}
        </div>
      )}
    </div>
  );
}
