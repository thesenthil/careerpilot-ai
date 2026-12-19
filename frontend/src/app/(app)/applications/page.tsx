"use client";

import {
  Calendar,
  Download,
  ExternalLink,
  KanbanSquare,
  MessageSquare,
  Mic,
  Plus,
  Search,
  Sparkles,
  Table2,
  Trash2,
} from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useMemo, useState } from "react";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Textarea } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import {
  APPLICATION_STATUS_META,
  applicationsApi,
  type ApplicationAnalytics,
  type ApplicationRecord,
  type ApplicationStatus,
} from "@/lib/api/applications";
import { ApiError } from "@/lib/api/client";
import { copilotApi, type CopilotDocument } from "@/lib/api/copilot";
import { resumesApi, type ResumeSummary } from "@/lib/api/resumes";

type ViewMode = "kanban" | "table";

function toDateInputValue(iso: string | null): string {
  if (!iso) return "";
  return iso.slice(0, 10);
}

function toIsoStartOfDay(dateStr: string): string | null {
  if (!dateStr.trim()) return null;
  return `${dateStr.trim()}T10:00:00Z`;
}

export default function ApplicationsPage() {
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [viewMode, setViewMode] = useState<ViewMode>("kanban");

  const [applications, setApplications] = useState<ApplicationRecord[]>([]);
  const [analytics, setAnalytics] = useState<ApplicationAnalytics | null>(null);
  const [resumes, setResumes] = useState<ResumeSummary[]>([]);
  const [selectedApp, setSelectedApp] = useState<ApplicationRecord | null>(null);
  const [linkedDrafts, setLinkedDrafts] = useState<CopilotDocument[]>([]);

  const [searchQuery, setSearchQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState<string>("");
  const [draggedAppId, setDraggedAppId] = useState<string | null>(null);

  // Add manual application toggle & form
  const [showAddForm, setShowAddForm] = useState(false);
  const [newCompany, setNewCompany] = useState("");
  const [newRole, setNewRole] = useState("");
  const [newLocation, setNewLocation] = useState("");
  const [newUrl, setNewUrl] = useState("");
  const [newStatus, setNewStatus] = useState<ApplicationStatus>("saved");

  // Detail editor state
  const [editResumeId, setEditResumeId] = useState("");
  const [editAppliedDate, setEditAppliedDate] = useState("");
  const [editInterviewDate, setEditInterviewDate] = useState("");
  const [editFollowUpDate, setEditFollowUpDate] = useState("");
  const [editNotes, setEditNotes] = useState("");
  const [statusNote, setStatusNote] = useState("");

  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const selectApplication = useCallback(async (app: ApplicationRecord) => {
    setSelectedApp(app);
    setEditResumeId(app.resume_id ?? "");
    setEditAppliedDate(toDateInputValue(app.applied_at));
    setEditInterviewDate(toDateInputValue(app.interview_at));
    setEditFollowUpDate(toDateInputValue(app.follow_up_at));
    setEditNotes(app.notes ?? "");
    setStatusNote("");
    try {
      const docs = await copilotApi.list(
        app.job_posting_id
          ? { job_posting_id: app.job_posting_id }
          : { application_id: app.id }
      );
      setLinkedDrafts(docs);
    } catch {
      setLinkedDrafts([]);
    }
  }, []);

  const reload = useCallback(async () => {
    try {
      setLoading(true);
      const [apps, stats, resList] = await Promise.all([
        applicationsApi.list(),
        applicationsApi.analytics(),
        resumesApi.list(),
      ]);
      setApplications(apps);
      setAnalytics(stats);
      setResumes(resList);

      if (apps.length > 0) {
        const currentStillExists = selectedApp
          ? apps.find((a) => a.id === selectedApp.id) ?? apps[0]
          : apps[0];
        await selectApplication(currentStillExists);
      } else {
        setSelectedApp(null);
        setLinkedDrafts([]);
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load Application Tracker.");
    } finally {
      setLoading(false);
    }
  }, [selectApplication, selectedApp]);

  useEffect(() => {
    void reload();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const filteredApps = useMemo(() => {
    return applications.filter((a) => {
      if (statusFilter && a.status !== statusFilter) return false;
      if (searchQuery.trim()) {
        const q = searchQuery.toLowerCase();
        const hay = `${a.company_name} ${a.role_title} ${a.location} ${a.notes}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }, [applications, searchQuery, statusFilter]);

  async function refreshAll(targetId?: string) {
    const [apps, stats] = await Promise.all([
      applicationsApi.list(),
      applicationsApi.analytics(),
    ]);
    setApplications(apps);
    setAnalytics(stats);
    const chosen = (targetId ? apps.find((a) => a.id === targetId) : selectedApp ? apps.find((a) => a.id === selectedApp.id) : apps[0]) ?? apps[0] ?? null;
    if (chosen) {
      await selectApplication(chosen);
    } else {
      setSelectedApp(null);
      setLinkedDrafts([]);
    }
  }

  async function handleCreateManual(e: React.FormEvent) {
    e.preventDefault();
    if (!newCompany.trim() || !newRole.trim()) return;
    setBusy(true);
    setError(null);
    setMessage(null);
    try {
      const created = await applicationsApi.create({
        company_name: newCompany.trim(),
        role_title: newRole.trim(),
        location: newLocation.trim(),
        job_url: newUrl.trim(),
        status: newStatus,
      });
      setNewCompany("");
      setNewRole("");
      setNewLocation("");
      setNewUrl("");
      setShowAddForm(false);
      await refreshAll(created.id);
      setMessage(`Tracked "${created.role_title}" at ${created.company_name}.`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not create application.");
    } finally {
      setBusy(false);
    }
  }

  async function handleMoveStatus(appId: string, nextStatus: ApplicationStatus, note = "") {
    setBusy(true);
    setError(null);
    setMessage(null);
    try {
      const updated = await applicationsApi.changeStatus(appId, {
        status: nextStatus,
        note: note.trim() || `Moved to ${nextStatus}`,
      });
      await refreshAll(updated.id);
      setMessage(`Moved "${updated.role_title}" to ${updated.status}.`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to update pipeline status.");
    } finally {
      setBusy(false);
    }
  }

  async function handleSaveDetails() {
    if (!selectedApp) return;
    setBusy(true);
    setError(null);
    setMessage(null);
    try {
      const updated = await applicationsApi.update(selectedApp.id, {
        resume_id: editResumeId || null,
        applied_at: toIsoStartOfDay(editAppliedDate),
        interview_at: toIsoStartOfDay(editInterviewDate),
        follow_up_at: toIsoStartOfDay(editFollowUpDate),
        notes: editNotes,
      });
      await refreshAll(updated.id);
      setMessage("Saved application dates, resume attachment, and notes.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save application updates.");
    } finally {
      setBusy(false);
    }
  }

  async function handleDelete(appId: string) {
    setBusy(true);
    setError(null);
    try {
      await applicationsApi.remove(appId);
      await refreshAll();
      setMessage("Application removed from tracker.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to delete application.");
    } finally {
      setBusy(false);
    }
  }

  async function handleExportCsv() {
    setBusy(true);
    setError(null);
    try {
      const fname = await applicationsApi.exportCsv();
      setMessage(`Downloaded ${fname}.`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "CSV export failed.");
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
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-semibold tracking-tight">Smart Application Tracker</h1>
            <Badge tone="violet">Phase 3 · Pipeline &amp; Funnel</Badge>
          </div>
          <p className="mt-1 text-sm text-zinc-600 dark:text-zinc-400">
            Track real opportunities across Kanban stages, attach resume versions, schedule
            interviews &amp; follow-ups, and launch AI Application Copilot drafts.
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <Link href="/copilot">
            <Button size="sm" variant="outline">
              <Sparkles className="h-4 w-4" /> AI Copilot Studio
            </Button>
          </Link>
          <Button size="sm" variant="outline" onClick={() => void handleExportCsv()} disabled={busy}>
            <Download className="h-4 w-4" /> Export CSV
          </Button>
          <Button size="sm" onClick={() => setShowAddForm((prev) => !prev)}>
            <Plus className="h-4 w-4" /> Track Role
          </Button>
        </div>
      </div>

      {error && <Alert variant="error" title="Tracker Notice" message={error} />}
      {message && <Alert variant="success" title="Application Tracker" message={message} />}

      {/* Analytics KPI Strip */}
      {analytics && (
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          <Card className="p-4">
            <p className="text-xs text-zinc-500">Total Tracked</p>
            <p className="mt-1 text-2xl font-bold">{analytics.total_applications}</p>
          </Card>
          <Card className="p-4">
            <p className="text-xs text-zinc-500">Active Pipeline</p>
            <p className="mt-1 text-2xl font-bold text-violet-600 dark:text-violet-400">
              {analytics.active_applications}
            </p>
          </Card>
          <Card className="p-4">
            <p className="text-xs text-zinc-500">Upcoming Interviews</p>
            <p className="mt-1 text-2xl font-bold text-emerald-600 dark:text-emerald-400">
              {analytics.upcoming_interviews}
            </p>
          </Card>
          <Card className="p-4">
            <p className="text-xs text-zinc-500">Follow-ups Scheduled</p>
            <p className="mt-1 text-2xl font-bold text-amber-600 dark:text-amber-400">
              {analytics.pending_follow_ups}
            </p>
          </Card>
          <Card className="p-4">
            <p className="text-xs text-zinc-500">Interview Conversion</p>
            <p className="mt-1 text-2xl font-bold">{analytics.interview_rate_pct}%</p>
          </Card>
        </div>
      )}

      {/* Manual Add Drawer */}
      {showAddForm && (
        <Card className="cp-glass space-y-3">
          <CardHeader className="p-0">
            <CardTitle>Add Role to Pipeline</CardTitle>
            <CardDescription>
              Log a manual job application or ingest one directly from Jobs Discovery.
            </CardDescription>
          </CardHeader>
          <form onSubmit={(e) => void handleCreateManual(e)} className="grid gap-3 md:grid-cols-5">
            <Input
              required
              placeholder="Role Title *"
              value={newRole}
              onChange={(e) => setNewRole(e.target.value)}
            />
            <Input
              required
              placeholder="Company Name *"
              value={newCompany}
              onChange={(e) => setNewCompany(e.target.value)}
            />
            <Input
              placeholder="Location (e.g. Bengaluru)"
              value={newLocation}
              onChange={(e) => setNewLocation(e.target.value)}
            />
            <select
              value={newStatus}
              onChange={(e) => setNewStatus(e.target.value as ApplicationStatus)}
              className="rounded-lg border border-zinc-200 bg-white px-3 py-2 text-xs dark:border-[#2A2A35] dark:bg-[#111116]"
            >
              {APPLICATION_STATUS_META.map((s) => (
                <option key={s.value} value={s.value}>
                  {s.label}
                </option>
              ))}
            </select>
            <div className="flex gap-2">
              <Button type="submit" disabled={busy} className="w-full">
                Save
              </Button>
            </div>
            <Input
              placeholder="Posting URL (optional)"
              value={newUrl}
              onChange={(e) => setNewUrl(e.target.value)}
              className="md:col-span-5"
            />
          </form>
        </Card>
      )}

      {/* Controls Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-3.5 w-3.5 text-zinc-400" />
            <Input
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Filter company, role, notes..."
              className="w-56 pl-8 text-xs"
            />
          </div>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            aria-label="Filter by pipeline stage"
            className="rounded-lg border border-zinc-200 bg-white px-3 py-2 text-xs dark:border-[#2A2A35] dark:bg-[#111116]"
          >
            <option value="">All Stages</option>
            {APPLICATION_STATUS_META.map((s) => (
              <option key={s.value} value={s.value}>
                {s.label}
              </option>
            ))}
          </select>
        </div>

        <div className="inline-flex rounded-lg border border-zinc-200 p-0.5 dark:border-[#2A2A35]">
          <button
            type="button"
            onClick={() => setViewMode("kanban")}
            className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-medium ${
              viewMode === "kanban"
                ? "bg-violet-600 text-white"
                : "text-zinc-600 dark:text-zinc-400"
            }`}
          >
            <KanbanSquare className="h-3.5 w-3.5" /> Kanban Board
          </button>
          <button
            type="button"
            onClick={() => setViewMode("table")}
            className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-medium ${
              viewMode === "table"
                ? "bg-violet-600 text-white"
                : "text-zinc-600 dark:text-zinc-400"
            }`}
          >
            <Table2 className="h-3.5 w-3.5" /> Table View
          </button>
        </div>
      </div>

      {/* Kanban or Table View */}
      {filteredApps.length === 0 ? (
        <Card className="p-8 text-center text-sm text-zinc-500">
          No applications tracked yet. Discover real jobs on{" "}
          <Link href="/jobs" className="font-medium text-violet-600 underline">
            AI Job Matching
          </Link>{" "}
          or click <strong>Track Role</strong> above.
        </Card>
      ) : viewMode === "kanban" ? (
        <div className="flex gap-3 overflow-x-auto pb-3">
          {APPLICATION_STATUS_META.map((col) => {
            const colItems = filteredApps.filter((a) => a.status === col.value);
            return (
              <div
                key={col.value}
                onDragOver={(e) => e.preventDefault()}
                onDrop={() => {
                  if (draggedAppId) {
                    void handleMoveStatus(draggedAppId, col.value);
                    setDraggedAppId(null);
                  }
                }}
                className="flex min-w-[250px] flex-1 flex-col rounded-xl border border-zinc-200/80 bg-zinc-50/70 p-2.5 dark:border-[#2A2A35] dark:bg-[#111116]/60"
              >
                <div className="mb-2.5 flex items-center justify-between px-1">
                  <Badge tone={col.tone}>{col.label}</Badge>
                  <span className="text-xs font-semibold text-zinc-500">{colItems.length}</span>
                </div>

                <div className="space-y-2">
                  {colItems.map((item) => (
                    <Card
                      key={item.id}
                      draggable
                      onDragStart={() => setDraggedAppId(item.id)}
                      onClick={() => void selectApplication(item)}
                      className={`cursor-pointer space-y-2 p-3 transition ${
                        selectedApp?.id === item.id
                          ? "border-violet-500 ring-1 ring-violet-500/40"
                          : "hover:border-violet-400/50"
                      }`}
                    >
                      <div>
                        <p className="text-xs font-semibold">{item.role_title}</p>
                        <p className="text-[11px] text-zinc-500">{item.company_name}</p>
                      </div>

                      <div className="flex flex-wrap items-center gap-1.5 text-[10px] text-zinc-500">
                        {item.interview_at && (
                          <span className="inline-flex items-center gap-0.5 text-emerald-600 dark:text-emerald-400">
                            <Calendar className="h-3 w-3" /> {toDateInputValue(item.interview_at)}
                          </span>
                        )}
                        {item.document_count > 0 && (
                          <Badge tone="violet">{item.document_count} drafts</Badge>
                        )}
                      </div>

                      <select
                        value={item.status}
                        onClick={(e) => e.stopPropagation()}
                        onChange={(e) =>
                          void handleMoveStatus(item.id, e.target.value as ApplicationStatus)
                        }
                        aria-label={`Change status for ${item.role_title}`}
                        className="w-full rounded-md border border-zinc-200 bg-white px-2 py-1 text-[11px] dark:border-[#2A2A35] dark:bg-[#181820]"
                      >
                        {APPLICATION_STATUS_META.map((s) => (
                          <option key={s.value} value={s.value}>
                            Stage: {s.label}
                          </option>
                        ))}
                      </select>
                    </Card>
                  ))}
                </div>
              </div>
            );
          })}
        </div>
      ) : (
        <Card className="overflow-x-auto p-0">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-zinc-200 bg-zinc-50/70 dark:border-[#2A2A35] dark:bg-[#111116]">
              <tr>
                <th className="px-4 py-3 font-semibold">Role</th>
                <th className="px-4 py-3 font-semibold">Company</th>
                <th className="px-4 py-3 font-semibold">Stage</th>
                <th className="px-4 py-3 font-semibold">Interview</th>
                <th className="px-4 py-3 font-semibold">Follow-up</th>
                <th className="px-4 py-3 font-semibold">Drafts</th>
                <th className="px-4 py-3 font-semibold">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-zinc-200 dark:divide-[#2A2A35]">
              {filteredApps.map((a) => (
                <tr
                  key={a.id}
                  onClick={() => void selectApplication(a)}
                  className={`cursor-pointer transition hover:bg-zinc-50 dark:hover:bg-white/5 ${
                    selectedApp?.id === a.id ? "bg-violet-500/5" : ""
                  }`}
                >
                  <td className="px-4 py-3 font-medium">{a.role_title}</td>
                  <td className="px-4 py-3 text-zinc-500">{a.company_name}</td>
                  <td className="px-4 py-3">
                    <select
                      value={a.status}
                      onClick={(e) => e.stopPropagation()}
                      onChange={(e) =>
                        void handleMoveStatus(a.id, e.target.value as ApplicationStatus)
                      }
                      className="rounded-md border border-zinc-200 bg-white px-2 py-1 text-xs dark:border-[#2A2A35] dark:bg-[#181820]"
                    >
                      {APPLICATION_STATUS_META.map((s) => (
                        <option key={s.value} value={s.value}>
                          {s.label}
                        </option>
                      ))}
                    </select>
                  </td>
                  <td className="px-4 py-3">{toDateInputValue(a.interview_at) || "—"}</td>
                  <td className="px-4 py-3">{toDateInputValue(a.follow_up_at) || "—"}</td>
                  <td className="px-4 py-3">{a.document_count}</td>
                  <td className="px-4 py-3">
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        void handleDelete(a.id);
                      }}
                      className="text-rose-500 hover:underline"
                      aria-label={`Delete application ${a.role_title}`}
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}

      {/* Selected Application Inspector */}
      {selectedApp && (
        <Card className="cp-glass space-y-4">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <h2 className="text-lg font-semibold">{selectedApp.role_title}</h2>
                <Badge
                  tone={
                    APPLICATION_STATUS_META.find((s) => s.value === selectedApp.status)?.tone ??
                    "neutral"
                  }
                >
                  {selectedApp.status}
                </Badge>
              </div>
              <p className="text-xs text-zinc-500">
                {selectedApp.company_name}
                {selectedApp.location ? ` · ${selectedApp.location}` : ""}
              </p>
            </div>

            <div className="flex flex-wrap gap-2">
              {selectedApp.job_url && (
                <a href={selectedApp.job_url} target="_blank" rel="noreferrer">
                  <Button size="sm" variant="outline">
                    <ExternalLink className="h-3.5 w-3.5" /> Posting
                  </Button>
                </a>
              )}
              <Link
                href={
                  selectedApp.job_posting_id
                    ? `/copilot?applicationId=${selectedApp.id}&jobId=${selectedApp.job_posting_id}`
                    : `/copilot?applicationId=${selectedApp.id}`
                }
              >
                <Button size="sm">
                  <Sparkles className="h-3.5 w-3.5" /> Open Copilot for Role
                </Button>
              </Link>
              <Link
                href={`/interviews?tab=practice&applicationId=${selectedApp.id}${
                  selectedApp.job_posting_id ? `&jobId=${selectedApp.job_posting_id}` : ""
                }&role=${encodeURIComponent(selectedApp.role_title)}`}
              >
                <Button size="sm" variant="outline">
                  <MessageSquare className="h-3.5 w-3.5" /> Practice Interview
                </Button>
              </Link>
              <Link
                href={`/voice-interview?applicationId=${selectedApp.id}${
                  selectedApp.job_posting_id ? `&jobId=${selectedApp.job_posting_id}` : ""
                }&role=${encodeURIComponent(selectedApp.role_title)}`}
              >
                <Button size="sm" variant="outline">
                  <Mic className="h-3.5 w-3.5" /> Voice Mock
                </Button>
              </Link>
              <Button
                size="sm"
                variant="outline"
                onClick={() => void handleDelete(selectedApp.id)}
                disabled={busy}
              >
                <Trash2 className="h-3.5 w-3.5 text-rose-500" />
              </Button>
            </div>
          </div>

          {/* Pipeline Transition Bar */}
          <div className="flex flex-wrap items-center gap-2 rounded-xl border border-zinc-200 p-3 text-xs dark:border-[#2A2A35]">
            <Input
              placeholder="Optional status transition note (e.g. Recruiter screen scheduled)..."
              value={statusNote}
              onChange={(e) => setStatusNote(e.target.value)}
              className="flex-1 text-xs"
            />
            {APPLICATION_STATUS_META.map((st) => (
              <Button
                key={st.value}
                size="sm"
                variant={selectedApp.status === st.value ? "primary" : "outline"}
                onClick={() => void handleMoveStatus(selectedApp.id, st.value, statusNote)}
                disabled={busy || selectedApp.status === st.value}
              >
                {st.label}
              </Button>
            ))}
          </div>

          <div className="grid gap-4 md:grid-cols-4">
            <div>
              <label className="mb-1 block text-xs font-medium text-zinc-500">
                Attached Resume
              </label>
              <select
                value={editResumeId}
                onChange={(e) => setEditResumeId(e.target.value)}
                className="w-full rounded-lg border border-zinc-200 bg-white px-3 py-2 text-xs dark:border-[#2A2A35] dark:bg-[#111116]"
              >
                <option value="">None selected</option>
                {resumes.map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.title}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-zinc-500">Applied Date</label>
              <Input
                type="date"
                value={editAppliedDate}
                onChange={(e) => setEditAppliedDate(e.target.value)}
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-zinc-500">
                Interview Date
              </label>
              <Input
                type="date"
                value={editInterviewDate}
                onChange={(e) => setEditInterviewDate(e.target.value)}
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-zinc-500">
                Follow-up Reminder
              </label>
              <Input
                type="date"
                value={editFollowUpDate}
                onChange={(e) => setEditFollowUpDate(e.target.value)}
              />
            </div>
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-zinc-500">
              Application Notes &amp; Contacts
            </label>
            <Textarea
              rows={3}
              value={editNotes}
              onChange={(e) => setEditNotes(e.target.value)}
              placeholder="Recruiter email, referral contact, prep priorities..."
            />
          </div>

          <div className="flex justify-end">
            <Button size="sm" onClick={() => void handleSaveDetails()} disabled={busy}>
              Save Application Details
            </Button>
          </div>

          {/* Audit Timeline & Linked Copilot Drafts */}
          <div className="grid gap-4 border-t border-zinc-200 pt-3 text-xs dark:border-[#2A2A35] md:grid-cols-2">
            <div>
              <p className="mb-2 font-semibold">Status Audit History</p>
              <ul className="space-y-1.5 text-zinc-600 dark:text-zinc-400">
                {selectedApp.status_history_json.map((entry, idx) => (
                  <li key={idx} className="flex items-center justify-between gap-2">
                    <span>
                      <strong className="capitalize text-zinc-800 dark:text-zinc-200">
                        {entry.status}
                      </strong>{" "}
                      — {entry.note}
                    </span>
                    <span className="text-[11px] text-zinc-400">
                      {entry.changed_at.slice(0, 10)}
                    </span>
                  </li>
                ))}
              </ul>
            </div>

            <div>
              <p className="mb-2 font-semibold">Linked Copilot Drafts ({linkedDrafts.length})</p>
              {linkedDrafts.length === 0 ? (
                <p className="text-zinc-500">
                  No drafts saved for this role yet. Open Copilot above to draft cover letters or
                  outreach.
                </p>
              ) : (
                <div className="space-y-1.5">
                  {linkedDrafts.map((d) => (
                    <div
                      key={d.id}
                      className="flex items-center justify-between rounded-lg border border-zinc-200 px-2.5 py-1.5 dark:border-[#2A2A35]"
                    >
                      <span>
                        {d.doc_type.replaceAll("_", " ")} (v{d.version_number})
                      </span>
                      <div className="flex gap-1.5">
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => void copilotApi.exportFile(d.id, "pdf")}
                        >
                          PDF
                        </Button>
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => void copilotApi.exportFile(d.id, "docx")}
                        >
                          DOCX
                        </Button>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </Card>
      )}
    </div>
  );
}
