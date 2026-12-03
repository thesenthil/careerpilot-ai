"use client";

import { Eye, ShieldCheck, Sparkles } from "lucide-react";
import { useEffect, useState } from "react";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import {
  interviewsApi,
  type CommunicationStyle,
  type DifficultySetting,
  type ExperienceLevel,
  type FeedbackTiming,
  type GroundedContext,
  type InterviewCategory,
  type InterviewerPersona,
  type InterviewLanguage,
  type InterviewMode,
  type InterviewType,
  type SessionCreatePayload,
  type SessionMode,
  type VoiceCapabilityStatus,
} from "@/lib/api/interviews";

export const INTERVIEW_TYPE_OPTIONS: Array<{ value: InterviewType; label: string }> = [
  { value: "technical", label: "Technical CS Fundamentals" },
  { value: "backend", label: "Backend & APIs" },
  { value: "frontend", label: "Frontend & React / Next.js" },
  { value: "full_stack", label: "Full-Stack Engineering" },
  { value: "system_design", label: "Architecture & System Design" },
  { value: "coding_walkthrough", label: "Coding Logic & Complexity" },
  { value: "sql_database", label: "SQL & DBMS Deep Dive" },
  { value: "data_ml_ai", label: "Data Science, ML & GenAI" },
  { value: "behavioral", label: "Behavioral (STAR)" },
  { value: "hr", label: "HR & Career Fit" },
  { value: "project_deep_dive", label: "Project & GitHub Deep Dive" },
  { value: "resume_defense", label: "Resume Claim Defense" },
  { value: "job_specific", label: "Target JD-Specific Prep" },
  { value: "company_focused", label: "Company Style Prep" },
  { value: "campus_placement", label: "Campus Placement Mix" },
  { value: "internship", label: "Internship Readiness" },
  { value: "communication_confidence", label: "Technical Communication" },
  { value: "panel_round", label: "Multi-Angle Panel Mix" },
];

interface SetupWizardProps {
  defaultMode: InterviewMode;
  categories: InterviewCategory[];
  personas: InterviewerPersona[];
  voiceStatus: VoiceCapabilityStatus | null;
  initialApplicationId?: string | null;
  initialJobId?: string | null;
  initialCompanyPack?: string;
  initialRole?: string;
  busy?: boolean;
  onStart: (payload: SessionCreatePayload) => Promise<void>;
}

