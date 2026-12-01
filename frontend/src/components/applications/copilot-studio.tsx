"use client";

import {
  AlertTriangle,
  CheckCircle2,
  Copy,
  Download,
  FileText,
  History,
  Send,
  Sparkles,
  Trash2,
} from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Textarea } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { ApiError } from "@/lib/api/client";
import {
  COPILOT_DOC_LABELS,
  copilotApi,
  type CopilotDocType,
  type CopilotDocument,
  type CopilotTone,
} from "@/lib/api/copilot";
import { jobsApi, type JobPostingSummary } from "@/lib/api/jobs";
import { profilesApi } from "@/lib/api/profiles";
import { resumesApi, type ResumeSummary } from "@/lib/api/resumes";
import type { ProfileSummary } from "@/lib/api/types";

interface CopilotStudioProps {
  initialJobId?: string;
  initialApplicationId?: string;
  onDraftCreated?: (doc: CopilotDocument) => void;
}

export function CopilotStudio({
  initialJobId = "",
  initialApplicationId = "",
  onDraftCreated,
}: CopilotStudioProps) {
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);

  const [profiles, setProfiles] = useState<ProfileSummary[]>([]);
  const [resumes, setResumes] = useState<ResumeSummary[]>([]);
  const [jobs, setJobs] = useState<JobPostingSummary[]>([]);
  const [drafts, setDrafts] = useState<CopilotDocument[]>([]);
  const [activeDoc, setActiveDoc] = useState<CopilotDocument | null>(null);
  const [versions, setVersions] = useState<CopilotDocument[]>([]);

  const [selectedProfileId, setSelectedProfileId] = useState("");
  const [selectedResumeId, setSelectedResumeId] = useState("");
  const [selectedJobId, setSelectedJobId] = useState(initialJobId);

  const [docType, setDocType] = useState<CopilotDocType>("cover_letter");
  const [tone, setTone] = useState<CopilotTone>("professional");
  const [targetRole, setTargetRole] = useState("");
  const [companyName, setCompanyName] = useState("");
  const [recipientName, setRecipientName] = useState("");
  const [customInstructions, setCustomInstructions] = useState("");
  const [useAi, setUseAi] = useState(true);

  // Editable buffer
  const [editTitle, setEditTitle] = useState("");
  const [editSubject, setEditSubject] = useState("");
  const [editBody, setEditBody] = useState("");

  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const selectDocument = useCallback(async (doc: CopilotDocument) => {
    setActiveDoc(doc);
    setEditTitle(doc.title);
    setEditSubject(doc.subject_line);
    setEditBody(doc.body_text);
    try {
      const vers = await copilotApi.listVersions(doc.id);
      setVersions(vers);
    } catch {
      setVersions([doc]);
    }
  }, []);

  const loadAll = useCallback(async () => {
    try {
      setLoading(true);
      const [profs, resList, jobList, docList] = await Promise.all([
        profilesApi.list(),
        resumesApi.list(),
        jobsApi.list(),
        copilotApi.list(initialApplicationId ? { application_id: initialApplicationId } : undefined),
      ]);
      setProfiles(profs);
      setResumes(resList);
      setJobs(jobList);
      setDrafts(docList);

      const primaryProf = profs.find((p) => p.is_default) ?? profs[0];
      if (primaryProf) setSelectedProfileId((prev) => prev || primaryProf.id);
      if (resList[0]) setSelectedResumeId((prev) => prev || resList[0].id);

      if (initialJobId) {
        setSelectedJobId(initialJobId);
        const matchingJob = jobList.find((j) => j.id === initialJobId);
        if (matchingJob) {
          setTargetRole((prev) => prev || matchingJob.title);
          setCompanyName((prev) => prev || matchingJob.company);
        }
      }
      if (docList[0]) {
        await selectDocument(docList[0]);
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load Application Copilot.");
    } finally {
      setLoading(false);
    }
  }, [initialApplicationId, initialJobId, selectDocument]);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  function handleJobChange(jobId: string) {
    setSelectedJobId(jobId);
    const matched = jobs.find((j) => j.id === jobId);
    if (matched) {
      setTargetRole(matched.title);
      setCompanyName(matched.company);
    }
  }

  async function handleGenerate() {
    setBusy(true);
    setError(null);
    setMessage(null);
    try {
      const created = await copilotApi.generate({
        doc_type: docType,
        tone,
        job_posting_id: selectedJobId || undefined,
        application_id: initialApplicationId || undefined,
        profile_id: selectedProfileId || undefined,
        resume_id: selectedResumeId || undefined,
        target_role: targetRole.trim() || undefined,
        company_name: companyName.trim() || undefined,
        recipient_name: recipientName.trim() || undefined,
        custom_instructions: customInstructions.trim() || undefined,
        use_ai: useAi,
      });
      setDrafts((prev) => [created, ...prev]);
      await selectDocument(created);
      onDraftCreated?.(created);
      setMessage(
        `Generated ${created.doc_type.replaceAll("_", " ")} (${created.generation_mode}). Review carefully before copying or exporting.`
      );
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not generate Copilot draft.");
    } finally {
      setBusy(false);
    }
  }

  async function handleSaveVersion(asNewVersion: boolean) {
    if (!activeDoc) return;
    setBusy(true);
    setError(null);
    setMessage(null);
    try {
      const saved = await copilotApi.update(activeDoc.id, {
        title: editTitle,
        subject_line: editSubject,
        body_text: editBody,
        save_as_new_version: asNewVersion,
      });
      const updatedList = await copilotApi.list(
        initialApplicationId ? { application_id: initialApplicationId } : undefined
      );
      setDrafts(updatedList);
      await selectDocument(saved);
      setMessage(
        asNewVersion
          ? `Saved Version ${saved.version_number} with Truth-Guard verification.`
          : "Updated current draft version."
      );
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to save edited draft.");
    } finally {
      setBusy(false);
    }
  }

  async function handleCopy() {
    const full = editSubject.trim() ? `Subject: ${editSubject.trim()}\n\n${editBody}` : editBody;
    await navigator.clipboard.writeText(full);
    setMessage("Draft copied to clipboard. Remember to review before sending.");
  }

  async function handleExport(format: "pdf" | "docx") {
    if (!activeDoc) return;
    setBusy(true);
    setError(null);
    try {
      const fname = await copilotApi.exportFile(activeDoc.id, format);
      setMessage(`Exported ${fname}.`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : `Failed to export ${format.toUpperCase()}.`);
    } finally {
      setBusy(false);
    }
  }

  async function handleDelete(docId: string) {
    setBusy(true);
    setError(null);
    try {
      await copilotApi.remove(docId);
      const nextList = drafts.filter((d) => d.id !== docId);
      setDrafts(nextList);
      if (activeDoc?.id === docId) {
        if (nextList[0]) {
          await selectDocument(nextList[0]);
        } else {
          setActiveDoc(null);
          setVersions([]);
        }
      }
      setMessage("Draft deleted.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not delete draft.");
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
      {error && <Alert variant="error" title="Copilot Notice" message={error} />}
      {message && <Alert variant="success" title="Copilot" message={message} />}

      <div className="flex items-start gap-3 rounded-xl border border-blue-500/30 bg-blue-500/10 p-3.5 text-sm text-blue-700 dark:text-blue-300">
        <Sparkles className="mt-0.5 h-4 w-4 shrink-0" />
        <div className="space-y-0.5">
          <p className="font-semibold">Human-in-the-Loop Guarantee</p>
          <p className="text-xs">
            CareerPilot AI never submits job applications or sends emails/messages automatically. All
            generated drafts cite only verified Master Profile &amp; Resume facts — always review
            before sending.
          </p>
        </div>
      </div>

      {/* Configuration & Prompting Card */}
      <Card className="cp-glass space-y-4">
        <CardHeader className="p-0">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <CardTitle>Generate Truth-Grounded Draft</CardTitle>
              <CardDescription>
                Choose your verified evidence source, target role, format, and tone.
              </CardDescription>
            </div>
            <Badge tone="violet">6 Document Types</Badge>
          </div>
        </CardHeader>

        <div className="grid gap-3 md:grid-cols-3">
          <div>
            <label className="mb-1 block text-xs font-medium text-zinc-500">Target Job</label>
            <select
              value={selectedJobId}
              onChange={(e) => handleJobChange(e.target.value)}
              className="w-full rounded-lg border border-zinc-200 bg-white px-3 py-2 text-xs dark:border-[#2A2A35] dark:bg-[#111116]"
            >
              <option value="">Custom / Role Below</option>
              {jobs.map((j) => (
                <option key={j.id} value={j.id}>
                  {j.title} — {j.company || "Company unlisted"}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-zinc-500">Master Profile</label>
            <select
              value={selectedProfileId}
              onChange={(e) => setSelectedProfileId(e.target.value)}
              className="w-full rounded-lg border border-zinc-200 bg-white px-3 py-2 text-xs dark:border-[#2A2A35] dark:bg-[#111116]"
            >
              {profiles.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name} ({p.experience_level})
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-zinc-500">
              Attached Resume (Optional)
            </label>
            <select
              value={selectedResumeId}
              onChange={(e) => setSelectedResumeId(e.target.value)}
              className="w-full rounded-lg border border-zinc-200 bg-white px-3 py-2 text-xs dark:border-[#2A2A35] dark:bg-[#111116]"
            >
              <option value="">Profile Evidence Only</option>
              {resumes.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.title}
                </option>
              ))}
            </select>
          </div>
        </div>

        {/* 6 Doc Types Selector */}
        <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
          {COPILOT_DOC_LABELS.map((item) => (
            <button
              key={item.value}
              type="button"
              onClick={() => setDocType(item.value)}
              className={`rounded-xl border p-3 text-left transition ${
                docType === item.value
                  ? "border-violet-500 bg-violet-500/10 ring-1 ring-violet-500/40"
                  : "border-zinc-200 bg-white/70 hover:border-violet-400/60 dark:border-[#2A2A35] dark:bg-[#111116]/70"
              }`}
            >
              <p className="text-xs font-semibold">{item.label}</p>
              <p className="mt-0.5 text-[11px] text-zinc-500">{item.hint}</p>
            </button>
          ))}
        </div>

        <div className="grid gap-3 md:grid-cols-3">
          <Input
            placeholder="Target Role (e.g. Backend Engineer)"
            value={targetRole}
            onChange={(e) => setTargetRole(e.target.value)}
          />
          <Input
            placeholder="Company Name (e.g. Stripe)"
            value={companyName}
            onChange={(e) => setCompanyName(e.target.value)}
          />
          <Input
            placeholder="Recipient Name (Optional)"
            value={recipientName}
            onChange={(e) => setRecipientName(e.target.value)}
          />
        </div>

        <Textarea
          rows={2}
          placeholder="Optional emphasis instructions (e.g. highlight FastAPI internship & open-source project)..."
          value={customInstructions}
          onChange={(e) => setCustomInstructions(e.target.value)}
        />

        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-3 text-xs">
            <span className="font-medium text-zinc-500">Tone:</span>
            {(["professional", "warm", "concise"] as CopilotTone[]).map((t) => (
              <button
                key={t}
                type="button"
                onClick={() => setTone(t)}
                className={`rounded-full px-3 py-1 capitalize ${
                  tone === t
                    ? "bg-violet-600 text-white"
                    : "border border-zinc-200 dark:border-[#2A2A35]"
                }`}
              >
                {t}
              </button>
            ))}
            <label className="ml-2 inline-flex items-center gap-1.5">
              <input
                type="checkbox"
                checked={useAi}
                onChange={(e) => setUseAi(e.target.checked)}
                className="accent-violet-600"
              />
              Use Gemini AI (consent-gated)
            </label>
          </div>

          <Button onClick={() => void handleGenerate()} disabled={busy || profiles.length === 0}>
            <Sparkles className="h-4 w-4" />
            {busy ? "Generating..." : "Generate Grounded Draft"}
          </Button>
        </div>
      </Card>

      {/* Draft List + Editor */}
      <div className="grid gap-5 lg:grid-cols-12">
        <div className="space-y-2.5 lg:col-span-4">
          <h3 className="text-xs font-semibold uppercase tracking-wide text-zinc-500">
            Saved Drafts ({drafts.length})
          </h3>
          {drafts.length === 0 ? (
            <Card className="text-xs text-zinc-500">
              No drafts generated yet. Pick a format above and generate your first grounded draft.
            </Card>
          ) : (
            drafts.map((d) => (
              <Card
                key={d.id}
                className={`cursor-pointer space-y-1.5 transition ${
                  activeDoc?.id === d.id ? "border-violet-500 ring-1 ring-violet-500/40" : ""
                }`}
              >
                <div className="flex items-start justify-between gap-2">
                  <button
                    type="button"
                    onClick={() => void selectDocument(d)}
                    className="flex-1 text-left"
                  >
                    <p className="text-xs font-semibold">{d.title}</p>
                    <p className="mt-0.5 text-[11px] text-zinc-500">
                      v{d.version_number} · {d.tone} · {d.generation_mode}
                    </p>
                  </button>
                  <button
                    type="button"
                    aria-label={`Delete ${d.title}`}
                    onClick={() => void handleDelete(d.id)}
                    className="text-rose-500 hover:underline"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              </Card>
            ))
          )}
        </div>

        <div className="space-y-4 lg:col-span-8">
          {activeDoc ? (
            <Card className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap items-center gap-2">
                  <Badge tone="violet">v{activeDoc.version_number}</Badge>
                  <Badge tone="blue">{activeDoc.generation_mode}</Badge>
                  {activeDoc.ai_model_used && (
                    <Badge tone="neutral">{activeDoc.ai_model_used}</Badge>
                  )}
                </div>
                <div className="flex flex-wrap gap-2">
                  <Button size="sm" variant="outline" onClick={() => void handleCopy()}>
                    <Copy className="h-3.5 w-3.5" /> Copy
                  </Button>
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => void handleExport("pdf")}
                    disabled={busy}
                  >
                    <Download className="h-3.5 w-3.5" /> PDF
                  </Button>
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => void handleExport("docx")}
                    disabled={busy}
                  >
                    <FileText className="h-3.5 w-3.5" /> DOCX
                  </Button>
                </div>
              </div>

              {activeDoc.truth_warnings_json.length > 0 && (
                <div className="flex items-start gap-3 rounded-xl border border-amber-500/40 bg-amber-500/10 p-3.5 text-xs text-amber-700 dark:text-amber-300">
                  <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
                  <div className="space-y-1">
                    <p className="font-semibold">Truth Guard Verification</p>
                    <ul className="list-disc space-y-0.5 pl-4">
                      {activeDoc.truth_warnings_json.map((w, i) => (
                        <li key={i}>{w}</li>
                      ))}
                    </ul>
                  </div>
                </div>
              )}

              <div className="space-y-3">
                <div>
                  <label className="mb-1 block text-xs font-medium text-zinc-500">Draft Title</label>
                  <Input value={editTitle} onChange={(e) => setEditTitle(e.target.value)} />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium text-zinc-500">
                    Subject Line
                  </label>
                  <Input value={editSubject} onChange={(e) => setEditSubject(e.target.value)} />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium text-zinc-500">
                    Editable Content
                  </label>
                  <Textarea
                    rows={12}
                    value={editBody}
                    onChange={(e) => setEditBody(e.target.value)}
                  />
                </div>
              </div>

              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap gap-2">
                  <Button
                    size="sm"
                    onClick={() => void handleSaveVersion(true)}
                    disabled={busy}
                  >
                    <Send className="h-3.5 w-3.5" /> Save New Version (v
                    {Math.max(...versions.map((v) => v.version_number), activeDoc.version_number) +
                      1}
                    )
                  </Button>
                  <Button
                    size="sm"
                    variant="secondary"
                    onClick={() => void handleSaveVersion(false)}
                    disabled={busy}
                  >
                    Update Current
                  </Button>
                </div>

                <div className="flex flex-wrap gap-2">
                  <Link href="/resumes">
                    <Button size="sm" variant="outline">
                      Tailor Resume
                    </Button>
                  </Link>
                  <Link href="/applications">
                    <Button size="sm" variant="outline">
                      Open Tracker
                    </Button>
                  </Link>
                </div>
              </div>

              {/* Grounded Facts & Missing Requirements */}
              <div className="grid gap-3 border-t border-zinc-200 pt-3 text-xs dark:border-[#2A2A35] md:grid-cols-2">
                <div>
                  <p className="mb-1.5 flex items-center gap-1 font-semibold text-emerald-600 dark:text-emerald-400">
                    <CheckCircle2 className="h-3.5 w-3.5" /> Verified Evidence Cited
                  </p>
                  <ul className="space-y-1 text-zinc-600 dark:text-zinc-400">
                    {activeDoc.used_evidence_facts.map((fact, idx) => (
                      <li key={idx}>• {fact}</li>
                    ))}
                  </ul>
                </div>
                <div>
                  <p className="mb-1.5 flex items-center gap-1 font-semibold text-amber-600 dark:text-amber-400">
                    <AlertTriangle className="h-3.5 w-3.5" /> Missing JD Requirements (Not Claimed)
                  </p>
                  {activeDoc.missing_jd_requirements.length === 0 ? (
                    <p className="text-zinc-500">All detected JD skills are verified in your profile.</p>
                  ) : (
                    <div className="flex flex-wrap gap-1.5">
                      {activeDoc.missing_jd_requirements.map((req) => (
                        <Badge key={req} tone="amber">
                          {req}
                        </Badge>
                      ))}
                    </div>
                  )}
                </div>
              </div>

              {/* Linear Version History */}
              {versions.length > 0 && (
                <div className="border-t border-zinc-200 pt-3 text-xs dark:border-[#2A2A35]">
                  <p className="mb-2 flex items-center gap-1 font-semibold">
                    <History className="h-3.5 w-3.5 text-violet-500" /> Version History
                  </p>
                  <div className="flex flex-wrap gap-2">
                    {versions.map((v) => (
                      <button
                        key={v.id}
                        type="button"
                        onClick={() => void selectDocument(v)}
                        className={`rounded-lg border px-2.5 py-1 text-xs ${
                          v.id === activeDoc.id
                            ? "border-violet-500 bg-violet-500/10 font-semibold"
                            : "border-zinc-200 dark:border-[#2A2A35]"
                        }`}
                      >
                        v{v.version_number} ({v.generation_mode})
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </Card>
          ) : (
            <Card className="text-sm text-zinc-500">
              Generate or select a Copilot draft to edit, verify evidence citations, or export.
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
