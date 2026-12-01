"use client";

import Link from "next/link";
import { ArrowRight, CheckCircle2, Database, Layers, UserCheck } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import {
  ProfileReadinessChart,
  type ProfileSectionMetric,
} from "@/components/charts/profile-readiness-chart";
import { useAuth } from "@/components/providers/auth-provider";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { ApiError } from "@/lib/api/client";
import { profilesApi } from "@/lib/api/profiles";
import type { ProfileDetail } from "@/lib/api/types";
import { MODULE_NAV } from "@/lib/navigation";

export default function DashboardPage() {
  const { user } = useAuth();
  const [profile, setProfile] = useState<ProfileDetail | null>(null);
  const [profileCount, setProfileCount] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const summaries = await profilesApi.list();
        if (!active) return;
        setProfileCount(summaries.length);
        if (summaries.length > 0) {
          const detail = await profilesApi.get(summaries[0].id);
          if (active) setProfile(detail);
        }
      } catch (err) {
        if (active) {
          setError(err instanceof ApiError ? err.message : "Failed to load profile metrics.");
        }
      } finally {
        if (active) setLoading(false);
      }
    }
    void load();
    return () => {
      active = false;
    };
  }, []);

  const chartData: ProfileSectionMetric[] = useMemo(() => {
    if (!profile) {
      return [
        { section: "Basics", completion: 0 },
        { section: "Skills", completion: 0 },
        { section: "Experience", completion: 0 },
        { section: "Projects", completion: 0 },
        { section: "Education", completion: 0 },
      ];
    }
    const basicsScore =
      (profile.headline.trim() ? 35 : 0) +
      (profile.summary.trim() ? 35 : 0) +
      (profile.target_roles.length > 0 ? 30 : 0);
    const skillsScore = Math.min(100, profile.skills.length * 20);
    const expScore = Math.min(100, profile.experiences.length * 50);
    const projScore = Math.min(100, profile.projects.length * 50);
    const eduScore = Math.min(100, profile.educations.length * 100);
    return [
      { section: "Basics", completion: basicsScore },
      { section: "Skills", completion: skillsScore },
      { section: "Experience", completion: expScore },
      { section: "Projects", completion: projScore },
      { section: "Education", completion: eduScore },
    ];
  }, [profile]);

  const overallFoundationScore = useMemo(() => {
    const sum = chartData.reduce((acc, item) => acc + item.completion, 0);
    return Math.round(sum / chartData.length);
  }, [chartData]);

  if (loading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-9 w-64" />
        <div className="grid gap-4 md:grid-cols-3">
          <Skeleton className="h-28" />
          <Skeleton className="h-28" />
          <Skeleton className="h-28" />
        </div>
        <Skeleton className="h-72" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">
            Welcome back, {user?.full_name}
          </h1>
          <p className="mt-1 text-sm text-zinc-500 dark:text-zinc-400">
            Phase 1 foundation overview — metrics below reflect live PostgreSQL profile data only.
          </p>
        </div>
        <Link href="/profile">
          <Button>
            Edit Master Profile
            <ArrowRight className="h-4 w-4" />
          </Button>
        </Link>
      </div>

      {error && <Alert message={error} />}

      {/* Summary KPI Cards */}
      <div className="grid gap-4 sm:grid-cols-3">
        <Card>
          <CardHeader>
            <CardDescription>Profile Foundation Score</CardDescription>
            <UserCheck className="h-4 w-4 text-violet-500" />
          </CardHeader>
          <p className="font-mono text-3xl font-bold">{overallFoundationScore}%</p>
          <p className="mt-1 text-xs text-zinc-500 dark:text-zinc-400">
            Computed from Master Profile completeness
          </p>
        </Card>

        <Card>
          <CardHeader>
            <CardDescription>Active Profiles</CardDescription>
            <Database className="h-4 w-4 text-blue-500" />
          </CardHeader>
          <p className="font-mono text-3xl font-bold">{profileCount}</p>
          <p className="mt-1 text-xs text-zinc-500 dark:text-zinc-400">
            Role-targeted evidence profiles stored
          </p>
        </Card>

        <Card>
          <CardHeader>
            <CardDescription>Verified Evidence Items</CardDescription>
            <Layers className="h-4 w-4 text-emerald-500" />
          </CardHeader>
          <p className="font-mono text-3xl font-bold">
            {profile
              ? profile.skills.length +
                profile.experiences.length +
                profile.projects.length +
                profile.educations.length +
                profile.certifications.length +
                profile.achievements.length +
                profile.languages.length
              : 0}
          </p>
          <p className="mt-1 text-xs text-zinc-500 dark:text-zinc-400">
            Skills, experience, projects, certs, achievements &amp; languages
          </p>
        </Card>
      </div>

      {/* Real Chart + Next Steps */}
      <div className="grid gap-6 lg:grid-cols-5">
        <Card className="lg:col-span-3">
          <CardHeader>
            <div>
              <CardTitle>Profile Evidence Readiness</CardTitle>
              <CardDescription>
                Real-time breakdown across your primary profile sections
              </CardDescription>
            </div>
            <Badge tone="violet">Live DB</Badge>
          </CardHeader>
          <ProfileReadinessChart data={chartData} />
        </Card>

        <Card className="flex flex-col justify-between lg:col-span-2">
          <div>
            <CardHeader>
              <div>
                <CardTitle>Phase 1 Readiness Checklist</CardTitle>
                <CardDescription>
                  Complete your evidence store before Phase 2 Resume &amp; ATS modules launch.
                </CardDescription>
              </div>
            </CardHeader>
            <ul className="mt-2 space-y-2.5 text-sm">
              {[
                { label: "Account registered & authenticated", done: Boolean(user) },
                { label: "Headline & career summary added", done: Boolean(profile?.headline && profile?.summary) },
                { label: "At least 3 skills recorded", done: (profile?.skills.length ?? 0) >= 3 },
                { label: "Experience or project added", done: (profile?.experiences.length ?? 0) + (profile?.projects.length ?? 0) > 0 },
              ].map((step) => (
                <li key={step.label} className="flex items-center gap-2.5">
                  <CheckCircle2
                    className={`h-4 w-4 shrink-0 ${
                      step.done ? "text-emerald-500" : "text-zinc-400"
                    }`}
                  />
                  <span className={step.done ? "" : "text-zinc-500 dark:text-zinc-400"}>
                    {step.label}
                  </span>
                </li>
              ))}
            </ul>
          </div>

          <div className="mt-6 border-t border-zinc-200/80 pt-4 dark:border-white/10">
            <Link href="/settings" className="text-xs font-medium text-violet-600 hover:underline dark:text-violet-400">
              Review privacy &amp; audio recording consents →
            </Link>
          </div>
        </Card>
      </div>

      {/* Roadmap Modules Grid */}
      <div className="space-y-3">
        <h2 className="text-lg font-semibold tracking-tight">Platform Modules</h2>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {MODULE_NAV.map((mod) => {
            const Icon = mod.icon;
            return (
              <Link key={mod.href} href={mod.href} className="group block">
                <Card className="h-full transition-colors group-hover:border-violet-500/40">
                  <CardHeader>
                    <div className="flex items-center gap-2.5">
                      <Icon className="h-4 w-4 text-violet-500" />
                      <CardTitle className="text-sm">{mod.label}</CardTitle>
                    </div>
                    <Badge tone="neutral">{mod.phase}</Badge>
                  </CardHeader>
                  <CardDescription className="text-xs">{mod.description}</CardDescription>
                </Card>
              </Link>
            );
          })}
        </div>
      </div>
    </div>
  );
}
