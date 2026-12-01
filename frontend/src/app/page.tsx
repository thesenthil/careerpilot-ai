import Link from "next/link";
import {
  ArrowRight,
  CheckCircle2,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { ThemeToggle } from "@/components/layout/theme-toggle";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { MODULE_NAV } from "@/lib/navigation";

const JOURNEY_STEPS = [
  "Register & Persona",
  "Master Profile",
  "ATS Evidence",
  "Job Matching",
  "Skill Gap & Roadmap",
  "Coding & Voice Interview",
  "Readiness Analytics",
];

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-[var(--bg-canvas)] text-[var(--text-primary)]">
      {/* Top Navbar */}
      <header className="sticky top-0 z-40 border-b border-zinc-200/80 bg-white/80 backdrop-blur-md dark:border-white/10 dark:bg-[#09090b]/80">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6">
          <Link href="/" className="flex items-center gap-2.5">
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-violet-600 to-blue-600 text-white">
              <Sparkles className="h-4 w-4" />
            </span>
            <span className="text-base font-bold tracking-tight">CareerPilot AI</span>
          </Link>

          <div className="flex items-center gap-2.5">
            <ThemeToggle />
            <Link href="/login">
              <Button variant="ghost" size="sm">
                Sign in
              </Button>
            </Link>
            <Link href="/register">
              <Button size="sm">
                Get Started
                <ArrowRight className="h-3.5 w-3.5" />
              </Button>
            </Link>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="relative overflow-hidden px-4 pt-16 pb-14 sm:px-6 md:pt-24">
        <div className="pointer-events-none absolute inset-x-0 top-0 -z-10 mx-auto h-96 max-w-4xl rounded-full bg-gradient-to-r from-violet-600/20 via-blue-600/15 to-transparent blur-3xl" />

        <div className="mx-auto max-w-4xl text-center">
          <Badge tone="violet" className="mb-5">
            Phase 1 Foundation · Truth-First Career Readiness OS
          </Badge>
          <h1 className="text-4xl font-bold tracking-tight sm:text-6xl">
            Your AI-powered{" "}
            <span className="bg-gradient-to-r from-violet-500 to-blue-500 bg-clip-text text-transparent">
              career readiness
            </span>{" "}
            companion.
          </h1>
          <p className="mx-auto mt-5 max-w-2xl text-base text-zinc-600 sm:text-lg dark:text-zinc-400">
            One connected platform taking students, developers, and job seekers from
            verified profile building and ATS evidence auditing to coding drills and
            real-time AI voice interviews.
          </p>

          <div className="mt-8 flex flex-wrap items-center justify-center gap-3">
            <Link href="/register">
              <Button size="lg">
                Create Free Account
                <ArrowRight className="h-4 w-4" />
              </Button>
            </Link>
            <Link href="/login">
              <Button variant="outline" size="lg">
                Open Workspace
              </Button>
            </Link>
          </div>

          <div className="mt-8 flex flex-wrap items-center justify-center gap-x-6 gap-y-2 text-xs text-zinc-500 dark:text-zinc-400">
            <span className="flex items-center gap-1.5">
              <ShieldCheck className="h-4 w-4 text-emerald-500" />
              Zero fabricated qualifications
            </span>
            <span className="flex items-center gap-1.5">
              <CheckCircle2 className="h-4 w-4 text-violet-500" />
              Opt-in voice recording privacy
            </span>
            <span className="flex items-center gap-1.5">
              <CheckCircle2 className="h-4 w-4 text-blue-500" />
              Modular Monolith · Next.js + FastAPI
            </span>
          </div>
        </div>
      </section>

      {/* End-to-End Journey Strip */}
      <section className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
        <Card className="cp-glass p-6">
          <p className="mb-4 text-xs font-semibold tracking-wider text-violet-600 uppercase dark:text-violet-300">
            Complete Career Readiness Pipeline
          </p>
          <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-7">
            {JOURNEY_STEPS.map((step, idx) => (
              <div
                key={step}
                className="flex items-center gap-2 rounded-lg border border-zinc-200/70 bg-white/80 px-3 py-2.5 text-xs font-medium dark:border-white/10 dark:bg-[#111116]/90"
              >
                <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-violet-600/20 font-mono text-[11px] text-violet-600 dark:text-violet-300">
                  {idx + 1}
                </span>
                <span className="truncate">{step}</span>
              </div>
            ))}
          </div>
        </Card>
      </section>

      {/* 10 Core Modules Grid */}
      <section className="mx-auto max-w-7xl px-4 py-12 sm:px-6">
        <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
          <div>
            <h2 className="text-2xl font-bold tracking-tight">Ten Integrated Modules</h2>
            <p className="mt-1 text-sm text-zinc-500 dark:text-zinc-400">
              Built incrementally across verified engineering phases—never stubbed with fake AI outputs.
            </p>
          </div>
          <Badge tone="blue">Phase 1 Live: Auth, Profile & Dashboard Shell</Badge>
        </div>

        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {MODULE_NAV.map((mod) => {
            const Icon = mod.icon;
            return (
              <Card key={mod.href} className="flex flex-col justify-between transition-colors hover:border-violet-500/40">
                <CardHeader>
                  <div className="flex items-center gap-3">
                    <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-violet-500/10 text-violet-600 dark:text-violet-400">
                      <Icon className="h-4 w-4" />
                    </span>
                    <div>
                      <CardTitle className="text-sm">{mod.label}</CardTitle>
                      <span className="text-[11px] text-zinc-500 dark:text-zinc-400">
                        Module {mod.moduleNumber}
                      </span>
                    </div>
                  </div>
                  <Badge tone="neutral">{mod.phase}</Badge>
                </CardHeader>
                <CardDescription>{mod.description}</CardDescription>
              </Card>
            );
          })}
        </div>
      </section>
    </div>
  );
}
