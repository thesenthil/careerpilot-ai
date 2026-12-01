"use client";

import { Plus, Trash2 } from "lucide-react";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Textarea } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { ApiError } from "@/lib/api/client";
import { profilesApi } from "@/lib/api/profiles";
import type { ExperienceLevel, ProfileDetail, ProfileSummary } from "@/lib/api/types";

export default function ProfilePage() {
  const [summaries, setSummaries] = useState<ProfileSummary[]>([]);
  const [active, setActive] = useState<ProfileDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [feedback, setFeedback] = useState<{
    variant: "success" | "error";
    message: string;
    traceId?: string;
  } | null>(null);

  // Editable core fields
  const [headline, setHeadline] = useState("");
  const [summary, setSummary] = useState("");
  const [targetRolesInput, setTargetRolesInput] = useState("");
  const [experienceLevel, setExperienceLevel] = useState<ExperienceLevel>("entry");

  // Quick-add forms
  const [newSkill, setNewSkill] = useState("");
  const [expRole, setExpRole] = useState("");
  const [expCompany, setExpCompany] = useState("");
  const [expBullets, setExpBullets] = useState("");
  const [projName, setProjName] = useState("");
  const [projStack, setProjStack] = useState("");
  const [eduSchool, setEduSchool] = useState("");
  const [eduDegree, setEduDegree] = useState("");

  const loadProfile = useCallback(async (profileId?: string) => {
    setLoading(true);
    try {
      const list = await profilesApi.list();
      setSummaries(list);
      const targetId = profileId || list[0]?.id;
      if (targetId) {
        const detail = await profilesApi.get(targetId);
        setActive(detail);
        setHeadline(detail.headline);
        setSummary(detail.summary);
        setTargetRolesInput(detail.target_roles.join(", "));
        setExperienceLevel(detail.experience_level as ExperienceLevel);
      }
    } catch (err) {
      setFeedback({
        variant: "error",
        message: err instanceof ApiError ? err.message : "Failed to load profile.",
        traceId: err instanceof ApiError ? err.traceId : undefined,
      });
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadProfile();
  }, [loadProfile]);

  async function handleSaveOverview(e: FormEvent) {
    e.preventDefault();
    if (!active) return;
    setSaving(true);
    setFeedback(null);
    try {
      const updated = await profilesApi.update(active.id, {
        headline,
        summary,
        experience_level: experienceLevel,
        target_roles: targetRolesInput
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean),
      });
      setActive(updated);
      setFeedback({ variant: "success", message: "Master Profile overview saved." });
    } catch (err) {
      setFeedback({
        variant: "error",
        message: err instanceof ApiError ? err.message : "Failed to save overview.",
        traceId: err instanceof ApiError ? err.traceId : undefined,
      });
    } finally {
      setSaving(false);
    }
  }

  async function handleAddSkill(e: FormEvent) {
    e.preventDefault();
    if (!active || !newSkill.trim()) return;
    setFeedback(null);
    try {
      await profilesApi.addSkill(active.id, { name: newSkill.trim() });
      setNewSkill("");
      await loadProfile(active.id);
    } catch (err) {
      setFeedback({
        variant: "error",
        message: err instanceof ApiError ? err.message : "Failed to add skill.",
      });
    }
  }

  async function handleAddExperience(e: FormEvent) {
    e.preventDefault();
    if (!active || !expRole.trim() || !expCompany.trim()) return;
    setFeedback(null);
    try {
      await profilesApi.addExperience(active.id, {
        role: expRole.trim(),
        company: expCompany.trim(),
        bullets_md: expBullets.trim(),
      });
      setExpRole("");
      setExpCompany("");
      setExpBullets("");
      await loadProfile(active.id);
    } catch (err) {
      setFeedback({
        variant: "error",
        message: err instanceof ApiError ? err.message : "Failed to add experience.",
      });
    }
  }

  async function handleAddProject(e: FormEvent) {
    e.preventDefault();
    if (!active || !projName.trim()) return;
    setFeedback(null);
    try {
      await profilesApi.addProject(active.id, {
        name: projName.trim(),
        tech_stack: projStack
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean),
      });
      setProjName("");
      setProjStack("");
      await loadProfile(active.id);
    } catch (err) {
      setFeedback({
        variant: "error",
        message: err instanceof ApiError ? err.message : "Failed to add project.",
      });
    }
  }

  async function handleAddEducation(e: FormEvent) {
    e.preventDefault();
    if (!active || !eduSchool.trim() || !eduDegree.trim()) return;
    setFeedback(null);
    try {
      await profilesApi.addEducation(active.id, {
        institution: eduSchool.trim(),
        degree: eduDegree.trim(),
      });
      setEduSchool("");
      setEduDegree("");
      await loadProfile(active.id);
    } catch (err) {
      setFeedback({
        variant: "error",
        message: err instanceof ApiError ? err.message : "Failed to add education.",
      });
    }
  }

  if (loading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-8 w-56" />
        <Skeleton className="h-64" />
        <Skeleton className="h-48" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Master Profile</h1>
          <p className="text-sm text-zinc-500 dark:text-zinc-400">
            Single source of truth for your verified skills, experience, projects, and education.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {summaries.map((s) => (
            <Button
              key={s.id}
              variant={s.id === active?.id ? "primary" : "outline"}
              size="sm"
              onClick={() => void loadProfile(s.id)}
            >
              {s.name}
            </Button>
          ))}
        </div>
      </div>

      {feedback && (
        <Alert
          variant={feedback.variant}
          message={feedback.message}
          traceId={feedback.traceId}
        />
      )}

      {active && (
        <div className="grid gap-6 lg:grid-cols-2">
          {/* Overview Form */}
          <Card className="lg:col-span-2">
            <CardHeader>
              <div>
                <CardTitle>Career Headline &amp; Summary</CardTitle>
                <CardDescription>
                  Used by upcoming Resume Builder and ATS ClaimCheck modules.
                </CardDescription>
              </div>
              <Badge tone="emerald">Persisted in PostgreSQL</Badge>
            </CardHeader>
            <form onSubmit={handleSaveOverview} className="space-y-4">
              <div className="grid gap-4 sm:grid-cols-2">
                <div className="space-y-1.5">
                  <label className="text-xs font-medium">Headline</label>
                  <Input
                    placeholder="e.g. Full-Stack & AI Engineer"
                    value={headline}
                    onChange={(e) => setHeadline(e.target.value)}
                  />
                </div>
                <div className="space-y-1.5">
                  <label className="text-xs font-medium">Experience Level</label>
                  <select
                    value={experienceLevel}
                    onChange={(e) => setExperienceLevel(e.target.value as ExperienceLevel)}
                    className="w-full rounded-lg border border-zinc-200 bg-white px-3 py-2 text-sm dark:border-white/10 dark:bg-[#18181f]"
                  >
                    <option value="student">Student</option>
                    <option value="intern">Intern</option>
                    <option value="entry">Entry / Fresher</option>
                    <option value="mid">Mid-Level</option>
                    <option value="senior">Senior</option>
                    <option value="lead">Lead / Staff</option>
                  </select>
                </div>
              </div>

              <div className="space-y-1.5">
                <label className="text-xs font-medium">Target Roles (comma separated)</label>
                <Input
                  placeholder="Backend Engineer, ML Engineer"
                  value={targetRolesInput}
                  onChange={(e) => setTargetRolesInput(e.target.value)}
                />
              </div>

              <div className="space-y-1.5">
                <label className="text-xs font-medium">Professional Summary</label>
                <Textarea
                  placeholder="Summarize your core engineering impact..."
                  value={summary}
                  onChange={(e) => setSummary(e.target.value)}
                />
              </div>

              <Button type="submit" disabled={saving}>
                {saving ? "Saving..." : "Save Profile Overview"}
              </Button>
            </form>
          </Card>

          {/* Skills */}
          <Card>
            <CardHeader>
              <CardTitle>Skills ({active.skills.length})</CardTitle>
            </CardHeader>
            <form onSubmit={handleAddSkill} className="mb-4 flex gap-2">
              <Input
                placeholder="Add skill (e.g. TypeScript, FastAPI)"
                value={newSkill}
                onChange={(e) => setNewSkill(e.target.value)}
              />
              <Button type="submit" size="sm">
                <Plus className="h-4 w-4" />
                Add
              </Button>
            </form>
            <div className="flex flex-wrap gap-2">
              {active.skills.length === 0 ? (
                <p className="text-xs text-zinc-500">No skills added yet.</p>
              ) : (
                active.skills.map((sk) => (
                  <span
                    key={sk.id}
                    className="inline-flex items-center gap-1.5 rounded-full border border-zinc-200 px-3 py-1 text-xs dark:border-white/10"
                  >
                    {sk.name}
                    <button
                      type="button"
                      aria-label={`Remove ${sk.name}`}
                      onClick={async () => {
                        await profilesApi.deleteSkill(active.id, sk.id);
                        await loadProfile(active.id);
                      }}
                      className="text-zinc-400 hover:text-rose-500"
                    >
                      <Trash2 className="h-3 w-3" />
                    </button>
                  </span>
                ))
              )}
            </div>
          </Card>

          {/* Education */}
          <Card>
            <CardHeader>
              <CardTitle>Education ({active.educations.length})</CardTitle>
            </CardHeader>
            <form onSubmit={handleAddEducation} className="mb-4 space-y-2">
              <Input
                placeholder="Institution"
                value={eduSchool}
                onChange={(e) => setEduSchool(e.target.value)}
              />
              <div className="flex gap-2">
                <Input
                  placeholder="Degree (e.g. B.Tech CS)"
                  value={eduDegree}
                  onChange={(e) => setEduDegree(e.target.value)}
                />
                <Button type="submit" size="sm">
                  <Plus className="h-4 w-4" />
                  Add
                </Button>
              </div>
            </form>
            <div className="space-y-2">
              {active.educations.map((ed) => (
                <div
                  key={ed.id}
                  className="flex items-center justify-between rounded-lg border border-zinc-200/80 p-3 text-xs dark:border-white/10"
                >
                  <div>
                    <p className="font-semibold">{ed.degree}</p>
                    <p className="text-zinc-500">{ed.institution}</p>
                  </div>
                  <button
                    type="button"
                    aria-label="Delete education"
                    onClick={async () => {
                      await profilesApi.deleteEducation(active.id, ed.id);
                      await loadProfile(active.id);
                    }}
                    className="text-zinc-400 hover:text-rose-500"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              ))}
            </div>
          </Card>

          {/* Experience */}
          <Card>
            <CardHeader>
              <CardTitle>Experience ({active.experiences.length})</CardTitle>
            </CardHeader>
            <form onSubmit={handleAddExperience} className="mb-4 space-y-2">
              <div className="grid gap-2 sm:grid-cols-2">
                <Input
                  placeholder="Role"
                  value={expRole}
                  onChange={(e) => setExpRole(e.target.value)}
                />
                <Input
                  placeholder="Company"
                  value={expCompany}
                  onChange={(e) => setExpCompany(e.target.value)}
                />
              </div>
              <Textarea
                placeholder="- Key impact bullet..."
                value={expBullets}
                onChange={(e) => setExpBullets(e.target.value)}
              />
              <Button type="submit" size="sm">
                <Plus className="h-4 w-4" />
                Add Experience
              </Button>
            </form>
            <div className="space-y-2">
              {active.experiences.map((exp) => (
                <div
                  key={exp.id}
                  className="flex items-start justify-between rounded-lg border border-zinc-200/80 p-3 text-xs dark:border-white/10"
                >
                  <div>
                    <p className="font-semibold">
                      {exp.role} · {exp.company}
                    </p>
                    {exp.bullets_md && (
                      <p className="mt-1 whitespace-pre-line text-zinc-500">{exp.bullets_md}</p>
                    )}
                  </div>
                  <button
                    type="button"
                    aria-label="Delete experience"
                    onClick={async () => {
                      await profilesApi.deleteExperience(active.id, exp.id);
                      await loadProfile(active.id);
                    }}
                    className="text-zinc-400 hover:text-rose-500"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              ))}
            </div>
          </Card>

          {/* Projects */}
          <Card>
            <CardHeader>
              <CardTitle>Projects ({active.projects.length})</CardTitle>
            </CardHeader>
            <form onSubmit={handleAddProject} className="mb-4 space-y-2">
              <Input
                placeholder="Project name"
                value={projName}
                onChange={(e) => setProjName(e.target.value)}
              />
              <div className="flex gap-2">
                <Input
                  placeholder="Tech stack (comma separated)"
                  value={projStack}
                  onChange={(e) => setProjStack(e.target.value)}
                />
                <Button type="submit" size="sm">
                  <Plus className="h-4 w-4" />
                  Add
                </Button>
              </div>
            </form>
            <div className="space-y-2">
              {active.projects.map((proj) => (
                <div
                  key={proj.id}
                  className="flex items-center justify-between rounded-lg border border-zinc-200/80 p-3 text-xs dark:border-white/10"
                >
                  <div>
                    <p className="font-semibold">{proj.name}</p>
                    {proj.tech_stack.length > 0 && (
                      <p className="text-zinc-500">{proj.tech_stack.join(" · ")}</p>
                    )}
                  </div>
                  <button
                    type="button"
                    aria-label="Delete project"
                    onClick={async () => {
                      await profilesApi.deleteProject(active.id, proj.id);
                      await loadProfile(active.id);
                    }}
                    className="text-zinc-400 hover:text-rose-500"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              ))}
            </div>
          </Card>
        </div>
      )}
    </div>
  );
}