export function InterviewSetupWizard({
  defaultMode,
  categories,
  personas,
  voiceStatus,
  initialApplicationId = null,
  initialJobId = null,
  initialCompanyPack = "",
  initialRole = "Software Engineer",
  busy = false,
  onStart,
}: SetupWizardProps) {
  const [interviewType, setInterviewType] = useState<InterviewType>(
    initialCompanyPack ? "company_focused" : initialJobId ? "job_specific" : "technical"
  );
  const [mode, setMode] = useState<InterviewMode>(defaultMode);
  const [sessionMode, setSessionMode] = useState<SessionMode>("guided_practice");
  const [feedbackTiming, setFeedbackTiming] = useState<FeedbackTiming>("per_turn");
  const [communicationStyle, setCommunicationStyle] = useState<CommunicationStyle>("supportive");
  const [personaSlug, setPersonaSlug] = useState("technical_interviewer");
  const [targetRole, setTargetRole] = useState(initialRole);
  const [experienceLevel, setExperienceLevel] = useState<ExperienceLevel>("entry");
  const [difficulty, setDifficulty] = useState<DifficultySetting>("adaptive");
  const [language, setLanguage] = useState<InterviewLanguage>("en");
  const [durationMinutes, setDurationMinutes] = useState(25);
  const [questionCount, setQuestionCount] = useState(5);
  const [selectedCategory, setSelectedCategory] = useState("");
  const [useMemory, setUseMemory] = useState(false);
  const [recordAudio, setRecordAudio] = useState(false);
  const [externalSpeechOptIn, setExternalSpeechOptIn] = useState(false);
  const [preview, setPreview] = useState<GroundedContext | null>(null);
  const [previewLoading, setPreviewLoading] = useState(false);

  const recordingConsent = Boolean(voiceStatus?.user_consents?.voice_audio_recording);
  const memoryConsent = Boolean(voiceStatus?.user_consents?.interview_memory);
  const speechConsent = Boolean(
    voiceStatus?.user_consents?.microphone_speech ||
      voiceStatus?.user_consents?.external_speech_provider
  );

  useEffect(() => {
    setMode(defaultMode);
  }, [defaultMode]);

  async function handleLoadContextPreview() {
    setPreviewLoading(true);
    try {
      const ctx = await interviewsApi.previewContext({
        job_posting_id: initialJobId,
        application_id: initialApplicationId,
        company_pack_slug: initialCompanyPack,
        include_github: true,
        include_skill_gaps: true,
        use_interview_memory: useMemory,
      });
      setPreview(ctx);
      if (ctx.target_role) {
        setTargetRole(ctx.target_role);
      }
    } finally {
      setPreviewLoading(false);
    }
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    await onStart({
      interview_type: interviewType,
      mode,
      session_mode: sessionMode,
      feedback_timing: sessionMode === "assessment" ? "end_only" : feedbackTiming,
      communication_style: communicationStyle,
      persona_slug: personaSlug,
      target_role: targetRole.trim() || "Software Engineer",
      experience_level: experienceLevel,
      difficulty,
      language,
      bilingual_support: language !== "en",
      duration_minutes: durationMinutes,
      question_count: questionCount,
      categories: selectedCategory ? [selectedCategory] : [],
      job_posting_id: initialJobId,
      application_id: initialApplicationId,
      company_pack_slug: initialCompanyPack,
      include_github: true,
      include_skill_gaps: true,
      use_interview_memory: useMemory && memoryConsent,
      record_audio_opt_in: recordAudio && recordingConsent,
      external_speech_opt_in: externalSpeechOptIn && speechConsent,
      context_approved: true,
      approved_context_overrides: preview
        ? {
            target_role: preview.target_role,
            verified_skills: preview.verified_skills,
          }
        : null,
      auto_start: true,
    });
  }

  return (
    <Card className="space-y-5">
      <CardHeader>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <CardTitle className="flex items-center gap-2">
              <Sparkles className="h-4 w-4 text-violet-400" />
              Configure Personalized Interview Room
            </CardTitle>
            <CardDescription>
              Choose from 18 interview formats, 9 non-impersonating personas, adaptive tiers,
              multilingual practice (English / Hindi / Tamil), and opt-in privacy controls.
            </CardDescription>
          </div>
          <Badge tone="violet">18 Types · {categories.length || 31} Topics</Badge>
        </div>
      </CardHeader>

      <form onSubmit={handleSubmit} className="space-y-4">
        <div className="grid gap-3 md:grid-cols-3">
          <div className="space-y-1">
            <label className="text-xs font-medium text-zinc-500 dark:text-zinc-400">
              Interview Format
            </label>
            <select
              aria-label="Interview Format"
              value={interviewType}
              onChange={(e) => setInterviewType(e.target.value as InterviewType)}
              className="w-full rounded-lg border border-zinc-200 bg-white px-3 py-2 text-sm dark:border-white/10 dark:bg-[#18181f]"
            >
              {INTERVIEW_TYPE_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>

          <div className="space-y-1">
            <label className="text-xs font-medium text-zinc-500 dark:text-zinc-400">
              Delivery Mode
            </label>
            <select
              aria-label="Delivery Mode"
              value={mode}
              onChange={(e) => setMode(e.target.value as InterviewMode)}
              className="w-full rounded-lg border border-zinc-200 bg-white px-3 py-2 text-sm dark:border-white/10 dark:bg-[#18181f]"
            >
              <option value="voice">Voice Room (with Text Fallback)</option>
              <option value="text">Silent Text Mode</option>
              <option value="hybrid">Hybrid (Speak or Type Anytime)</option>
            </select>
          </div>

          <div className="space-y-1">
            <label className="text-xs font-medium text-zinc-500 dark:text-zinc-400">
              Session Mode
            </label>
            <select
              aria-label="Session Mode"
              value={sessionMode}
              onChange={(e) => setSessionMode(e.target.value as SessionMode)}
              className="w-full rounded-lg border border-zinc-200 bg-white px-3 py-2 text-sm dark:border-white/10 dark:bg-[#18181f]"
            >
              <option value="guided_practice">Guided Practice (Per-Turn Hints)</option>
              <option value="timed_mock">Timed Mock Interview</option>
              <option value="assessment">Locked Assessment (Rubrics Hidden Live)</option>
              <option value="flash_drill">Flash Rapid Drill</option>
            </select>
          </div>

          <div className="space-y-1">
            <label className="text-xs font-medium text-zinc-500 dark:text-zinc-400">
              Interviewer Persona
            </label>
            <select
              aria-label="Interviewer Persona"
              value={personaSlug}
              onChange={(e) => setPersonaSlug(e.target.value)}
              className="w-full rounded-lg border border-zinc-200 bg-white px-3 py-2 text-sm dark:border-white/10 dark:bg-[#18181f]"
            >
              {personas.length > 0 ? (
                personas.map((p) => (
                  <option key={p.slug} value={p.slug}>
                    {p.name}
                  </option>
                ))
              ) : (
                <option value="technical_interviewer">Vikram — Core Technical Interviewer</option>
              )}
            </select>
          </div>

          <div className="space-y-1">
            <label className="text-xs font-medium text-zinc-500 dark:text-zinc-400">
              Communication Style
            </label>
            <select
              aria-label="Communication Style"
              value={communicationStyle}
              onChange={(e) => setCommunicationStyle(e.target.value as CommunicationStyle)}
              className="w-full rounded-lg border border-zinc-200 bg-white px-3 py-2 text-sm dark:border-white/10 dark:bg-[#18181f]"
            >
              <option value="supportive">Supportive &amp; Encouraging</option>
              <option value="conversational">Natural Conversational</option>
              <option value="concise">Concise &amp; Crisp</option>
              <option value="formal">Structured Formal</option>
              <option value="challenging">Deep Edge-Case Probe</option>
            </select>
          </div>

          <div className="space-y-1">
            <label className="text-xs font-medium text-zinc-500 dark:text-zinc-400">
              Language &amp; Bilingual Terms
            </label>
            <select
              aria-label="Language"
              value={language}
              onChange={(e) => setLanguage(e.target.value as InterviewLanguage)}
              className="w-full rounded-lg border border-zinc-200 bg-white px-3 py-2 text-sm dark:border-white/10 dark:bg-[#18181f]"
            >
              <option value="en">English (en-US)</option>
              <option value="hi">Hindi + English Tech Terms (hi-IN)</option>
              <option value="ta">Tamil + English Tech Terms (ta-IN)</option>
            </select>
          </div>

          <div className="space-y-1">
            <label className="text-xs font-medium text-zinc-500 dark:text-zinc-400">
              Target Role
            </label>
            <Input
              aria-label="Target Role"
              value={targetRole}
              onChange={(e) => setTargetRole(e.target.value)}
              placeholder="Backend Engineer"
            />
          </div>

          <div className="space-y-1">
            <label className="text-xs font-medium text-zinc-500 dark:text-zinc-400">
              Experience Level
            </label>
            <select
              aria-label="Experience Level"
              value={experienceLevel}
              onChange={(e) => setExperienceLevel(e.target.value as ExperienceLevel)}
              className="w-full rounded-lg border border-zinc-200 bg-white px-3 py-2 text-sm dark:border-white/10 dark:bg-[#18181f]"
            >
              <option value="intern">Student / Intern</option>
              <option value="fresher">Fresher / New Grad</option>
              <option value="entry">Junior (0–2 yrs)</option>
              <option value="mid">Mid-Level (2–5 yrs)</option>
              <option value="senior">Senior / Lead</option>
            </select>
          </div>

          <div className="space-y-1">
            <label className="text-xs font-medium text-zinc-500 dark:text-zinc-400">
              Difficulty Progression
            </label>
            <select
              aria-label="Difficulty"
              value={difficulty}
              onChange={(e) => setDifficulty(e.target.value as DifficultySetting)}
              className="w-full rounded-lg border border-zinc-200 bg-white px-3 py-2 text-sm dark:border-white/10 dark:bg-[#18181f]"
            >
              <option value="adaptive">Adaptive (Concept-Gated)</option>
              <option value="easy">Easy Fundamentals</option>
              <option value="medium">Medium Applied</option>
              <option value="hard">Hard Deep Dive</option>
            </select>
          </div>

          <div className="space-y-1">
            <label className="text-xs font-medium text-zinc-500 dark:text-zinc-400">
              Focus Category (Optional)
            </label>
            <select
              aria-label="Focus Category"
              value={selectedCategory}
              onChange={(e) => setSelectedCategory(e.target.value)}
              className="w-full rounded-lg border border-zinc-200 bg-white px-3 py-2 text-sm dark:border-white/10 dark:bg-[#18181f]"
            >
              <option value="">Auto Mix for Interview Format</option>
              {categories.map((c) => (
                <option key={c.slug} value={c.slug}>
                  {c.name} ({c.question_count})
                </option>
              ))}
            </select>
          </div>

          <div className="space-y-1">
            <label className="text-xs font-medium text-zinc-500 dark:text-zinc-400">
              Duration &amp; Question Count
            </label>
            <div className="grid grid-cols-2 gap-2">
              <Input
                type="number"
                min={5}
                max={90}
                aria-label="Duration minutes"
                value={durationMinutes}
                onChange={(e) => setDurationMinutes(Number(e.target.value) || 25)}
              />
              <Input
                type="number"
                min={1}
                max={15}
                aria-label="Question count"
                value={questionCount}
                onChange={(e) => setQuestionCount(Number(e.target.value) || 5)}
              />
            </div>
          </div>

          <div className="space-y-1">
            <label className="text-xs font-medium text-zinc-500 dark:text-zinc-400">
              Feedback Timing
            </label>
            <select
              aria-label="Feedback Timing"
              value={sessionMode === "assessment" ? "end_only" : feedbackTiming}
              disabled={sessionMode === "assessment"}
              onChange={(e) => setFeedbackTiming(e.target.value as FeedbackTiming)}
              className="w-full rounded-lg border border-zinc-200 bg-white px-3 py-2 text-sm dark:border-white/10 dark:bg-[#18181f]"
            >
              <option value="per_turn">After Every Turn</option>
              <option value="end_only">End of Session Summary</option>
            </select>
          </div>
        </div>

        {/* Consent-gated privacy switches */}
        <div className="grid gap-3 rounded-lg border border-zinc-200/80 p-3 text-xs dark:border-white/10 md:grid-cols-3">
          <label className="flex items-start gap-2">
            <input
              type="checkbox"
              checked={useMemory}
              disabled={!memoryConsent}
              onChange={(e) => setUseMemory(e.target.checked)}
              className="mt-0.5"
            />
            <span>
              <strong>Recall Interview Memory</strong>
              <br />
              <span className="text-zinc-500 dark:text-zinc-400">
                {memoryConsent ? "Consent granted (opt-in)" : "Disabled in Settings consents"}
              </span>
            </span>
          </label>

          <label className="flex items-start gap-2">
            <input
              type="checkbox"
              checked={recordAudio}
              disabled={!recordingConsent}
              onChange={(e) => setRecordAudio(e.target.checked)}
              className="mt-0.5"
            />
            <span>
              <strong>Record Opt-In Audio Clips</strong>
              <br />
              <span className="text-zinc-500 dark:text-zinc-400">
                {recordingConsent
                  ? "Consent granted (WebM upload ready)"
                  : "OFF by default (Enable in Settings)"}
              </span>
            </span>
          </label>

          <label className="flex items-start gap-2">
            <input
              type="checkbox"
              checked={externalSpeechOptIn}
              onChange={(e) => setExternalSpeechOptIn(e.target.checked)}
              className="mt-0.5"
            />
            <span>
              <strong>Acknowledge Browser STT Cloud</strong>
              <br />
              <span className="text-zinc-500 dark:text-zinc-400">
                Web Speech sends browser mic snippets to vendor cloud; or use Text Mode.
              </span>
            </span>
          </label>
        </div>

        {/* Context approval preview */}
        {preview ? (
          <Alert
            variant="info"
            title={`Grounded Context Preview Ready (${preview.source_citations.length} verified sources)`}
            message={`Role: ${preview.target_role} (${preview.experience_level}) · Skills: ${preview.verified_skills.slice(0, 6).join(", ") || "None saved yet"}${preview.privacy_notices.length ? ` · ${preview.privacy_notices.join(" ")}` : ""}`}
          />
        ) : null}

        <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
          <Button
            type="button"
            variant="outline"
            size="sm"
            disabled={previewLoading}
            onClick={() => void handleLoadContextPreview()}
          >
            <Eye className="h-3.5 w-3.5" />
            {previewLoading ? "Checking Profile Context..." : "Preview Grounded Context"}
          </Button>
          <Button type="submit" variant="primary" disabled={busy}>
            <ShieldCheck className="h-4 w-4" />
            {busy ? "Starting Interview..." : "Start Personalized Session"}
          </Button>
        </div>
      </form>
    </Card>
  );
}
