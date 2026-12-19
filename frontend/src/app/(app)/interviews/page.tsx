"use client";

import {
  BarChart3,
  BookOpen,
  Boxes,
  Brain,
  Building2,
  ClipboardList,
  History,
  MessageSquare,
  Mic,
} from "lucide-react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useState } from "react";
import { CompanyPacksTab } from "@/components/interviews/company-packs-tab";
import { ReadinessDashboardTab } from "@/components/interviews/readiness-dashboard-tab";
import {
  InterviewMemoryTab,
  InterviewReplayTab,
} from "@/components/interviews/replay-memory-tabs";
import { InterviewSetupWizard } from "@/components/interviews/setup-wizard";
import { StarCoachTab } from "@/components/interviews/star-coach";
import { SystemDesignStudioTab } from "@/components/interviews/system-design-studio";
import { TechnicalStudioTab } from "@/components/interviews/technical-studio";
import { TextInterviewRoom } from "@/components/interviews/text-interview-room";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { ApiError } from "@/lib/api/client";
import {
  interviewsApi,
  type CompanyPack,
  type InterviewCategory,
  type InterviewerPersona,
  type InterviewSession,
  type SessionCreatePayload,
  type VoiceCapabilityStatus,
} from "@/lib/api/interviews";

type StudioTab =
  | "bank"
  | "practice"
  | "star"
  | "system_design"
  | "companies"
  | "replay"
  | "memory"
  | "analytics";

