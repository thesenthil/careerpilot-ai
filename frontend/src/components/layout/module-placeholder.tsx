import Link from "next/link";
import { ArrowRight, Clock, ShieldCheck, type LucideIcon } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

export function ModulePlaceholder({
  moduleNumber,
  title,
  phase,
  summary,
  icon: Icon,
  plannedCapabilities,
}: {
  moduleNumber: number;
  title: string;
  phase: string;
  summary: string;
  icon: LucideIcon;
  plannedCapabilities: string[];
}) {
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="space-y-1.5">
          <div className="flex items-center gap-2">
            <Badge tone="violet">Module {moduleNumber}</Badge>
            <Badge tone="blue">Scheduled · {phase}</Badge>
          </div>
          <h1 className="text-2xl font-bold tracking-tight">{title}</h1>
          <p className="max-w-2xl text-sm text-zinc-500 dark:text-zinc-400">{summary}</p>
        </div>

        <Link href="/profile">
          <Button variant="outline">
            Prepare Master Profile
            <ArrowRight className="h-4 w-4" />
          </Button>
        </Link>
      </div>

      <Card className="cp-glass">
        <CardHeader>
          <div className="flex items-center gap-3">
            <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-violet-600/20 text-violet-600 dark:text-violet-300">
              <Icon className="h-5 w-5" />
            </span>
            <div>
              <CardTitle>Module Scheduled for {phase}</CardTitle>
              <CardDescription>
                Per CareerPilot AI engineering rules, no stubbed AI outputs or fake actions are
                displayed before this module&apos;s backend pipeline is built.
              </CardDescription>
            </div>
          </div>
        </CardHeader>

        <div className="mt-4 grid gap-3 sm:grid-cols-2">
          {plannedCapabilities.map((cap) => (
            <div
              key={cap}
              className="flex items-start gap-2.5 rounded-lg border border-zinc-200/70 bg-white/70 p-3 text-sm dark:border-white/10 dark:bg-[#111116]/80"
            >
              <Clock className="mt-0.5 h-4 w-4 shrink-0 text-blue-500" />
              <span>{cap}</span>
            </div>
          ))}
        </div>

        <div className="mt-5 flex flex-wrap items-center justify-between gap-3 border-t border-violet-500/20 pt-4 text-xs text-zinc-500 dark:text-zinc-400">
          <span className="flex items-center gap-1.5">
            <ShieldCheck className="h-4 w-4 text-emerald-500" />
            Everything you enter in Master Profile today will automatically power this module.
          </span>
          <Link href="/dashboard" className="font-medium text-violet-600 hover:underline dark:text-violet-400">
            Back to Dashboard
          </Link>
        </div>
      </Card>
    </div>
  );
}
