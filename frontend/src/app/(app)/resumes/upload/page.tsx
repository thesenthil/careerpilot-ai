"use client";

import Link from "next/link";
import {
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  FileText,
  Save,
  ShieldAlert,
  Trash2,
  UploadCloud,
} from "lucide-react";
import { useCallback, useEffect, useState, type DragEvent } from "react";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Textarea } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { ApiError } from "@/lib/api/client";
import { profilesApi } from "@/lib/api/profiles";
import type { ProfileSummary } from "@/lib/api/types";
import {
  uploadsApi,
  type ParsedResumeDraft,
  type UploadedResumeDetail,
  type UploadedResumeSummary,
} from "@/lib/api/uploads";

const MAX_BYTES = 5 * 1024 * 1024;

export default function ResumeUploadPage() {
  const [history, setHistory] = useState<UploadedResumeSummary[]>([]);
  const [profiles, setProfiles] = useState<ProfileSummary[]>([]);
  const [targetProfileId, setTargetProfileId] = useState("");
  const [selected, setSelected] = useState<UploadedResumeDetail | null>(null);
  const [draft, setDraft] = useState<ParsedResumeDraft | null>(null);

  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [aiParsing, setAiParsing] = useState(false);
  const [applying, setApplying] = useState(false);
  const [dragging, setDragging] = useState(false);
  const [feedback, setFeedback] = useState<{
    variant: "success" | "error";
    message: string;
    traceId?: string;
  } | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [uploadsList, profList] = await Promise.all([
        uploadsApi.list(),
        profilesApi.list(),
      ]);
      setHistory(uploadsList);
      setProfiles(profList);
      if (profList.length > 0 && !targetProfileId) {
        setTargetProfileId(profList[0].id);
      }
    } catch (err) {
      setFeedback({
        variant: "error",
        message: err instanceof ApiError ? err.message : "Failed to load uploads.",
      });
    } finally {
      setLoading(false);
    }
  }, [targetProfileId]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  async function processFile(file: File) {
    setFeedback(null);
    const lower = file.name.toLowerCase();
    if (!lower.endsWith(".pdf") && !lower.endsWith(".docx")) {
      setFeedback({
        variant: "error",
        message: "Only .pdf and .docx resumes are supported.",
      });
      return;
    }
    if (file.size === 0 || file.size > MAX_BYTES) {
      setFeedback({
        variant: "error",
        message: "File must be non-empty and under 5 MB.",
      });
      return;
    }

    setUploading(true);
    try {
      const uploaded = await uploadsApi.upload(file);
      setSelected(uploaded);
      setDraft(uploaded.parsed_draft_json);
      await loadData();
      setFeedback({
        variant: "success",
        message: `Parsed "${uploaded.original_filename}" (${uploaded.page_count} page${uploaded.page_count === 1 ? "" : "s"}). Review fields below before importing.`,
      });
    } catch (err) {
      setFeedback({
        variant: "error",
        message: err instanceof ApiError ? err.message : "Resume upload failed.",
        traceId: err instanceof ApiError ? err.traceId : undefined,
      });
    } finally {
      setUploading(false);
    }
  }

  async function handleSelectUpload(uploadId: string) {
    setFeedback(null);
    try {
      const detail = await uploadsApi.get(uploadId);
      setSelected(detail);
      setDraft(detail.parsed_draft_json);
    } catch (err) {
      setFeedback({
        variant: "error",
        message: err instanceof ApiError ? err.message : "Failed to inspect upload.",
      });
    }
  }

  async function handleSaveDraft() {
    if (!selected || !draft) return;
    setSaving(true);
    setFeedback(null);
    try {
      const updated = await uploadsApi.updateDraft(selected.id, draft);
      setSelected(updated);
      setDraft(updated.parsed_draft_json);
      setFeedback({ variant: "success", message: "Parsed draft edits saved." });
    } catch (err) {
      setFeedback({
        variant: "error",
        message: err instanceof ApiError ? err.message : "Failed to save draft.",
      });
    } finally {
      setSaving(false);
    }
  }

  async function handleAiParse() {
    if (!selected) return;
    setAiParsing(true);
    setFeedback(null);
    try {
      const updated = await uploadsApi.aiParse(selected.id);
      setSelected(updated);
      setDraft(updated.parsed_draft_json);
      await loadData();
      setFeedback({
        variant: "success",
        message: "AI-assisted extraction complete. Verify all fields before importing.",
      });
    } catch (err) {
      setFeedback({
        variant: "error",
        message: err instanceof ApiError ? err.message : "AI extraction unavailable.",
        traceId: err instanceof ApiError ? err.traceId : undefined,
      });
    } finally {
      setAiParsing(false);
    }
  }

  async function handleApplyToProfile() {
    if (!selected || !draft || !targetProfileId) return;
    setApplying(true);
    setFeedback(null);
    try {
      await uploadsApi.updateDraft(selected.id, draft);
      const counts = await uploadsApi.applyToProfile(selected.id, targetProfileId);
      setFeedback({
        variant: "success",
        message: `Imported ${counts.skills ?? 0} skills, ${counts.experiences ?? 0} experiences, ${counts.projects ?? 0} projects, and ${counts.educations ?? 0} education entries into your Master Profile.`,
      });
    } catch (err) {
      setFeedback({
        variant: "error",
        message: err instanceof ApiError ? err.message : "Failed to apply draft to profile.",
      });
    } finally {
      setApplying(false);
    }
  }

  async function handleDelete(uploadId: string) {
    setFeedback(null);
    try {
      await uploadsApi.remove(uploadId);
      if (selected?.id === uploadId) {
        setSelected(null);
        setDraft(null);
      }
      await loadData();
      setFeedback({ variant: "success", message: "Uploaded resume securely deleted." });
    } catch (err) {
      setFeedback({
        variant: "error",
        message: err instanceof ApiError ? err.message : "Failed to delete upload.",
      });
    }
  }

  function onDrop(e: DragEvent<HTMLDivElement>) {
    e.preventDefault();
    setDragging(false);
    const file = e.dataTransfer.files?.[0];
    if (file) void processFile(file);
  }

  if (loading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-9 w-64" />
        <Skeleton className="h-44" />
      </div>
    );
  }

  return (
    <div className="space-y-6 pb-16">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="mb-1 flex items-center gap-2">
            <Badge tone="violet">Phase 2B · Live</Badge>
            <Badge tone="blue">PyMuPDF + python-docx</Badge>
          </div>
          <h1 className="text-2xl font-bold tracking-tight">Upload &amp; Parse Resume</h1>
          <p className="text-sm text-zinc-500 dark:text-zinc-400">
            Deterministic extraction treats uploaded files strictly as untrusted data and never invents missing qualifications.
          </p>
        </div>

        <Link href="/profile">
          <Button variant="outline" size="sm">
            <ArrowLeft className="h-4 w-4" />
            Master Profile
          </Button>
        </Link>
      </div>

      {feedback && (
        <Alert variant={feedback.variant} message={feedback.message} traceId={feedback.traceId} />
      )}

      {/* Drag and Drop Zone */}
      <Card
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={onDrop}
        className={`border-2 border-dashed p-8 text-center transition-colors ${
          dragging
            ? "border-violet-500 bg-violet-500/10"
            : "border-zinc-300 dark:border-white/15"
        }`}
      >
        <UploadCloud className="mx-auto mb-3 h-10 w-10 text-violet-500" />
        <h2 className="text-base font-semibold">
          {uploading ? "Extracting & validating document..." : "Drag and drop your PDF or DOCX resume"}
        </h2>
        <p className="mt-1 text-xs text-zinc-500 dark:text-zinc-400">
          Maximum size 5 MB · Magic-byte verified · Macros and corrupted archives rejected
        </p>
        <div className="mt-4">
          <label className="inline-flex cursor-pointer items-center gap-2 rounded-lg bg-gradient-to-r from-violet-600 to-blue-600 px-4 py-2 text-sm font-medium text-white shadow-sm hover:from-violet-500 hover:to-blue-500">
            <span>{uploading ? "Processing..." : "Choose Resume File"}</span>
            <input
              type="file"
              accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
              className="hidden"
              disabled={uploading}
              onChange={(e) => {
                const file = e.target.files?.[0];
                if (file) void processFile(file);
                e.currentTarget.value = "";
              }}
            />
          </label>
        </div>
      </Card>

      <div className="grid gap-6 lg:grid-cols-3">
        {/* Upload History */}
        <Card className="lg:col-span-1">
          <CardHeader>
            <div>
              <CardTitle>Upload History ({history.length})</CardTitle>
              <CardDescription>Select a file to inspect or delete securely.</CardDescription>
            </div>
          </CardHeader>
          {history.length === 0 ? (
            <p className="text-xs text-zinc-500">No resumes uploaded yet.</p>
          ) : (
            <div className="space-y-2">
              {history.map((item) => (
                <div
                  key={item.id}
                  className={`flex items-center justify-between rounded-lg border p-3 text-xs transition-colors ${
                    selected?.id === item.id
                      ? "border-violet-500 bg-violet-500/10"
                      : "border-zinc-200/80 dark:border-white/10"
                  }`}
                >
                  <button
                    type="button"
                    onClick={() => void handleSelectUpload(item.id)}
                    className="min-w-0 flex-1 text-left"
                  >
                    <p className="flex items-center gap-1.5 truncate font-semibold">
                      <FileText className="h-3.5 w-3.5 shrink-0 text-violet-500" />
                      <span className="truncate">{item.original_filename}</span>
                    </p>
                    <p className="mt-0.5 text-[11px] text-zinc-500">
                      {(item.file_size_bytes / 1024).toFixed(1)} KB · {item.page_count} pg ·{" "}
                      {item.parse_method}
                    </p>
                  </button>
                  <button
                    type="button"
                    aria-label={`Delete ${item.original_filename}`}
                    onClick={() => void handleDelete(item.id)}
                    className="ml-2 rounded p-1 text-zinc-400 hover:text-rose-500"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              ))}
            </div>
          )}
        </Card>

        {/* Editable Parsed Draft */}
        <Card className="lg:col-span-2">
          <CardHeader>
            <div>
              <CardTitle>Editable Parsed Information</CardTitle>
              <CardDescription>
                Review extracted sections before saving or importing into your Master Profile.
              </CardDescription>
            </div>
            {selected && <Badge tone="emerald">{selected.file_extension.toUpperCase()}</Badge>}
          </CardHeader>

          {!selected || !draft ? (
            <p className="text-sm text-zinc-500 dark:text-zinc-400">
              Upload a resume or pick an item from Upload History to review and edit extracted fields.
            </p>
          ) : (
            <div className="space-y-4">
              {selected.injection_flagged && (
                <div className="flex items-start gap-2.5 rounded-xl border border-amber-500/30 bg-amber-500/10 p-3 text-xs text-amber-700 dark:text-amber-300">
                  <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0" />
                  <span>
                    Suspicious prompt-like text was detected in this document and safely isolated as untrusted data.
                  </span>
                </div>
              )}

              {selected.warnings_json.length > 0 && (
                <div className="space-y-1 rounded-lg border border-zinc-200/80 p-3 text-xs text-zinc-600 dark:border-white/10 dark:text-zinc-400">
                  {selected.warnings_json.map((w) => (
                    <p key={w} className="flex items-center gap-1.5">
                      <AlertTriangle className="h-3.5 w-3.5 text-amber-500" />
                      {w}
                    </p>
                  ))}
                </div>
              )}

              <div className="grid gap-3 sm:grid-cols-2">
                <div className="space-y-1">
                  <label className="text-xs font-medium">Detected Name</label>
                  <Input
                    value={draft.contact.full_name || ""}
                    onChange={(e) =>
                      setDraft({
                        ...draft,
                        contact: { ...draft.contact, full_name: e.target.value },
                      })
                    }
                  />
                </div>
                <div className="space-y-1">
                  <label className="text-xs font-medium">Detected Email</label>
                  <Input
                    value={draft.contact.email || ""}
                    onChange={(e) =>
                      setDraft({
                        ...draft,
                        contact: { ...draft.contact, email: e.target.value },
                      })
                    }
                  />
                </div>
                <div className="space-y-1">
                  <label className="text-xs font-medium">GitHub URL</label>
                  <Input
                    value={draft.contact.github_url || ""}
                    onChange={(e) =>
                      setDraft({
                        ...draft,
                        contact: { ...draft.contact, github_url: e.target.value },
                      })
                    }
                  />
                </div>
                <div className="space-y-1">
                  <label className="text-xs font-medium">LinkedIn URL</label>
                  <Input
                    value={draft.contact.linkedin_url || ""}
                    onChange={(e) =>
                      setDraft({
                        ...draft,
                        contact: { ...draft.contact, linkedin_url: e.target.value },
                      })
                    }
                  />
                </div>
              </div>

              <div className="space-y-1">
                <label className="text-xs font-medium">Parsed Summary</label>
                <Textarea
                  value={draft.summary}
                  onChange={(e) => setDraft({ ...draft, summary: e.target.value })}
                />
              </div>

              <div className="space-y-1">
                <label className="text-xs font-medium">
                  Parsed Skills ({draft.skills.length}) — comma separated
                </label>
                <Input
                  value={draft.skills.map((s) => s.name).join(", ")}
                  onChange={(e) =>
                    setDraft({
                      ...draft,
                      skills: e.target.value
                        .split(",")
                        .map((s) => s.trim())
                        .filter(Boolean)
                        .map((name) => ({
                          name,
                          skill_type: "technical",
                          category: "Imported",
                        })),
                    })
                  }
                />
              </div>

              <div className="grid gap-3 text-xs sm:grid-cols-3">
                <div className="rounded-lg border border-zinc-200/80 p-3 dark:border-white/10">
                  <p className="font-semibold">Experiences</p>
                  <p className="font-mono text-lg">{draft.experiences.length}</p>
                </div>
                <div className="rounded-lg border border-zinc-200/80 p-3 dark:border-white/10">
                  <p className="font-semibold">Projects</p>
                  <p className="font-mono text-lg">{draft.projects.length}</p>
                </div>
                <div className="rounded-lg border border-zinc-200/80 p-3 dark:border-white/10">
                  <p className="font-semibold">Education</p>
                  <p className="font-mono text-lg">{draft.educations.length}</p>
                </div>
              </div>

              <details className="rounded-lg border border-zinc-200/80 p-3 text-xs dark:border-white/10">
                <summary className="cursor-pointer font-medium">
                  Raw Extracted Text ({selected.extracted_text.length} chars)
                </summary>
                <pre className="mt-2 max-h-48 overflow-auto whitespace-pre-wrap font-mono text-[11px] text-zinc-500">
                  {selected.extracted_text || "(No text layer extracted)"}
                </pre>
              </details>

              <div className="flex flex-wrap items-center justify-between gap-3 border-t border-zinc-200/80 pt-4 dark:border-white/10">
                <div className="flex flex-wrap gap-2">
                  <Button variant="secondary" onClick={handleSaveDraft} disabled={saving}>
                    <Save className="h-4 w-4" />
                    {saving ? "Saving..." : "Save Draft Edits"}
                  </Button>
                  <Button variant="outline" onClick={handleAiParse} disabled={aiParsing}>
                    {aiParsing ? "Running AI Parse..." : "AI Refine Parse"}
                  </Button>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <select
                    value={targetProfileId}
                    onChange={(e) => setTargetProfileId(e.target.value)}
                    className="rounded-lg border border-zinc-200 bg-white px-3 py-2 text-xs dark:border-white/10 dark:bg-[#18181f]"
                  >
                    {profiles.map((p) => (
                      <option key={p.id} value={p.id}>
                        {p.name}
                      </option>
                    ))}
                  </select>
                  <Button onClick={handleApplyToProfile} disabled={applying || !targetProfileId}>
                    <CheckCircle2 className="h-4 w-4" />
                    {applying ? "Importing..." : "Import to Profile"}
                  </Button>
                </div>
              </div>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