function InterviewsStudioContent() {
  const searchParams = useSearchParams();
  const appId = searchParams.get("applicationId");
  const jobId = searchParams.get("jobId");
  const initialRole = searchParams.get("role") || "Software Engineer";
  const initialTab = (searchParams.get("tab") as StudioTab | null) || "bank";

  const [activeTab, setActiveTab] = useState<StudioTab>(initialTab);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [categories, setCategories] = useState<InterviewCategory[]>([]);
  const [personas, setPersonas] = useState<InterviewerPersona[]>([]);
  const [packs, setPacks] = useState<CompanyPack[]>([]);
  const [voiceStatus, setVoiceStatus] = useState<VoiceCapabilityStatus | null>(null);
  const [activeSession, setActiveSession] = useState<InterviewSession | null>(null);
  const [clarifyText, setClarifyText] = useState<string | null>(null);
  const [presetPack, setPresetPack] = useState("");
  const [presetCat, setPresetCat] = useState("");

  const loadStudio = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [cats, pers, cPacks, vs] = await Promise.all([
        interviewsApi.listCategories(),
        interviewsApi.listPersonas(),
        interviewsApi.listCompanyPacks(),
        interviewsApi.getVoiceStatus(),
      ]);
      setCategories(cats);
      setPersonas(pers);
      setPacks(cPacks);
      setVoiceStatus(vs);
      if (appId || jobId) {
        setActiveTab("practice");
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load Interview Prep Studio.");
    } finally {
      setLoading(false);
    }
  }, [appId, jobId]);

  useEffect(() => {
    void loadStudio();
  }, [loadStudio]);

  async function handleStartPractice(payload: SessionCreatePayload) {
    setBusy(true);
    setError(null);
    setClarifyText(null);
    try {
      const created = await interviewsApi.createSession({
        ...payload,
        categories: payload.categories?.length ? payload.categories : presetCat ? [presetCat] : [],
      });
      setActiveSession(created);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to start text mock session.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="mb-1 flex items-center gap-2">
            <Badge tone="violet">Module 4 · AI Interview Preparation Studio</Badge>
            <Badge tone="blue">310 Questions · 13 Company Packs</Badge>
          </div>
          <h1 className="text-2xl font-semibold tracking-tight">AI Interview Prep Studio</h1>
          <p className="mt-1 text-sm text-zinc-500 dark:text-zinc-400">
            Curated 31-topic question library, adaptive text practice, Behavioral STAR Coach,
            System Design architecture workspace, and verified public company prep guides.
          </p>
        </div>

        <Link
          href="/voice-interview"
          className="inline-flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-violet-600 to-blue-600 px-3.5 py-2 text-xs font-medium text-white shadow-sm hover:opacity-95"
        >
          <Mic className="h-3.5 w-3.5" />
          Open Real-Time Voice Room
        </Link>
      </div>

      {/* Studio Tabs */}
      <div className="flex flex-wrap gap-2">
        {(
          [
            ["bank", "Question Library (310)", BookOpen],
            ["practice", "Text Practice Mock", MessageSquare],
            ["star", "Behavioral STAR Coach", ClipboardList],
            ["system_design", "System Design Studio", Boxes],
            ["companies", `Company Packs (${packs.length || 13})`, Building2],
            ["replay", "Replay & Speech Analytics", History],
            ["memory", "Interview Memory", Brain],
            ["analytics", "Readiness & Coaching Analytics", BarChart3],
          ] as const
        ).map(([id, label, Icon]) => (
          <Button
            key={id}
            size="sm"
            variant={activeTab === id ? "primary" : "outline"}
            onClick={() => setActiveTab(id)}
          >
            <Icon className="h-3.5 w-3.5" />
            {label}
          </Button>
        ))}
      </div>

      {error ? <Alert variant="error" message={error} /> : null}

      {loading ? (
        <Skeleton className="h-72 w-full" />
      ) : activeTab === "bank" ? (
        <TechnicalStudioTab
          categories={categories}
          onLaunchTopicPractice={(slug) => {
            setPresetCat(slug);
            setActiveSession(null);
            setActiveTab("practice");
          }}
        />
      ) : activeTab === "practice" ? (
        activeSession ? (
          <div className="space-y-3">
            <div className="flex justify-end">
              <Button size="sm" variant="outline" onClick={() => setActiveSession(null)}>
                Configure Another Mock
              </Button>
            </div>
            <TextInterviewRoom
              session={activeSession}
              busy={busy}
              clarificationText={clarifyText}
              onSubmitTurn={async (payload) => {
                setBusy(true);
                try {
                  const res = await interviewsApi.submitTurn(activeSession.id, payload);
                  setActiveSession(res.session);
                  setClarifyText(res.clarification_text);
                  return res;
                } finally {
                  setBusy(false);
                }
              }}
              onPause={async () =>
                setActiveSession(await interviewsApi.pauseSession(activeSession.id))
              }
              onResume={async () =>
                setActiveSession(await interviewsApi.resumeSession(activeSession.id))
              }
              onBookmark={async (turnId, nextState) => {
                await interviewsApi.bookmarkTurn(activeSession.id, turnId, nextState);
                setActiveSession(await interviewsApi.getSession(activeSession.id));
              }}
            />
          </div>
        ) : (
          <InterviewSetupWizard
            defaultMode="text"
            categories={categories}
            personas={personas}
            voiceStatus={voiceStatus}
            initialApplicationId={appId}
            initialJobId={jobId}
            initialCompanyPack={presetPack}
            initialRole={initialRole}
            busy={busy}
            onStart={handleStartPractice}
          />
        )
      ) : activeTab === "star" ? (
        <StarCoachTab />
      ) : activeTab === "system_design" ? (
        <SystemDesignStudioTab />
      ) : activeTab === "companies" ? (
        <CompanyPacksTab
          packs={packs}
          onLaunchCompanyMock={(pack) => {
            setPresetPack(pack.slug);
            setActiveSession(null);
            setActiveTab("practice");
          }}
        />
      ) : activeTab === "replay" ? (
        <InterviewReplayTab
          initialSessionId={activeSession?.id || null}
          voiceStatus={voiceStatus}
        />
      ) : activeTab === "memory" ? (
        <InterviewMemoryTab voiceStatus={voiceStatus} />
      ) : (
        <ReadinessDashboardTab initialSessionId={activeSession?.id || null} />
      )}
    </div>
  );
}

export default function InterviewsPage() {
  return (
    <Suspense fallback={<Skeleton className="h-72 w-full" />}>
      <InterviewsStudioContent />
    </Suspense>
  );
}
