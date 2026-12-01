"use client";

import Link from "next/link";
import { Award, Check, Globe, Plus, Sparkles, Star, Trash2, UploadCloud, X } from "lucide-react";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Textarea } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { ApiError } from "@/lib/api/client";
import { profilesApi } from "@/lib/api/profiles";
import type {
  CareerPreferences,
  ContactInfo,
  ExperienceEntryType,
  ExperienceLevel,
  LanguageProficiency,
  ProfileDetail,
  ProfileSummary,
  SkillType,
} from "@/lib/api/types";

const EMPTY_CONTACT: ContactInfo = {
  full_name: "",
  email: "",
  phone: "",
  location: "",
  linkedin_url: "",
  github_url: "",
  portfolio_url: "",
  website_url: "",
};

const EMPTY_PREFS: CareerPreferences = {
  desired_locations: [],
  work_modes: [],
  employment_types: [],
  target_salary_currency: "USD",
  target_salary_min: null,
  availability: "",
  relocation_open: false,
};

export default function ProfilePage() {
  const [summaries, setSummaries] = useState<ProfileSummary[]>([]);
  const [active, setActive] = useState<ProfileDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [savingOverview, setSavingOverview] = useState(false);
  const [savingPrefs, setSavingPrefs] = useState(false);

  const [newProfileOpen, setNewProfileOpen] = useState(false);
  const [newProfileName, setNewProfileName] = useState("");
  const [newProfileLevel, setNewProfileLevel] = useState<ExperienceLevel>("fresher");

  const [feedback, setFeedback] = useState<{
    variant: "success" | "error";
    message: string;
    traceId?: string;
  } | null>(null);

  // Editable overview & personal info
  const [headline, setHeadline] = useState("");
  const [summary, setSummary] = useState("");
  const [targetRolesInput, setTargetRolesInput] = useState("");
  const [experienceLevel, setExperienceLevel] = useState<ExperienceLevel>("entry");
  const [contact, setContact] = useState<ContactInfo>(EMPTY_CONTACT);

  // Career preferences
  const [prefs, setPrefs] = useState<CareerPreferences>(EMPTY_PREFS);
  const [desiredLocInput, setDesiredLocInput] = useState("");
  const [salaryMinInput, setSalaryMinInput] = useState("");

  // Quick-add sub-resources
  const [newSkill, setNewSkill] = useState("");
  const [newSkillType, setNewSkillType] = useState<SkillType>("technical");
  const [newSkillCategory, setNewSkillCategory] = useState("Technical");
  const [newSkillProficiency, setNewSkillProficiency] = useState(3);

  const [expRole, setExpRole] = useState("");
  const [expCompany, setExpCompany] = useState("");
  const [expLocation, setExpLocation] = useState("");
  const [expType, setExpType] = useState<ExperienceEntryType>("full_time");
  const [expBullets, setExpBullets] = useState("");

  const [projName, setProjName] = useState("");
  const [projUrl, setProjUrl] = useState("");
  const [projStack, setProjStack] = useState("");
  const [projBullets, setProjBullets] = useState("");

  const [eduSchool, setEduSchool] = useState("");
  const [eduDegree, setEduDegree] = useState("");
  const [eduField, setEduField] = useState("");
  const [eduEndYear, setEduEndYear] = useState("");
  const [eduGpa, setEduGpa] = useState("");

  const [certName, setCertName] = useState("");
  const [certIssuer, setCertIssuer] = useState("");
  const [certCredId, setCertCredId] = useState("");
  const [certUrl, setCertUrl] = useState("");

  const [achTitle, setAchTitle] = useState("");
  const [achIssuer, setAchIssuer] = useState("");
  const [achDate, setAchDate] = useState("");
  const [achDesc, setAchDesc] = useState("");

  const [langName, setLangName] = useState("");
  const [langProficiency, setLangProficiency] = useState<LanguageProficiency>("Professional");

  const showNotice = useCallback(
    (next: { variant: "success" | "error"; message: string; traceId?: string }) => {
      setFeedback(next);
    },
    []
  );

  useEffect(() => {
    if (!feedback || feedback.variant !== "success") return;
    const timer = window.setTimeout(() => setFeedback(null), 5000);
    return () => window.clearTimeout(timer);
  }, [feedback]);

  const hydrateDetail = useCallback((detail: ProfileDetail) => {
    setActive(detail);
    setHeadline(detail.headline);
    setSummary(detail.summary);
    setTargetRolesInput(detail.target_roles.join(", "));
    setExperienceLevel(detail.experience_level as ExperienceLevel);
    setContact({ ...EMPTY_CONTACT, ...detail.contact_json });
    const p = { ...EMPTY_PREFS, ...detail.career_preferences_json };
    setPrefs(p);
    setDesiredLocInput((p.desired_locations || []).join(", "));
    setSalaryMinInput(p.target_salary_min != null ? String(p.target_salary_min) : "");
  }, []);

  const loadProfile = useCallback(
    async (profileId?: string) => {
      setLoading(true);
      try {
        const list = await profilesApi.list();
        setSummaries(list);
        const targetId = profileId || list[0]?.id;
        if (targetId) {
          const detail = await profilesApi.get(targetId);
          hydrateDetail(detail);
        }
      } catch (err) {
        showNotice({
          variant: "error",
          message: err instanceof ApiError ? err.message : "Failed to load profile.",
          traceId: err instanceof ApiError ? err.traceId : undefined,
        });
      } finally {
        setLoading(false);
      }
    },
    [hydrateDetail, showNotice]
  );

  useEffect(() => {
    void loadProfile();
  }, [loadProfile]);

  async function handleCreateProfile(e: FormEvent) {
    e.preventDefault();
    if (!newProfileName.trim()) return;
    try {
      const created = await profilesApi.create({
        name: newProfileName.trim(),
        experience_level: newProfileLevel,
      });
      setNewProfileName("");
      setNewProfileOpen(false);
      await loadProfile(created.id);
      showNotice({ variant: "success", message: `Created profile "${created.name}".` });
    } catch (err) {
      showNotice({
        variant: "error",
        message: err instanceof ApiError ? err.message : "Failed to create profile.",
      });
    }
  }

  async function handleSetDefault(profileId: string) {
    try {
      await profilesApi.update(profileId, { is_default: true });
      await loadProfile(profileId);
      showNotice({ variant: "success", message: "Default career profile updated." });
    } catch (err) {
      showNotice({
        variant: "error",
        message: err instanceof ApiError ? err.message : "Failed to set default profile.",
      });
    }
  }

  async function handleDeleteProfile(profileId: string) {
    if (summaries.length <= 1) return;
    try {
      await profilesApi.remove(profileId);
      await loadProfile();
      showNotice({ variant: "success", message: "Profile removed." });
    } catch (err) {
      showNotice({
        variant: "error",
        message: err instanceof ApiError ? err.message : "Failed to delete profile.",
      });
    }
  }

  async function handleSaveOverview(e: FormEvent) {
    e.preventDefault();
    if (!active) return;
    setSavingOverview(true);
    try {
      const updated = await profilesApi.update(active.id, {
        headline,
        summary,
        experience_level: experienceLevel,
        contact_json: contact,
        target_roles: targetRolesInput
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean),
      });
      hydrateDetail(updated);
      showNotice({ variant: "success", message: "Personal info & overview saved." });
    } catch (err) {
      showNotice({
        variant: "error",
        message: err instanceof ApiError ? err.message : "Failed to save overview.",
        traceId: err instanceof ApiError ? err.traceId : undefined,
      });
    } finally {
      setSavingOverview(false);
    }
  }

  async function handleSavePreferences(e: FormEvent) {
    e.preventDefault();
    if (!active) return;
    setSavingPrefs(true);
    try {
      const parsedMin = salaryMinInput.trim() ? Number.parseInt(salaryMinInput.trim(), 10) : null;
      const updated = await profilesApi.update(active.id, {
        career_preferences_json: {
          ...prefs,
          desired_locations: desiredLocInput
            .split(",")
            .map((s) => s.trim())
            .filter(Boolean),
          target_salary_min: Number.isFinite(parsedMin) ? parsedMin : null,
        },
      });
      hydrateDetail(updated);
      showNotice({ variant: "success", message: "Career preferences saved." });
    } catch (err) {
      showNotice({
        variant: "error",
        message: err instanceof ApiError ? err.message : "Failed to save preferences.",
      });
    } finally {
      setSavingPrefs(false);
    }
  }

  function toggleArrayPref<T extends string>(list: T[], value: T): T[] {
    return list.includes(value) ? list.filter((i) => i !== value) : [...list, value];
  }

  async function handleAddSkill(e: FormEvent) {
    e.preventDefault();
    if (!active || !newSkill.trim()) return;
    try {
      await profilesApi.addSkill(active.id, {
        name: newSkill.trim(),
        skill_type: newSkillType,
        category: newSkillType === "soft" ? "Soft Skill" : newSkillCategory.trim() || "Technical",
        proficiency: newSkillProficiency,
      });
      setNewSkill("");
      await loadProfile(active.id);
      showNotice({ variant: "success", message: "Skill added to Master Profile." });
    } catch (err) {
      showNotice({
        variant: "error",
        message: err instanceof ApiError ? err.message : "Failed to add skill.",
      });
    }
  }

  async function handleAddExperience(e: FormEvent) {
    e.preventDefault();
    if (!active || !expRole.trim() || !expCompany.trim()) return;
    try {
      await profilesApi.addExperience(active.id, {
        role: expRole.trim(),
        company: expCompany.trim(),
        location: expLocation.trim(),
        entry_type: expType,
        is_internship: expType === "internship",
        bullets_md: expBullets.trim(),
      });
      setExpRole("");
      setExpCompany("");
      setExpLocation("");
      setExpBullets("");
      await loadProfile(active.id);
      showNotice({ variant: "success", message: "Experience / internship entry saved." });
    } catch (err) {
      showNotice({
        variant: "error",
        message: err instanceof ApiError ? err.message : "Failed to add experience.",
      });
    }
  }

  async function handleAddProject(e: FormEvent) {
    e.preventDefault();
    if (!active || !projName.trim()) return;
    try {
      await profilesApi.addProject(active.id, {
        name: projName.trim(),
        url: projUrl.trim(),
        bullets_md: projBullets.trim(),
        tech_stack: projStack
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean),
      });
      setProjName("");
      setProjUrl("");
      setProjStack("");
      setProjBullets("");
      await loadProfile(active.id);
      showNotice({ variant: "success", message: "Project added." });
    } catch (err) {
      showNotice({
        variant: "error",
        message: err instanceof ApiError ? err.message : "Failed to add project.",
      });
    }
  }

  async function handleAddEducation(e: FormEvent) {
    e.preventDefault();
    if (!active || !eduSchool.trim() || !eduDegree.trim()) return;
    try {
      const parsedEnd = eduEndYear.trim() ? Number.parseInt(eduEndYear.trim(), 10) : null;
      await profilesApi.addEducation(active.id, {
        institution: eduSchool.trim(),
        degree: eduDegree.trim(),
        field_of_study: eduField.trim(),
        end_year: Number.isFinite(parsedEnd) ? parsedEnd : null,
        gpa: eduGpa.trim(),
      });
      setEduSchool("");
      setEduDegree("");
      setEduField("");
      setEduEndYear("");
      setEduGpa("");
      await loadProfile(active.id);
      showNotice({ variant: "success", message: "Education added." });
    } catch (err) {
      showNotice({
        variant: "error",
        message: err instanceof ApiError ? err.message : "Failed to add education.",
      });
    }
  }

  async function handleAddCertification(e: FormEvent) {
    e.preventDefault();
    if (!active || !certName.trim() || !certIssuer.trim()) return;
    try {
      await profilesApi.addCertification(active.id, {
        name: certName.trim(),
        issuer: certIssuer.trim(),
        credential_id: certCredId.trim(),
        verify_url: certUrl.trim(),
      });
      setCertName("");
      setCertIssuer("");
      setCertCredId("");
      setCertUrl("");
      await loadProfile(active.id);
      showNotice({ variant: "success", message: "Certification saved." });
    } catch (err) {
      showNotice({
        variant: "error",
        message: err instanceof ApiError ? err.message : "Failed to add certification.",
      });
    }
  }

  async function handleAddAchievement(e: FormEvent) {
    e.preventDefault();
    if (!active || !achTitle.trim()) return;
    try {
      await profilesApi.addAchievement(active.id, {
        title: achTitle.trim(),
        issuer_or_context: achIssuer.trim(),
        date_label: achDate.trim(),
        description_md: achDesc.trim(),
      });
      setAchTitle("");
      setAchIssuer("");
      setAchDate("");
      setAchDesc("");
      await loadProfile(active.id);
      showNotice({ variant: "success", message: "Achievement saved." });
    } catch (err) {
      showNotice({
        variant: "error",
        message: err instanceof ApiError ? err.message : "Failed to add achievement.",
      });
    }
  }

  async function handleAddLanguage(e: FormEvent) {
    e.preventDefault();
    if (!active || !langName.trim()) return;
    try {
      await profilesApi.addLanguage(active.id, {
        name: langName.trim(),
        proficiency: langProficiency,
      });
      setLangName("");
      await loadProfile(active.id);
      showNotice({ variant: "success", message: "Language added." });
    } catch (err) {
      showNotice({
        variant: "error",
        message: err instanceof ApiError ? err.message : "Failed to add language.",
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

  const technicalSkills = active?.skills.filter((s) => s.skill_type !== "soft") ?? [];
  const softSkills = active?.skills.filter((s) => s.skill_type === "soft") ?? [];

  return (
    <div className="space-y-6 pb-16">
      {/* Sticky Floating Save Toast (Always Visible on Any Scroll Position) */}
      {feedback && (
        <div className="fixed right-5 bottom-5 z-50 w-full max-w-sm shadow-xl">
          <div className="relative">
            <Alert
              variant={feedback.variant}
              message={feedback.message}
              traceId={feedback.traceId}
              className="bg-white/95 pr-9 backdrop-blur-md dark:bg-[#14141b]/95"
            />
            <button
              type="button"
              aria-label="Dismiss notification"
              onClick={() => setFeedback(null)}
              className="absolute top-3 right-3 rounded p-0.5 opacity-60 hover:opacity-100"
            >
              <X className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>
      )}

      {/* Header + Multi-Profile Switcher */}
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Master Career Profile</h1>
          <p className="text-sm text-zinc-500 dark:text-zinc-400">
            Verified evidence store powering Resume Builder, ATS Analysis, and your future Career Twin.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {summaries.map((s) => (
            <Button
              key={s.id}
              variant={s.id === active?.id ? "primary" : "outline"}
              size="sm"
              onClick={() => void loadProfile(s.id)}
            >
              {s.is_default && <Star className="h-3.5 w-3.5" />}
              {s.name}
            </Button>
          ))}
          <Button
            variant="secondary"
            size="sm"
            onClick={() => setNewProfileOpen((prev) => !prev)}
          >
            <Plus className="h-4 w-4" />
            New Profile
          </Button>
          <Link href="/resumes/upload">
            <Button variant="outline" size="sm">
              <UploadCloud className="h-4 w-4" />
              Import Resume
            </Button>
          </Link>
        </div>
      </div>

      {/* Create New Profile Bar */}
      {newProfileOpen && (
        <Card className="cp-glass">
          <form onSubmit={handleCreateProfile} className="flex flex-wrap items-end gap-3">
            <div className="min-w-[200px] flex-1 space-y-1">
              <label className="text-xs font-medium">Profile Name</label>
              <Input
                placeholder="e.g. Backend SWE / ML Intern"
                value={newProfileName}
                onChange={(e) => setNewProfileName(e.target.value)}
                required
              />
            </div>
            <div className="w-48 space-y-1">
              <label className="text-xs font-medium">Track</label>
              <select
                value={newProfileLevel}
                onChange={(e) => setNewProfileLevel(e.target.value as ExperienceLevel)}
                className="w-full rounded-lg border border-zinc-200 bg-white px-3 py-2 text-sm dark:border-white/10 dark:bg-[#18181f]"
              >
                <option value="student">Student</option>
                <option value="intern">Intern</option>
                <option value="fresher">Fresher</option>
                <option value="entry">Entry Level</option>
                <option value="mid">Mid-Level</option>
                <option value="senior">Senior</option>
                <option value="lead">Lead / Staff</option>
              </select>
            </div>
            <Button type="submit" size="md">
              Create Profile
            </Button>
            <Button
              type="button"
              variant="ghost"
              size="md"
              onClick={() => setNewProfileOpen(false)}
            >
              Cancel
            </Button>
          </form>
        </Card>
      )}

      {active && (
        <div className="grid gap-6 lg:grid-cols-2">
          {/* Personal Information, Links & Overview */}
          <Card className="lg:col-span-2">
            <CardHeader>
              <div>
                <CardTitle>Personal Information, Links &amp; Summary</CardTitle>
                <CardDescription>
                  Profile: <strong>{active.name}</strong> · Track:{" "}
                  <span className="capitalize">{active.experience_level}</span>
                </CardDescription>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                {!active.is_default && (
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => void handleSetDefault(active.id)}
                  >
                    <Check className="h-3.5 w-3.5" />
                    Set Default
                  </Button>
                )}
                {summaries.length > 1 && (
                  <Button
                    size="sm"
                    variant="ghost"
                    className="text-rose-500 hover:text-rose-600"
                    onClick={() => void handleDeleteProfile(active.id)}
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                    Delete Profile
                  </Button>
                )}
                <Badge tone="emerald">Persisted in PostgreSQL</Badge>
              </div>
            </CardHeader>

            <form onSubmit={handleSaveOverview} className="space-y-4">
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                <div className="space-y-1.5">
                  <label className="text-xs font-medium">Full Name</label>
                  <Input
                    placeholder="Ada Lovelace"
                    value={contact.full_name}
                    onChange={(e) => setContact({ ...contact, full_name: e.target.value })}
                  />
                </div>
                <div className="space-y-1.5">
                  <label className="text-xs font-medium">Email</label>
                  <Input
                    type="email"
                    placeholder="ada@example.com"
                    value={contact.email}
                    onChange={(e) => setContact({ ...contact, email: e.target.value })}
                  />
                </div>
                <div className="space-y-1.5">
                  <label className="text-xs font-medium">Phone</label>
                  <Input
                    placeholder="+1 555-0199"
                    value={contact.phone}
                    onChange={(e) => setContact({ ...contact, phone: e.target.value })}
                  />
                </div>
                <div className="space-y-1.5">
                  <label className="text-xs font-medium">Location</label>
                  <Input
                    placeholder="Bengaluru / Remote"
                    value={contact.location}
                    onChange={(e) => setContact({ ...contact, location: e.target.value })}
                  />
                </div>
              </div>

              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                <div className="space-y-1.5">
                  <label className="text-xs font-medium">GitHub URL</label>
                  <Input
                    placeholder="https://github.com/username"
                    value={contact.github_url}
                    onChange={(e) => setContact({ ...contact, github_url: e.target.value })}
                  />
                </div>
                <div className="space-y-1.5">
                  <label className="text-xs font-medium">LinkedIn URL</label>
                  <Input
                    placeholder="https://linkedin.com/in/username"
                    value={contact.linkedin_url}
                    onChange={(e) => setContact({ ...contact, linkedin_url: e.target.value })}
                  />
                </div>
                <div className="space-y-1.5">
                  <label className="text-xs font-medium">Portfolio URL</label>
                  <Input
                    placeholder="https://portfolio.dev"
                    value={contact.portfolio_url}
                    onChange={(e) => setContact({ ...contact, portfolio_url: e.target.value })}
                  />
                </div>
                <div className="space-y-1.5">
                  <label className="text-xs font-medium">Experience Track</label>
                  <select
                    value={experienceLevel}
                    onChange={(e) => setExperienceLevel(e.target.value as ExperienceLevel)}
                    className="w-full rounded-lg border border-zinc-200 bg-white px-3 py-2 text-sm dark:border-white/10 dark:bg-[#18181f]"
                  >
                    <option value="student">Student</option>
                    <option value="intern">Intern</option>
                    <option value="fresher">Fresher</option>
                    <option value="entry">Entry Level</option>
                    <option value="mid">Mid-Level</option>
                    <option value="senior">Senior</option>
                    <option value="lead">Lead / Staff</option>
                  </select>
                </div>
              </div>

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
                  <label className="text-xs font-medium">Target Job Roles (comma separated)</label>
                  <Input
                    placeholder="Backend Engineer, Software Development Engineer"
                    value={targetRolesInput}
                    onChange={(e) => setTargetRolesInput(e.target.value)}
                  />
                </div>
              </div>

              <div className="space-y-1.5">
                <label className="text-xs font-medium">Professional Summary</label>
                <Textarea
                  placeholder="Summarize your verified engineering strengths, projects, and domain focus..."
                  value={summary}
                  onChange={(e) => setSummary(e.target.value)}
                />
              </div>

              <Button type="submit" disabled={savingOverview}>
                {savingOverview ? "Saving..." : "Save Personal Info & Overview"}
              </Button>
            </form>
          </Card>

          {/* Career Preferences */}
          <Card className="lg:col-span-2">
            <CardHeader>
              <div>
                <CardTitle>Career Preferences</CardTitle>
                <CardDescription>
                  Feeds job matching constraints and Career Twin recommendations.
                </CardDescription>
              </div>
              <Badge tone="blue">Preferences</Badge>
            </CardHeader>
            <form onSubmit={handleSavePreferences} className="space-y-4">
              <div className="grid gap-4 sm:grid-cols-3">
                <div className="space-y-1.5">
                  <label className="text-xs font-medium">Desired Locations (comma separated)</label>
                  <Input
                    placeholder="Remote, Bengaluru, San Francisco"
                    value={desiredLocInput}
                    onChange={(e) => setDesiredLocInput(e.target.value)}
                  />
                </div>
                <div className="space-y-1.5">
                  <label className="text-xs font-medium">Availability / Notice Period</label>
                  <Input
                    placeholder="Immediate / May 2026 / 30 days"
                    value={prefs.availability}
                    onChange={(e) => setPrefs({ ...prefs, availability: e.target.value })}
                  />
                </div>
                <div className="grid grid-cols-3 gap-2">
                  <div className="space-y-1.5">
                    <label className="text-xs font-medium">Currency</label>
                    <Input
                      value={prefs.target_salary_currency}
                      onChange={(e) =>
                        setPrefs({ ...prefs, target_salary_currency: e.target.value.toUpperCase() })
                      }
                    />
                  </div>
                  <div className="col-span-2 space-y-1.5">
                    <label className="text-xs font-medium">Min Target Salary</label>
                    <Input
                      type="number"
                      min={0}
                      placeholder="120000"
                      value={salaryMinInput}
                      onChange={(e) => setSalaryMinInput(e.target.value)}
                    />
                  </div>
                </div>
              </div>

              <div className="flex flex-wrap gap-6 text-xs">
                <div className="space-y-1.5">
                  <p className="font-medium">Work Modes</p>
                  <div className="flex flex-wrap gap-2">
                    {(["remote", "hybrid", "onsite"] as const).map((mode) => (
                      <button
                        key={mode}
                        type="button"
                        onClick={() =>
                          setPrefs({ ...prefs, work_modes: toggleArrayPref(prefs.work_modes, mode) })
                        }
                        className={`rounded-full border px-3 py-1 capitalize transition-colors ${
                          prefs.work_modes.includes(mode)
                            ? "border-violet-500 bg-violet-500/15 text-violet-600 dark:text-violet-300"
                            : "border-zinc-200 dark:border-white/10"
                        }`}
                      >
                        {mode}
                      </button>
                    ))}
                  </div>
                </div>

                <div className="space-y-1.5">
                  <p className="font-medium">Employment Types</p>
                  <div className="flex flex-wrap gap-2">
                    {(["full_time", "internship", "contract", "part_time"] as const).map((et) => (
                      <button
                        key={et}
                        type="button"
                        onClick={() =>
                          setPrefs({
                            ...prefs,
                            employment_types: toggleArrayPref(prefs.employment_types, et),
                          })
                        }
                        className={`rounded-full border px-3 py-1 capitalize transition-colors ${
                          prefs.employment_types.includes(et)
                            ? "border-blue-500 bg-blue-500/15 text-blue-600 dark:text-blue-300"
                            : "border-zinc-200 dark:border-white/10"
                        }`}
                      >
                        {et.replace("_", " ")}
                      </button>
                    ))}
                  </div>
                </div>

                <label className="flex items-center gap-2 self-end pb-1">
                  <input
                    type="checkbox"
                    checked={prefs.relocation_open}
                    onChange={(e) => setPrefs({ ...prefs, relocation_open: e.target.checked })}
                    className="h-4 w-4 rounded accent-violet-600"
                  />
                  <span>Open to relocation</span>
                </label>
              </div>

              <Button type="submit" variant="secondary" disabled={savingPrefs}>
                {savingPrefs ? "Saving..." : "Save Career Preferences"}
              </Button>
            </form>
          </Card>

          {/* Technical & Soft Skills */}
          <Card>
            <CardHeader>
              <CardTitle>
                Technical &amp; Soft Skills ({technicalSkills.length} tech · {softSkills.length} soft)
              </CardTitle>
            </CardHeader>
            <form onSubmit={handleAddSkill} className="mb-4 space-y-2">
              <div className="flex gap-2">
                <Input
                  placeholder="Skill name (e.g. FastAPI, System Design, Leadership)"
                  value={newSkill}
                  onChange={(e) => setNewSkill(e.target.value)}
                />
                <select
                  value={newSkillType}
                  onChange={(e) => setNewSkillType(e.target.value as SkillType)}
                  className="rounded-lg border border-zinc-200 bg-white px-2.5 py-2 text-xs dark:border-white/10 dark:bg-[#18181f]"
                >
                  <option value="technical">Technical</option>
                  <option value="soft">Soft Skill</option>
                </select>
              </div>
              <div className="flex gap-2">
                <Input
                  placeholder="Category (e.g. Backend, Cloud, Communication)"
                  value={newSkillCategory}
                  onChange={(e) => setNewSkillCategory(e.target.value)}
                />
                <select
                  value={newSkillProficiency}
                  onChange={(e) => setNewSkillProficiency(Number(e.target.value))}
                  className="rounded-lg border border-zinc-200 bg-white px-2.5 py-2 text-xs dark:border-white/10 dark:bg-[#18181f]"
                >
                  {[1, 2, 3, 4, 5].map((lvl) => (
                    <option key={lvl} value={lvl}>
                      Level {lvl}/5
                    </option>
                  ))}
                </select>
                <Button type="submit" size="sm">
                  <Plus className="h-4 w-4" />
                  Add
                </Button>
              </div>
            </form>
            <div className="space-y-3">
              <div>
                <p className="mb-1.5 text-[11px] font-semibold text-zinc-500 uppercase">Technical</p>
                <div className="flex flex-wrap gap-2">
                  {technicalSkills.length === 0 ? (
                    <p className="text-xs text-zinc-500">No technical skills yet.</p>
                  ) : (
                    technicalSkills.map((sk) => (
                      <span
                        key={sk.id}
                        className="inline-flex items-center gap-1.5 rounded-full border border-violet-500/30 bg-violet-500/10 px-3 py-1 text-xs"
                      >
                        {sk.name}
                        <span className="font-mono text-[10px] opacity-70">{sk.proficiency}/5</span>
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
              </div>
              <div>
                <p className="mb-1.5 text-[11px] font-semibold text-zinc-500 uppercase">Soft Skills</p>
                <div className="flex flex-wrap gap-2">
                  {softSkills.length === 0 ? (
                    <p className="text-xs text-zinc-500">No soft skills yet.</p>
                  ) : (
                    softSkills.map((sk) => (
                      <span
                        key={sk.id}
                        className="inline-flex items-center gap-1.5 rounded-full border border-blue-500/30 bg-blue-500/10 px-3 py-1 text-xs"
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
              </div>
            </div>
          </Card>

          {/* Languages */}
          <Card>
            <CardHeader>
              <div className="flex items-center gap-2">
                <Globe className="h-4 w-4 text-blue-500" />
                <CardTitle>Languages ({active.languages.length})</CardTitle>
              </div>
            </CardHeader>
            <form onSubmit={handleAddLanguage} className="mb-4 flex gap-2">
              <Input
                placeholder="Language (e.g. English, Hindi)"
                value={langName}
                onChange={(e) => setLangName(e.target.value)}
              />
              <select
                value={langProficiency}
                onChange={(e) => setLangProficiency(e.target.value as LanguageProficiency)}
                className="rounded-lg border border-zinc-200 bg-white px-2.5 py-2 text-xs dark:border-white/10 dark:bg-[#18181f]"
              >
                <option value="Native">Native</option>
                <option value="Fluent">Fluent</option>
                <option value="Professional">Professional</option>
                <option value="Conversational">Conversational</option>
                <option value="Basic">Basic</option>
              </select>
              <Button type="submit" size="sm">
                <Plus className="h-4 w-4" />
                Add
              </Button>
            </form>
            <div className="flex flex-wrap gap-2">
              {active.languages.length === 0 ? (
                <p className="text-xs text-zinc-500">No languages added yet.</p>
              ) : (
                active.languages.map((lang) => (
                  <span
                    key={lang.id}
                    className="inline-flex items-center gap-2 rounded-full border border-zinc-200 px-3 py-1 text-xs dark:border-white/10"
                  >
                    <strong>{lang.name}</strong> · {lang.proficiency}
                    <button
                      type="button"
                      aria-label={`Delete ${lang.name}`}
                      onClick={async () => {
                        await profilesApi.deleteLanguage(active.id, lang.id);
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

          {/* Experience & Internships */}
          <Card>
            <CardHeader>
              <CardTitle>Work Experience &amp; Internships ({active.experiences.length})</CardTitle>
            </CardHeader>
            <form onSubmit={handleAddExperience} className="mb-4 space-y-2">
              <div className="grid gap-2 sm:grid-cols-2">
                <Input
                  placeholder="Role / Title"
                  value={expRole}
                  onChange={(e) => setExpRole(e.target.value)}
                />
                <Input
                  placeholder="Company / Organization"
                  value={expCompany}
                  onChange={(e) => setExpCompany(e.target.value)}
                />
              </div>
              <div className="grid gap-2 sm:grid-cols-2">
                <Input
                  placeholder="Location (optional)"
                  value={expLocation}
                  onChange={(e) => setExpLocation(e.target.value)}
                />
                <select
                  value={expType}
                  onChange={(e) => setExpType(e.target.value as ExperienceEntryType)}
                  className="rounded-lg border border-zinc-200 bg-white px-3 py-2 text-xs dark:border-white/10 dark:bg-[#18181f]"
                >
                  <option value="full_time">Full-Time Work</option>
                  <option value="internship">Internship</option>
                  <option value="part_time">Part-Time</option>
                  <option value="contract">Contract / Freelance</option>
                  <option value="volunteering">Volunteering</option>
                </select>
              </div>
              <Textarea
                placeholder="- Quantified bullet points (never invent metrics)"
                value={expBullets}
                onChange={(e) => setExpBullets(e.target.value)}
              />
              <Button type="submit" size="sm">
                <Plus className="h-4 w-4" />
                Add Experience / Internship
              </Button>
            </form>
            <div className="space-y-2">
              {active.experiences.map((exp) => (
                <div
                  key={exp.id}
                  className="flex items-start justify-between rounded-lg border border-zinc-200/80 p-3 text-xs dark:border-white/10"
                >
                  <div>
                    <div className="flex items-center gap-2">
                      <p className="font-semibold">
                        {exp.role} · {exp.company}
                      </p>
                      <Badge tone={exp.is_internship ? "blue" : "neutral"}>
                        {exp.entry_type.replace("_", " ")}
                      </Badge>
                    </div>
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
              <div className="grid gap-2 sm:grid-cols-2">
                <Input
                  placeholder="Project name"
                  value={projName}
                  onChange={(e) => setProjName(e.target.value)}
                />
                <Input
                  placeholder="Repo / Demo URL"
                  value={projUrl}
                  onChange={(e) => setProjUrl(e.target.value)}
                />
              </div>
              <Input
                placeholder="Tech stack (comma separated)"
                value={projStack}
                onChange={(e) => setProjStack(e.target.value)}
              />
              <Textarea
                placeholder="- Project outcome or architecture highlights..."
                value={projBullets}
                onChange={(e) => setProjBullets(e.target.value)}
              />
              <Button type="submit" size="sm">
                <Plus className="h-4 w-4" />
                Add Project
              </Button>
            </form>
            <div className="space-y-2">
              {active.projects.map((proj) => (
                <div
                  key={proj.id}
                  className="flex items-start justify-between rounded-lg border border-zinc-200/80 p-3 text-xs dark:border-white/10"
                >
                  <div>
                    <p className="font-semibold">{proj.name}</p>
                    {proj.tech_stack.length > 0 && (
                      <p className="text-zinc-500">{proj.tech_stack.join(" · ")}</p>
                    )}
                    {proj.bullets_md && (
                      <p className="mt-1 whitespace-pre-line text-zinc-500">{proj.bullets_md}</p>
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
              <div className="grid gap-2 sm:grid-cols-2">
                <Input
                  placeholder="Degree (e.g. B.Tech)"
                  value={eduDegree}
                  onChange={(e) => setEduDegree(e.target.value)}
                />
                <Input
                  placeholder="Field of Study (e.g. CS)"
                  value={eduField}
                  onChange={(e) => setEduField(e.target.value)}
                />
              </div>
              <div className="flex gap-2">
                <Input
                  placeholder="Grad Year (2026)"
                  value={eduEndYear}
                  onChange={(e) => setEduEndYear(e.target.value)}
                />
                <Input
                  placeholder="GPA (e.g. 8.9/10)"
                  value={eduGpa}
                  onChange={(e) => setEduGpa(e.target.value)}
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
                    <p className="font-semibold">
                      {ed.degree}
                      {ed.field_of_study ? ` in ${ed.field_of_study}` : ""}
                    </p>
                    <p className="text-zinc-500">
                      {ed.institution}
                      {ed.end_year ? ` · ${ed.end_year}` : ""}
                      {ed.gpa ? ` · GPA ${ed.gpa}` : ""}
                    </p>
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

          {/* Certifications */}
          <Card>
            <CardHeader>
              <div className="flex items-center gap-2">
                <Award className="h-4 w-4 text-violet-500" />
                <CardTitle>Certifications ({active.certifications.length})</CardTitle>
              </div>
            </CardHeader>
            <form onSubmit={handleAddCertification} className="mb-4 space-y-2">
              <div className="grid gap-2 sm:grid-cols-2">
                <Input
                  placeholder="Certification name"
                  value={certName}
                  onChange={(e) => setCertName(e.target.value)}
                />
                <Input
                  placeholder="Issuer (e.g. AWS, Google)"
                  value={certIssuer}
                  onChange={(e) => setCertIssuer(e.target.value)}
                />
              </div>
              <div className="flex gap-2">
                <Input
                  placeholder="Credential ID"
                  value={certCredId}
                  onChange={(e) => setCertCredId(e.target.value)}
                />
                <Input
                  placeholder="Verification URL"
                  value={certUrl}
                  onChange={(e) => setCertUrl(e.target.value)}
                />
                <Button type="submit" size="sm">
                  <Plus className="h-4 w-4" />
                  Add
                </Button>
              </div>
            </form>
            <div className="space-y-2">
              {active.certifications.map((cert) => (
                <div
                  key={cert.id}
                  className="flex items-center justify-between rounded-lg border border-zinc-200/80 p-3 text-xs dark:border-white/10"
                >
                  <div>
                    <p className="font-semibold">{cert.name}</p>
                    <p className="text-zinc-500">
                      {cert.issuer}
                      {cert.credential_id ? ` · ID: ${cert.credential_id}` : ""}
                    </p>
                  </div>
                  <button
                    type="button"
                    aria-label="Delete certification"
                    onClick={async () => {
                      await profilesApi.deleteCertification(active.id, cert.id);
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

          {/* Achievements */}
          <Card className="lg:col-span-2">
            <CardHeader>
              <div className="flex items-center gap-2">
                <Sparkles className="h-4 w-4 text-amber-500" />
                <CardTitle>Achievements &amp; Honors ({active.achievements.length})</CardTitle>
              </div>
            </CardHeader>
            <form onSubmit={handleAddAchievement} className="mb-4 space-y-2">
              <div className="grid gap-2 sm:grid-cols-3">
                <Input
                  placeholder="Achievement title (e.g. 1st Place Hackathon)"
                  value={achTitle}
                  onChange={(e) => setAchTitle(e.target.value)}
                />
                <Input
                  placeholder="Organization / Event"
                  value={achIssuer}
                  onChange={(e) => setAchIssuer(e.target.value)}
                />
                <Input
                  placeholder="Date (e.g. Nov 2025)"
                  value={achDate}
                  onChange={(e) => setAchDate(e.target.value)}
                />
              </div>
              <div className="flex gap-2">
                <Input
                  placeholder="Brief verified description"
                  value={achDesc}
                  onChange={(e) => setAchDesc(e.target.value)}
                />
                <Button type="submit" size="sm">
                  <Plus className="h-4 w-4" />
                  Add Achievement
                </Button>
              </div>
            </form>
            <div className="grid gap-2 sm:grid-cols-2">
              {active.achievements.map((ach) => (
                <div
                  key={ach.id}
                  className="flex items-start justify-between rounded-lg border border-zinc-200/80 p-3 text-xs dark:border-white/10"
                >
                  <div>
                    <p className="font-semibold">{ach.title}</p>
                    <p className="text-zinc-500">
                      {ach.issuer_or_context}
                      {ach.date_label ? ` · ${ach.date_label}` : ""}
                    </p>
                    {ach.description_md && <p className="mt-1 text-zinc-500">{ach.description_md}</p>}
                  </div>
                  <button
                    type="button"
                    aria-label="Delete achievement"
                    onClick={async () => {
                      await profilesApi.deleteAchievement(active.id, ach.id);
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
