"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  Copy,
  FileText,
  Layers,
  Plus,
  Sparkles,
  Trash2,
  UploadCloud,
} from "lucide-react";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { ApiError } from "@/lib/api/client";
import { profilesApi } from "@/lib/api/profiles";
import {
  RESUME_TEMPLATES,
  resumesApi,
  type ResumeSummary,
  type TemplateId,
} from "@/lib/api/resumes";
import type { ProfileSummary } from "@/lib/api/types";
import { uploadsApi, type UploadedResumeSummary } from "@/lib/api/uploads";

export default function ResumesPage() {
  const router = useRouter();
  const [resumes, setResumes] = useState<ResumeSummary[]>([]);
  const [profiles, setProfiles] = useState<ProfileSummary[]>([]);
  const [uploads, setUploads] = useState<UploadedResumeSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [creating, setCreating] = useState(false);

  const [title, setTitle] = useState("");
  const [templateId, setTemplateId] = useState<TemplateId>("professional");
  const [sourceMode, setSourceMode] = useState<"profile" | "blank" | "upload">("profile");
  const [profileId, setProfileId] = useState("");
  const [uploadId, setUploadId] = useState("");
  const [feedback, setFeedback] = useState<{
    variant: "success" | "error";
    message: string;
  } | null>(null);

  const loadAll = useCallback(async () => {
    setLoading(true);
    try {
      const [resList, profList, upList] = await Promise.all([
        resumesApi.list(),
        profilesApi.list(),
        uploadsApi.list(),
      ]);
      setResumes(resList);
      setProfiles(profList);
      setUploads(upList);
      if (profList.length > 0 && !profileId) setProfileId(profList[0].id);
      if (upList.length > 0 && !uploadId) setUploadId(upList[0].id);
    } catch (err) {
      setFeedback({
        variant: "error",
        message: err instanceof ApiError ? err.message : "Failed to load resumes workspace.",
      });
    } finally {
      setLoading(false);
    }
  }, [profileId, uploadId]);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  async function handleCreate(e: FormEvent) {
    e.preventDefault();
    if (!title.trim()) return;
    setCreating(true);
    setFeedback(null);
    try {
      const created = await resumesApi.create({
        title: title.trim(),
        template_id: templateId,
        source_mode: sourceMode,
        profile_id: sourceMode === "profile" ? profileId : undefined,
        upload_id: sourceMode === "upload" ? uploadId : undefined,
      });
      router.push(`/resumes/${created.id}`);
    } catch (err) {
      setFeedback({
        variant: "error",
        message: err instanceof ApiError ? err.message : "Could not create resume.",
      });
      setCreating(false);
    }
  }

  if (loading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-9 w-60" />
        <Skeleton className="h-44" />
        <Skeleton className="h-48" />
      </div>
    );
  }

  return (
    <div className="space-y-6 pb-16">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="mb-1 flex items-center gap-2">
            <Badge tone="violet">Module 1 · Live</Badge>
            <Badge tone="blue">4 ATS Templates</Badge>
          </div>
          <h1 className="text-2xl font-bold tracking-tight">AI Resume Builder</h1>
          <p className="text-sm text-zinc-500 dark:text-zinc-400">
            Create tailored resumes from your Master Profile, an uploaded CV, or from scratch.
          </p>
        </div>

        <Link href="/resumes/upload">
          <Button variant="outline">
            <UploadCloud className="h-4 w-4" />
            Upload &amp; Parse PDF/DOCX
          </Button>
        </Link>
      </div>

      {feedback && <Alert variant={feedback.variant} message={feedback.message} />}

      {/* Create Resume & Template Gallery */}
      <Card className="cp-glass space-y-5">
        <CardHeader>
          <div>
            <CardTitle>Create New Resume</CardTitle>
            <CardDescription>
              Pick one of four ATS-safe templates and choose your starting source.
            </CardDescription>
          </div>
        </CardHeader>

        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {RESUME_TEMPLATES.map((tpl) => {
            const selected = templateId === tpl.id;
            return (
              <button
                key={tpl.id}
                type="button"
                onClick={() => setTemplateId(tpl.id)}
                className={`rounded-xl border p-3.5 text-left transition-all ${
                  selected
                    ? "border-violet-500 bg-violet-500/15 ring-2 ring-violet-500/30"
                    : "border-zinc-200/80 bg-white/70 hover:border-violet-500/40 dark:border-white/10 dark:bg-[#111116]/80"
                }`}
              >
                <div className="flex items-center justify-between">
                  <span className="text-sm font-semibold">{tpl.name}</span>
                  {selected && <Badge tone="violet">Selected</Badge>}
                </div>
                <p className="mt-1 text-xs text-zinc-600 dark:text-zinc-400">{tpl.tagline}</p>
                <p className="mt-2 text-[11px] text-zinc-500">{tpl.bestFor}</p>
              </button>
            );
          })}
        </div>

        <form onSubmit={handleCreate} className="grid gap-3 sm:grid-cols-4">
          <Input
            placeholder="Resume title (e.g. Backend SWE 2026)"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            required
          />
          <select
            value={sourceMode}
            onChange={(e) => setSourceMode(e.target.value as "profile" | "blank" | "upload")}
            className="rounded-lg border border-zinc-200 bg-white px-3 py-2 text-sm dark:border-white/10 dark:bg-[#18181f]"
          >
            <option value="profile">From Master Profile</option>
            <option value="upload">From Uploaded Resume</option>
            <option value="blank">Blank Resume</option>
          </select>

          {sourceMode === "profile" ? (
            <select
              value={profileId}
              onChange={(e) => setProfileId(e.target.value)}
              className="rounded-lg border border-zinc-200 bg-white px-3 py-2 text-sm dark:border-white/10 dark:bg-[#18181f]"
            >
              {profiles.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name}
                </option>
              ))}
            </select>
          ) : sourceMode === "upload" ? (
            <select
              value={uploadId}
              onChange={(e) => setUploadId(e.target.value)}
              className="rounded-lg border border-zinc-200 bg-white px-3 py-2 text-sm dark:border-white/10 dark:bg-[#18181f]"
            >
              {uploads.length === 0 ? (
                <option value="">No uploads yet</option>
              ) : (
                uploads.map((u) => (
                  <option key={u.id} value={u.id}>
                    {u.original_filename}
                  </option>
                ))
              )}
            </select>
          ) : (
            <div className="flex items-center px-2 text-xs text-zinc-500">
              Empty sections ready to edit
            </div>
          )}

          <Button type="submit" disabled={creating || (sourceMode === "upload" && !uploadId)}>
            <Plus className="h-4 w-4" />
            {creating ? "Creating..." : "Open Split Editor"}
          </Button>
        </form>
      </Card>

      {/* Saved Resumes Grid */}
      <div className="space-y-3">
        <h2 className="text-lg font-semibold tracking-tight">Your Resumes ({resumes.length})</h2>
        {resumes.length === 0 ? (
          <Card className="text-center text-sm text-zinc-500">
            <Layers className="mx-auto mb-2 h-8 w-8 text-violet-500" />
            No resumes created yet. Create one above to open the live split-screen editor.
          </Card>
        ) : (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {resumes.map((r) => (
              <Card key={r.id} className="flex flex-col justify-between">
                <CardHeader>
                  <div className="flex items-center gap-2.5">
                    <FileText className="h-4 w-4 text-violet-500" />
                    <div>
                      <CardTitle className="text-sm">{r.title}</CardTitle>
                      <CardDescription className="text-xs capitalize">
                        Template: {r.template_id.replace("_", " ")}
                      </CardDescription>
                    </div>
                  </div>
                </CardHeader>

                <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-zinc-200/70 pt-3 dark:border-white/10">
                  <Link href={`/resumes/${r.id}`}>
                    <Button size="sm">
                      <Sparkles className="h-3.5 w-3.5" />
                      Edit &amp; Preview
                    </Button>
                  </Link>
                  <div className="flex gap-1">
                    <Button
                      size="sm"
                      variant="ghost"
                      title="Duplicate resume"
                      onClick={async () => {
                        await resumesApi.duplicate(r.id);
                        await loadAll();
                        setFeedback({ variant: "success", message: `Duplicated "${r.title}".` });
                      }}
                    >
                      <Copy className="h-3.5 w-3.5" />
                    </Button>
                    <Button
                      size="sm"
                      variant="ghost"
                      title="Delete resume"
                      className="text-rose-500 hover:text-rose-600"
                      onClick={async () => {
                        await resumesApi.remove(r.id);
                        await loadAll();
                        setFeedback({ variant: "success", message: `Deleted "${r.title}".` });
                      }}
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </Button>
                  </div>
                </div>
              </Card>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
