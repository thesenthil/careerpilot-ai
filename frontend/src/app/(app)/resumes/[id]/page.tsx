"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import {
  ArrowDown,
  ArrowLeft,
  ArrowUp,
  Check,
  Download,
  FileCheck2,
  History,
  Plus,
  Redo2,
  RotateCcw,
  Save,
  Sparkles,
  Trash2,
  Undo2,
  Wand2,
} from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import { ResumePreview } from "@/components/resume/resume-preview";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Textarea } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { ApiError } from "@/lib/api/client";
import {
  RESUME_TEMPLATES,
  resumesApi,
  type AIBulletImprovementProposal,
  type AISummaryProposal,
  type AITailorProposal,
  type ExportParityResult,
  type ResumeContent,
  type ResumeVersion,
  type TemplateId,
} from "@/lib/api/resumes";

interface EditorSnapshot {
  title: string;
  templateId: TemplateId;
  sectionOrder: string[];
  content: ResumeContent;
}

export default function ResumeEditorPage() {
  const params = useParams<{ id: string }>();
  const resumeId = params.id;

  const [loading, setLoading] = useState(true);
  const [saveState, setSaveState] = useState<"saved" | "saving" | "dirty" | "error">("saved");
  const [versions, setVersions] = useState<ResumeVersion[]>([]);
  const [versionsOpen, setVersionsOpen] = useState(false);

  const [state, setState] = useState<EditorSnapshot | null>(null);
  const [past, setPast] = useState<EditorSnapshot[]>([]);
  const [future, setFuture] = useState<EditorSnapshot[]>([]);
  const hydratedRef = useRef(false);

  // AI assistant states (user approval required before applying)
  const [aiRole, setAiRole] = useState("");
  const [jdTitle, setJdTitle] = useState("");
  const [jdText, setJdText] = useState("");
  const [aiBusy, setAiBusy] = useState(false);
  const [summaryProposal, setSummaryProposal] = useState<AISummaryProposal | null>(null);
  const [bulletProposal, setBulletProposal] = useState<AIBulletImprovementProposal | null>(null);
  const [tailorProposal, setTailorProposal] = useState<AITailorProposal | null>(null);
  const [exportBusy, setExportBusy] = useState<"pdf" | "docx" | "check" | null>(null);
  const [parityInfo, setParityInfo] = useState<ExportParityResult | null>(null);
  const [feedback, setFeedback] = useState<{
    variant: "success" | "error";
    message: string;
    traceId?: string;
  } | null>(null);

  const loadResume = useCallback(async () => {
    setLoading(true);
    try {
      const [detail, vers] = await Promise.all([
        resumesApi.get(resumeId),
        resumesApi.listVersions(resumeId),
      ]);
      setState({
        title: detail.title,
        templateId: detail.template_id,
        sectionOrder: detail.section_order_json,
        content: detail.content_json,
      });
      setVersions(vers);
      hydratedRef.current = true;
      setSaveState("saved");
    } catch (err) {
      setFeedback({
        variant: "error",
        message: err instanceof ApiError ? err.message : "Failed to load resume.",
      });
    } finally {
      setLoading(false);
    }
  }, [resumeId]);

  useEffect(() => {
    void loadResume();
  }, [loadResume]);

  const commitChange = useCallback((updater: (prev: EditorSnapshot) => EditorSnapshot) => {
    setState((prev) => {
      if (!prev) return prev;
      setPast((h) => [...h.slice(-24), prev]);
      setFuture([]);
      setSaveState("dirty");
      return updater(prev);
    });
  }, []);

  const handleUndo = () => {
    if (past.length === 0 || !state) return;
    const prev = past[past.length - 1];
    setPast((p) => p.slice(0, -1));
    setFuture((f) => [state, ...f]);
    setState(prev);
    setSaveState("dirty");
  };

  const handleRedo = () => {
    if (future.length === 0 || !state) return;
    const next = future[0];
    setFuture((f) => f.slice(1));
    setPast((p) => [...p, state]);
    setState(next);
    setSaveState("dirty");
  };

  const persistNow = useCallback(
    async (snap: EditorSnapshot) => {
      setSaveState("saving");
      try {
        await resumesApi.update(resumeId, {
          title: snap.title,
          template_id: snap.templateId,
          section_order_json: snap.sectionOrder,
          content_json: snap.content,
        });
        setSaveState("saved");
      } catch {
        setSaveState("error");
      }
    },
    [resumeId]
  );

  // Debounced autosave
  useEffect(() => {
    if (!hydratedRef.current || !state || saveState !== "dirty") return;
    const timer = window.setTimeout(() => {
      void persistNow(state);
    }, 900);
    return () => window.clearTimeout(timer);
  }, [state, saveState, persistNow]);

  async function handleCreateVersion() {
    if (!state) return;
    await persistNow(state);
    const note = window.prompt("Version snapshot note:", "Edited resume sections") || "Checkpoint";
    const created = await resumesApi.createVersion(resumeId, note);
    setVersions((v) => [created, ...v]);
    setFeedback({ variant: "success", message: `Saved snapshot v${created.version_number}.` });
  }

  async function handleRestoreVersion(versionId: string) {
    const restored = await resumesApi.restoreVersion(resumeId, versionId);
    setState({
      title: restored.title,
      templateId: restored.template_id,
      sectionOrder: restored.section_order_json,
      content: restored.content_json,
    });
    setVersions(await resumesApi.listVersions(resumeId));
    setSaveState("saved");
    setFeedback({ variant: "success", message: "Restored version snapshot." });
  }

  function moveSection(index: number, delta: -1 | 1) {
    if (!state) return;
    const target = index + delta;
    if (target < 0 || target >= state.sectionOrder.length) return;
    commitChange((prev) => {
      const copy = [...prev.sectionOrder];
      const [item] = copy.splice(index, 1);
      copy.splice(target, 0, item);
      return { ...prev, sectionOrder: copy };
    });
  }

  async function runAISummary() {
    if (!state) return;
    setAiBusy(true);
    setFeedback(null);
    try {
      await persistNow(state);
      setSummaryProposal(await resumesApi.aiSummary(resumeId, aiRole));
    } catch (err) {
      setFeedback({
        variant: "error",
        message: err instanceof ApiError ? err.message : "AI summary failed.",
        traceId: err instanceof ApiError ? err.traceId : undefined,
      });
    } finally {
      setAiBusy(false);
    }
  }

  async function runAIBullets() {
    if (!state) return;
    const bullets = state.content.experiences.flatMap((e) => e.bullets).filter(Boolean).slice(0, 8);
    if (bullets.length === 0) {
      setFeedback({ variant: "error", message: "Add at least one experience bullet first." });
      return;
    }
    setAiBusy(true);
    setFeedback(null);
    try {
      await persistNow(state);
      setBulletProposal(await resumesApi.aiImproveBullets(resumeId, bullets, aiRole));
    } catch (err) {
      setFeedback({
        variant: "error",
        message: err instanceof ApiError ? err.message : "Bullet improvement failed.",
        traceId: err instanceof ApiError ? err.traceId : undefined,
      });
    } finally {
      setAiBusy(false);
    }
  }

  async function runAITailor() {
    if (!state || jdText.trim().length < 20) {
      setFeedback({ variant: "error", message: "Paste a job description (min 20 characters)." });
      return;
    }
    setAiBusy(true);
    setFeedback(null);
    try {
      await persistNow(state);
      setTailorProposal(await resumesApi.aiTailor(resumeId, jdTitle, jdText));
    } catch (err) {
      setFeedback({
        variant: "error",
        message: err instanceof ApiError ? err.message : "Job tailoring failed.",
        traceId: err instanceof ApiError ? err.traceId : undefined,
      });
    } finally {
      setAiBusy(false);
    }
  }

  async function runExport(fmt: "pdf" | "docx") {
    if (!state) return;
    setExportBusy(fmt);
    setFeedback(null);
    try {
      await persistNow(state);
      const res = await resumesApi.exportDocument(resumeId, fmt);
      const parityStr =
        res.parityScore !== null ? ` · Text parity ${Math.round(res.parityScore * 100)}%` : "";
      setFeedback({
        variant: "success",
        message: `Downloaded ${res.filename}${parityStr}.`,
      });
    } catch (err) {
      setFeedback({
        variant: "error",
        message: err instanceof ApiError ? err.message : `Failed to export ${fmt.toUpperCase()}.`,
        traceId: err instanceof ApiError ? err.traceId : undefined,
      });
    } finally {
      setExportBusy(null);
    }
  }

  async function runParityCheck() {
    if (!state) return;
    setExportBusy("check");
    setFeedback(null);
    try {
      await persistNow(state);
      const result = await resumesApi.checkExportParity(resumeId);
      setParityInfo(result);
      setFeedback({
        variant: result.passed ? "success" : "error",
        message: `PyMuPDF verification: ${result.pdf_pages} page(s), ${Math.round(
          result.token_parity_ratio * 100
        )}% DOCX/PDF text parity, selectable text ${
          result.selectable_text_verified ? "verified" : "missing"
        }.`,
      });
    } catch (err) {
      setFeedback({
        variant: "error",
        message: err instanceof ApiError ? err.message : "Export parity check failed.",
        traceId: err instanceof ApiError ? err.traceId : undefined,
      });
    } finally {
      setExportBusy(null);
    }
  }

  if (loading || !state) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-10 w-64" />
        <Skeleton className="h-[600px]" />
      </div>
    );
  }

  return (
    <div className="space-y-4 pb-16">
      {/* Top Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-zinc-200/80 bg-white p-3 dark:border-white/10 dark:bg-[#111116]">
        <div className="flex flex-wrap items-center gap-2.5">
          <Link href="/resumes">
            <Button variant="ghost" size="sm">
              <ArrowLeft className="h-4 w-4" />
              All Resumes
            </Button>
          </Link>
          <Input
            value={state.title}
            onChange={(e) => commitChange((p) => ({ ...p, title: e.target.value }))}
            className="w-56 font-semibold"
          />
          <Badge
            tone={
              saveState === "saved" ? "emerald" : saveState === "error" ? "amber" : "blue"
            }
          >
            {saveState === "saved"
              ? "Autosaved"
              : saveState === "saving"
                ? "Saving..."
                : saveState === "dirty"
                  ? "Unsaved edits"
                  : "Save retry needed"}
          </Badge>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Button size="sm" variant="outline" onClick={handleUndo} disabled={past.length === 0}>
            <Undo2 className="h-4 w-4" />
          </Button>
          <Button size="sm" variant="outline" onClick={handleRedo} disabled={future.length === 0}>
            <Redo2 className="h-4 w-4" />
          </Button>
          <Button size="sm" variant="outline" onClick={() => setVersionsOpen((v) => !v)}>
            <History className="h-4 w-4" />
            Versions ({versions.length})
          </Button>
          <Button size="sm" variant="secondary" onClick={handleCreateVersion}>
            <Save className="h-4 w-4" />
            Save Snapshot
          </Button>
          <Button
            size="sm"
            variant="outline"
            onClick={() => void runExport("docx")}
            disabled={exportBusy !== null}
          >
            <Download className="h-4 w-4" />
            {exportBusy === "docx" ? "Exporting..." : "DOCX"}
          </Button>
          <Button
            size="sm"
            onClick={() => void runExport("pdf")}
            disabled={exportBusy !== null}
          >
            <Download className="h-4 w-4" />
            {exportBusy === "pdf" ? "Exporting..." : "Export PDF"}
          </Button>
          <Button
            size="sm"
            variant="ghost"
            onClick={() => void runParityCheck()}
            disabled={exportBusy !== null}
            title="Verify PDF selectable text layer and DOCX layout parity"
          >
            <FileCheck2 className="h-4 w-4" />
            {parityInfo ? `${Math.round(parityInfo.token_parity_ratio * 100)}% Parity` : "Verify Export"}
          </Button>
          <Link href={`/ats?resumeId=${resumeId}`}>
            <Button size="sm" variant="outline">
              Analyze ATS
            </Button>
          </Link>
        </div>
      </div>

      {feedback && (
        <Alert variant={feedback.variant} message={feedback.message} traceId={feedback.traceId} />
      )}

      {versionsOpen && (
        <Card className="cp-glass">
          <CardHeader>
            <CardTitle>Version History</CardTitle>
          </CardHeader>
          <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
            {versions.map((v) => (
              <div
                key={v.id}
                className="flex items-center justify-between rounded-lg border border-zinc-200/80 bg-white/80 p-2.5 text-xs dark:border-white/10 dark:bg-[#111116]"
              >
                <div>
                  <p className="font-semibold">
                    v{v.version_number} · {v.change_note}
                  </p>
                  <p className="text-[11px] text-zinc-500">
                    {new Date(v.created_at).toLocaleString()}
                  </p>
                </div>
                <Button size="sm" variant="ghost" onClick={() => void handleRestoreVersion(v.id)}>
                  <RotateCcw className="h-3.5 w-3.5" />
                  Restore
                </Button>
              </div>
            ))}
          </div>
        </Card>
      )}

      {/* Split Screen Workspace */}
      <div className="grid gap-6 xl:grid-cols-2">
        {/* LEFT PANEL: Editor + Section Reorder + AI Assistant */}
        <div className="space-y-4">
          {/* Template & Section Order */}
          <Card>
            <CardHeader>
              <CardTitle>Template &amp; Section Order</CardTitle>
            </CardHeader>
            <div className="grid gap-2 sm:grid-cols-2">
              {RESUME_TEMPLATES.map((t) => (
                <button
                  key={t.id}
                  type="button"
                  onClick={() => commitChange((p) => ({ ...p, templateId: t.id }))}
                  className={`rounded-lg border px-3 py-2 text-left text-xs ${
                    state.templateId === t.id
                      ? "border-violet-500 bg-violet-500/15 font-semibold"
                      : "border-zinc-200 dark:border-white/10"
                  }`}
                >
                  {t.name}
                </button>
              ))}
            </div>
            <div className="mt-3 flex flex-wrap gap-1.5">
              {state.sectionOrder.map((sec, idx) => (
                <span
                  key={sec}
                  className="inline-flex items-center gap-1 rounded-md border border-zinc-200 px-2 py-1 text-xs capitalize dark:border-white/10"
                >
                  {sec}
                  <button
                    type="button"
                    aria-label={`Move ${sec} up`}
                    onClick={() => moveSection(idx, -1)}
                    className="text-zinc-400 hover:text-violet-500"
                  >
                    <ArrowUp className="h-3 w-3" />
                  </button>
                  <button
                    type="button"
                    aria-label={`Move ${sec} down`}
                    onClick={() => moveSection(idx, 1)}
                    className="text-zinc-400 hover:text-violet-500"
                  >
                    <ArrowDown className="h-3 w-3" />
                  </button>
                </span>
              ))}
            </div>
          </Card>

          {/* Contact & Summary */}
          <Card className="space-y-3">
            <CardTitle>Contact &amp; Summary</CardTitle>
            <div className="grid gap-2 sm:grid-cols-2">
              <Input
                placeholder="Full Name"
                value={state.content.contact.full_name}
                onChange={(e) =>
                  commitChange((p) => ({
                    ...p,
                    content: {
                      ...p.content,
                      contact: { ...p.content.contact, full_name: e.target.value },
                    },
                  }))
                }
              />
              <Input
                placeholder="Headline"
                value={state.content.headline}
                onChange={(e) =>
                  commitChange((p) => ({
                    ...p,
                    content: { ...p.content, headline: e.target.value },
                  }))
                }
              />
              <Input
                placeholder="Email"
                value={state.content.contact.email}
                onChange={(e) =>
                  commitChange((p) => ({
                    ...p,
                    content: {
                      ...p.content,
                      contact: { ...p.content.contact, email: e.target.value },
                    },
                  }))
                }
              />
              <Input
                placeholder="Location"
                value={state.content.contact.location}
                onChange={(e) =>
                  commitChange((p) => ({
                    ...p,
                    content: {
                      ...p.content,
                      contact: { ...p.content.contact, location: e.target.value },
                    },
                  }))
                }
              />
              <Input
                placeholder="Phone"
                value={state.content.contact.phone}
                onChange={(e) =>
                  commitChange((p) => ({
                    ...p,
                    content: {
                      ...p.content,
                      contact: { ...p.content.contact, phone: e.target.value },
                    },
                  }))
                }
              />
              <Input
                placeholder="LinkedIn URL"
                value={state.content.contact.linkedin_url}
                onChange={(e) =>
                  commitChange((p) => ({
                    ...p,
                    content: {
                      ...p.content,
                      contact: { ...p.content.contact, linkedin_url: e.target.value },
                    },
                  }))
                }
              />
              <Input
                placeholder="GitHub URL"
                value={state.content.contact.github_url}
                onChange={(e) =>
                  commitChange((p) => ({
                    ...p,
                    content: {
                      ...p.content,
                      contact: { ...p.content.contact, github_url: e.target.value },
                    },
                  }))
                }
              />
              <Input
                placeholder="Portfolio URL"
                value={state.content.contact.portfolio_url}
                onChange={(e) =>
                  commitChange((p) => ({
                    ...p,
                    content: {
                      ...p.content,
                      contact: { ...p.content.contact, portfolio_url: e.target.value },
                    },
                  }))
                }
              />
            </div>
            <Textarea
              placeholder="Professional summary (supports **bold** emphasis)"
              value={state.content.summary}
              onChange={(e) =>
                commitChange((p) => ({
                  ...p,
                  content: { ...p.content, summary: e.target.value },
                }))
              }
            />
          </Card>

          {/* Skills */}
          <Card className="space-y-3">
            <CardTitle>Skills</CardTitle>
            <Input
              placeholder="Technical skills (comma separated)"
              value={state.content.technical_skills.join(", ")}
              onChange={(e) =>
                commitChange((p) => ({
                  ...p,
                  content: {
                    ...p.content,
                    technical_skills: e.target.value
                      .split(",")
                      .map((s) => s.trim())
                      .filter(Boolean),
                  },
                }))
              }
            />
            <Input
              placeholder="Soft skills (comma separated)"
              value={state.content.soft_skills.join(", ")}
              onChange={(e) =>
                commitChange((p) => ({
                  ...p,
                  content: {
                    ...p.content,
                    soft_skills: e.target.value
                      .split(",")
                      .map((s) => s.trim())
                      .filter(Boolean),
                  },
                }))
              }
            />
          </Card>

          {/* Experience */}
          <Card className="space-y-3">
            <div className="flex items-center justify-between">
              <CardTitle>Experience &amp; Internships</CardTitle>
              <Button
                size="sm"
                variant="outline"
                onClick={() =>
                  commitChange((p) => ({
                    ...p,
                    content: {
                      ...p.content,
                      experiences: [
                        ...p.content.experiences,
                        {
                          role: "",
                          company: "",
                          location: "",
                          date_range: "",
                          entry_type: "full_time",
                          bullets: [""],
                        },
                      ],
                    },
                  }))
                }
              >
                <Plus className="h-3.5 w-3.5" />
                Add Role
              </Button>
            </div>
            {state.content.experiences.map((exp, idx) => (
              <div
                key={idx}
                className="space-y-2 rounded-lg border border-zinc-200/80 p-3 dark:border-white/10"
              >
                <div className="grid gap-2 sm:grid-cols-3">
                  <Input
                    placeholder="Role"
                    value={exp.role}
                    onChange={(e) =>
                      commitChange((p) => {
                        const list = [...p.content.experiences];
                        list[idx] = { ...exp, role: e.target.value };
                        return { ...p, content: { ...p.content, experiences: list } };
                      })
                    }
                  />
                  <Input
                    placeholder="Company"
                    value={exp.company}
                    onChange={(e) =>
                      commitChange((p) => {
                        const list = [...p.content.experiences];
                        list[idx] = { ...exp, company: e.target.value };
                        return { ...p, content: { ...p.content, experiences: list } };
                      })
                    }
                  />
                  <div className="flex gap-1">
                    <Input
                      placeholder="Dates"
                      value={exp.date_range}
                      onChange={(e) =>
                        commitChange((p) => {
                          const list = [...p.content.experiences];
                          list[idx] = { ...exp, date_range: e.target.value };
                          return { ...p, content: { ...p.content, experiences: list } };
                        })
                      }
                    />
                    <Button
                      size="sm"
                      variant="ghost"
                      className="text-rose-500"
                      onClick={() =>
                        commitChange((p) => ({
                          ...p,
                          content: {
                            ...p.content,
                            experiences: p.content.experiences.filter((_, i) => i !== idx),
                          },
                        }))
                      }
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </Button>
                  </div>
                </div>
                <Textarea
                  placeholder="One bullet per line..."
                  value={exp.bullets.join("\n")}
                  onChange={(e) =>
                    commitChange((p) => {
                      const list = [...p.content.experiences];
                      list[idx] = { ...exp, bullets: e.target.value.split("\n") };
                      return { ...p, content: { ...p.content, experiences: list } };
                    })
                  }
                />
              </div>
            ))}
          </Card>

          {/* Projects */}
          <Card className="space-y-3">
            <div className="flex items-center justify-between">
              <CardTitle>Projects</CardTitle>
              <Button
                size="sm"
                variant="outline"
                onClick={() =>
                  commitChange((p) => ({
                    ...p,
                    content: {
                      ...p.content,
                      projects: [
                        ...p.content.projects,
                        { name: "", url: "", tech_stack: [], bullets: [""] },
                      ],
                    },
                  }))
                }
              >
                <Plus className="h-3.5 w-3.5" />
                Add Project
              </Button>
            </div>
            {state.content.projects.map((proj, idx) => (
              <div
                key={idx}
                className="space-y-2 rounded-lg border border-zinc-200/80 p-3 dark:border-white/10"
              >
                <div className="grid gap-2 sm:grid-cols-3">
                  <Input
                    placeholder="Project Name"
                    value={proj.name}
                    onChange={(e) =>
                      commitChange((p) => {
                        const list = [...p.content.projects];
                        list[idx] = { ...proj, name: e.target.value };
                        return { ...p, content: { ...p.content, projects: list } };
                      })
                    }
                  />
                  <Input
                    placeholder="Tech stack (comma separated)"
                    value={proj.tech_stack.join(", ")}
                    onChange={(e) =>
                      commitChange((p) => {
                        const list = [...p.content.projects];
                        list[idx] = {
                          ...proj,
                          tech_stack: e.target.value
                            .split(",")
                            .map((s) => s.trim())
                            .filter(Boolean),
                        };
                        return { ...p, content: { ...p.content, projects: list } };
                      })
                    }
                  />
                  <div className="flex gap-1">
                    <Input
                      placeholder="Repo / Live URL"
                      value={proj.url}
                      onChange={(e) =>
                        commitChange((p) => {
                          const list = [...p.content.projects];
                          list[idx] = { ...proj, url: e.target.value };
                          return { ...p, content: { ...p.content, projects: list } };
                        })
                      }
                    />
                    <Button
                      size="sm"
                      variant="ghost"
                      className="text-rose-500"
                      onClick={() =>
                        commitChange((p) => ({
                          ...p,
                          content: {
                            ...p.content,
                            projects: p.content.projects.filter((_, i) => i !== idx),
                          },
                        }))
                      }
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </Button>
                  </div>
                </div>
                <Textarea
                  placeholder="One project bullet per line..."
                  value={proj.bullets.join("\n")}
                  onChange={(e) =>
                    commitChange((p) => {
                      const list = [...p.content.projects];
                      list[idx] = { ...proj, bullets: e.target.value.split("\n") };
                      return { ...p, content: { ...p.content, projects: list } };
                    })
                  }
                />
              </div>
            ))}
          </Card>

          {/* Education */}
          <Card className="space-y-3">
            <div className="flex items-center justify-between">
              <CardTitle>Education</CardTitle>
              <Button
                size="sm"
                variant="outline"
                onClick={() =>
                  commitChange((p) => ({
                    ...p,
                    content: {
                      ...p.content,
                      educations: [
                        ...p.content.educations,
                        { institution: "", degree: "", field_of_study: "", year: "", gpa: "" },
                      ],
                    },
                  }))
                }
              >
                <Plus className="h-3.5 w-3.5" />
                Add Education
              </Button>
            </div>
            {state.content.educations.map((edu, idx) => (
              <div
                key={idx}
                className="grid gap-2 rounded-lg border border-zinc-200/80 p-3 dark:border-white/10 sm:grid-cols-3"
              >
                <Input
                  placeholder="Institution"
                  value={edu.institution}
                  onChange={(e) =>
                    commitChange((p) => {
                      const list = [...p.content.educations];
                      list[idx] = { ...edu, institution: e.target.value };
                      return { ...p, content: { ...p.content, educations: list } };
                    })
                  }
                />
                <Input
                  placeholder="Degree (e.g. B.Tech)"
                  value={edu.degree}
                  onChange={(e) =>
                    commitChange((p) => {
                      const list = [...p.content.educations];
                      list[idx] = { ...edu, degree: e.target.value };
                      return { ...p, content: { ...p.content, educations: list } };
                    })
                  }
                />
                <Input
                  placeholder="Field of Study"
                  value={edu.field_of_study}
                  onChange={(e) =>
                    commitChange((p) => {
                      const list = [...p.content.educations];
                      list[idx] = { ...edu, field_of_study: e.target.value };
                      return { ...p, content: { ...p.content, educations: list } };
                    })
                  }
                />
                <Input
                  placeholder="Graduation Year"
                  value={edu.year}
                  onChange={(e) =>
                    commitChange((p) => {
                      const list = [...p.content.educations];
                      list[idx] = { ...edu, year: e.target.value };
                      return { ...p, content: { ...p.content, educations: list } };
                    })
                  }
                />
                <div className="flex gap-1 sm:col-span-2">
                  <Input
                    placeholder="GPA / Grade (optional)"
                    value={edu.gpa}
                    onChange={(e) =>
                      commitChange((p) => {
                        const list = [...p.content.educations];
                        list[idx] = { ...edu, gpa: e.target.value };
                        return { ...p, content: { ...p.content, educations: list } };
                      })
                    }
                  />
                  <Button
                    size="sm"
                    variant="ghost"
                    className="text-rose-500"
                    onClick={() =>
                      commitChange((p) => ({
                        ...p,
                        content: {
                          ...p.content,
                          educations: p.content.educations.filter((_, i) => i !== idx),
                        },
                      }))
                    }
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </Button>
                </div>
              </div>
            ))}
          </Card>

          {/* Certifications, Achievements & Languages */}
          <Card className="space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <CardTitle>Certifications, Achievements &amp; Languages</CardTitle>
              <div className="flex flex-wrap gap-1.5">
                <Button
                  size="sm"
                  variant="outline"
                  onClick={() =>
                    commitChange((p) => ({
                      ...p,
                      content: {
                        ...p.content,
                        certifications: [
                          ...p.content.certifications,
                          { name: "", issuer: "", credential_id: "" },
                        ],
                      },
                    }))
                  }
                >
                  <Plus className="h-3.5 w-3.5" />
                  Cert
                </Button>
                <Button
                  size="sm"
                  variant="outline"
                  onClick={() =>
                    commitChange((p) => ({
                      ...p,
                      content: {
                        ...p.content,
                        achievements: [
                          ...p.content.achievements,
                          { title: "", context: "", date_label: "" },
                        ],
                      },
                    }))
                  }
                >
                  <Plus className="h-3.5 w-3.5" />
                  Achievement
                </Button>
                <Button
                  size="sm"
                  variant="outline"
                  onClick={() =>
                    commitChange((p) => ({
                      ...p,
                      content: {
                        ...p.content,
                        languages: [...p.content.languages, { name: "", proficiency: "" }],
                      },
                    }))
                  }
                >
                  <Plus className="h-3.5 w-3.5" />
                  Language
                </Button>
              </div>
            </div>

            {state.content.certifications.map((cert, idx) => (
              <div key={`cert-${idx}`} className="grid gap-2 sm:grid-cols-3">
                <Input
                  placeholder="Certification Name"
                  value={cert.name}
                  onChange={(e) =>
                    commitChange((p) => {
                      const list = [...p.content.certifications];
                      list[idx] = { ...cert, name: e.target.value };
                      return { ...p, content: { ...p.content, certifications: list } };
                    })
                  }
                />
                <Input
                  placeholder="Issuer"
                  value={cert.issuer}
                  onChange={(e) =>
                    commitChange((p) => {
                      const list = [...p.content.certifications];
                      list[idx] = { ...cert, issuer: e.target.value };
                      return { ...p, content: { ...p.content, certifications: list } };
                    })
                  }
                />
                <div className="flex gap-1">
                  <Input
                    placeholder="Credential ID"
                    value={cert.credential_id}
                    onChange={(e) =>
                      commitChange((p) => {
                        const list = [...p.content.certifications];
                        list[idx] = { ...cert, credential_id: e.target.value };
                        return { ...p, content: { ...p.content, certifications: list } };
                      })
                    }
                  />
                  <Button
                    size="sm"
                    variant="ghost"
                    className="text-rose-500"
                    onClick={() =>
                      commitChange((p) => ({
                        ...p,
                        content: {
                          ...p.content,
                          certifications: p.content.certifications.filter((_, i) => i !== idx),
                        },
                      }))
                    }
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </Button>
                </div>
              </div>
            ))}

            {state.content.achievements.map((ach, idx) => (
              <div key={`ach-${idx}`} className="grid gap-2 sm:grid-cols-3">
                <Input
                  placeholder="Achievement Title"
                  value={ach.title}
                  onChange={(e) =>
                    commitChange((p) => {
                      const list = [...p.content.achievements];
                      list[idx] = { ...ach, title: e.target.value };
                      return { ...p, content: { ...p.content, achievements: list } };
                    })
                  }
                />
                <Input
                  placeholder="Context / Impact"
                  value={ach.context}
                  onChange={(e) =>
                    commitChange((p) => {
                      const list = [...p.content.achievements];
                      list[idx] = { ...ach, context: e.target.value };
                      return { ...p, content: { ...p.content, achievements: list } };
                    })
                  }
                />
                <div className="flex gap-1">
                  <Input
                    placeholder="Date / Year"
                    value={ach.date_label}
                    onChange={(e) =>
                      commitChange((p) => {
                        const list = [...p.content.achievements];
                        list[idx] = { ...ach, date_label: e.target.value };
                        return { ...p, content: { ...p.content, achievements: list } };
                      })
                    }
                  />
                  <Button
                    size="sm"
                    variant="ghost"
                    className="text-rose-500"
                    onClick={() =>
                      commitChange((p) => ({
                        ...p,
                        content: {
                          ...p.content,
                          achievements: p.content.achievements.filter((_, i) => i !== idx),
                        },
                      }))
                    }
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </Button>
                </div>
              </div>
            ))}

            {state.content.languages.map((lang, idx) => (
              <div key={`lang-${idx}`} className="flex gap-2">
                <Input
                  placeholder="Language (e.g. English)"
                  value={lang.name}
                  onChange={(e) =>
                    commitChange((p) => {
                      const list = [...p.content.languages];
                      list[idx] = { ...lang, name: e.target.value };
                      return { ...p, content: { ...p.content, languages: list } };
                    })
                  }
                />
                <Input
                  placeholder="Proficiency (e.g. Native, Fluent)"
                  value={lang.proficiency}
                  onChange={(e) =>
                    commitChange((p) => {
                      const list = [...p.content.languages];
                      list[idx] = { ...lang, proficiency: e.target.value };
                      return { ...p, content: { ...p.content, languages: list } };
                    })
                  }
                />
                <Button
                  size="sm"
                  variant="ghost"
                  className="text-rose-500"
                  onClick={() =>
                    commitChange((p) => ({
                      ...p,
                      content: {
                        ...p.content,
                        languages: p.content.languages.filter((_, i) => i !== idx),
                      },
                    }))
                  }
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </Button>
              </div>
            ))}
          </Card>

          {/* AI Writing Assistant & Job Tailoring (User Approval Required) */}
          <Card className="cp-glass space-y-3">
            <CardHeader>
              <div>
                <CardTitle className="flex items-center gap-2">
                  <Wand2 className="h-4 w-4 text-violet-500" />
                  AI Writing Assistant &amp; Job Tailoring
                </CardTitle>
                <CardDescription>
                  Truth-grounded proposals only — nothing changes until you click Approve &amp; Apply.
                </CardDescription>
              </div>
            </CardHeader>

            <div className="flex flex-wrap gap-2">
              <Input
                placeholder="Target role (optional)"
                value={aiRole}
                onChange={(e) => setAiRole(e.target.value)}
                className="flex-1"
              />
              <Button size="sm" onClick={runAISummary} disabled={aiBusy}>
                <Sparkles className="h-3.5 w-3.5" />
                Generate Summary
              </Button>
              <Button size="sm" variant="secondary" onClick={runAIBullets} disabled={aiBusy}>
                Improve Bullets
              </Button>
            </div>

            <div className="space-y-2 border-t border-violet-500/20 pt-3">
              <Input
                placeholder="Target Job Title (e.g. Backend Engineer)"
                value={jdTitle}
                onChange={(e) => setJdTitle(e.target.value)}
              />
              <Textarea
                placeholder="Paste target Job Description to tailor your resume without inventing qualifications..."
                value={jdText}
                onChange={(e) => setJdText(e.target.value)}
              />
              <Button size="sm" variant="outline" onClick={runAITailor} disabled={aiBusy}>
                {aiBusy ? "Running AI..." : "Tailor Resume to JD"}
              </Button>
            </div>

            {summaryProposal && (
              <div className="space-y-2 rounded-lg border border-violet-500/30 bg-white/80 p-3 text-xs dark:bg-[#111116]">
                <p className="font-semibold">Proposed Summary</p>
                <p>{summaryProposal.data.suggested_summary}</p>
                <Button
                  size="sm"
                  onClick={() => {
                    commitChange((p) => ({
                      ...p,
                      content: { ...p.content, summary: summaryProposal.data.suggested_summary },
                    }));
                    setSummaryProposal(null);
                  }}
                >
                  <Check className="h-3.5 w-3.5" />
                  Approve &amp; Apply Summary
                </Button>
              </div>
            )}

            {bulletProposal && (
              <div className="space-y-2 rounded-lg border border-blue-500/30 bg-white/80 p-3 text-xs dark:bg-[#111116]">
                <p className="font-semibold">Bullet Improvements</p>
                {bulletProposal.data.improvements.map((item, idx) => (
                  <div key={idx} className="space-y-1 border-b border-zinc-200/60 pb-2 dark:border-white/10">
                    <p className="text-zinc-500 line-through">{item.original_bullet}</p>
                    <p className="font-medium text-emerald-600 dark:text-emerald-400">
                      {item.improved_bullet}
                    </p>
                    {item.action_verbs_suggested.length > 0 && (
                      <p className="text-[11px] text-zinc-500">
                        Action verbs: {item.action_verbs_suggested.join(", ")}
                      </p>
                    )}
                    <Button
                      size="sm"
                      variant="secondary"
                      onClick={() => {
                        commitChange((p) => ({
                          ...p,
                          content: {
                            ...p.content,
                            experiences: p.content.experiences.map((exp) => ({
                              ...exp,
                              bullets: exp.bullets.map((b) =>
                                b.trim() === item.original_bullet.trim() ? item.improved_bullet : b
                              ),
                            })),
                          },
                        }));
                      }}
                    >
                      Approve Rewrite
                    </Button>
                  </div>
                ))}
              </div>
            )}

            {tailorProposal && (
              <div className="space-y-2 rounded-lg border border-violet-500/30 bg-white/80 p-3 text-xs dark:bg-[#111116]">
                <p className="font-semibold">Job Tailoring Proposal</p>
                <p>{tailorProposal.data.tailored_summary}</p>
                {tailorProposal.data.missing_jd_skills_gap_warning.length > 0 && (
                  <p className="text-amber-600 dark:text-amber-400">
                    Missing skills (not invented):{" "}
                    {tailorProposal.data.missing_jd_skills_gap_warning.join(", ")}
                  </p>
                )}
                <Button
                  size="sm"
                  onClick={() => {
                    commitChange((p) => ({
                      ...p,
                      content: { ...p.content, summary: tailorProposal.data.tailored_summary },
                    }));
                    setTailorProposal(null);
                  }}
                >
                  <Check className="h-3.5 w-3.5" />
                  Approve Tailored Summary
                </Button>
              </div>
            )}
          </Card>
        </div>

        {/* RIGHT PANEL: Live ATS Resume Preview */}
        <div className="xl:sticky xl:top-20 xl:self-start">
          <div className="mb-2 flex items-center justify-between text-xs text-zinc-500">
            <span>Live ATS-Safe Template Preview</span>
            <span className="capitalize">{state.templateId.replace("_", " ")}</span>
          </div>
          <ResumePreview
            templateId={state.templateId}
            sectionOrder={state.sectionOrder}
            content={state.content}
          />
        </div>
      </div>
    </div>
  );
}
