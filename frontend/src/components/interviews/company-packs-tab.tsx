"use client";

import { Building2, ExternalLink, Play } from "lucide-react";
import { useState } from "react";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import type { CompanyPack } from "@/lib/api/interviews";

interface CompanyPacksTabProps {
  packs: CompanyPack[];
  onLaunchCompanyMock: (pack: CompanyPack) => void;
}

export function CompanyPacksTab({ packs, onLaunchCompanyMock }: CompanyPacksTabProps) {
  const [filterType, setFilterType] = useState<"all" | "product" | "fintech" | "enterprise_service">(
    "all"
  );
  const [selectedSlug, setSelectedSlug] = useState<string>(packs[0]?.slug || "google");

  const filtered =
    filterType === "all" ? packs : packs.filter((p) => p.company_type === filterType);
  const activePack =
    filtered.find((p) => p.slug === selectedSlug) || filtered[0] || packs[0] || null;

  return (
    <div className="space-y-4">
      <Alert
        variant="info"
        title="Educational Guidance Only — Non-Affiliation Notice"
        message="All 13 Company Prep Packs present original preparation guidance informed by verified public career pages. CareerPilot AI has no affiliation with and stores zero confidential employer question banks."
      />

      <div className="flex flex-wrap items-center gap-2">
        {(
          [
            ["all", `All Companies (${packs.length})`],
            ["product", "Product Tech"],
            ["fintech", "FinTech"],
            ["enterprise_service", "Enterprise & Campus"],
          ] as const
        ).map(([val, label]) => (
          <Button
            key={val}
            size="sm"
            variant={filterType === val ? "primary" : "outline"}
            onClick={() => setFilterType(val)}
          >
            {label}
          </Button>
        ))}
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <div className="space-y-2 lg:col-span-1">
          {filtered.map((pack) => (
            <button
              key={pack.slug}
              type="button"
              onClick={() => setSelectedSlug(pack.slug)}
              className={`w-full rounded-xl border p-3 text-left transition ${
                activePack?.slug === pack.slug
                  ? "border-violet-500 bg-violet-500/10"
                  : "border-zinc-200/80 hover:border-violet-400/50 dark:border-white/10"
              }`}
            >
              <div className="flex items-center justify-between gap-2">
                <span className="flex items-center gap-1.5 text-sm font-semibold">
                  <Building2 className="h-3.5 w-3.5 text-violet-400" />
                  {pack.company_name}
                </span>
                <Badge tone="neutral">{pack.company_type.replaceAll("_", " ")}</Badge>
              </div>
              <p className="mt-1 line-clamp-1 text-xs text-zinc-500 dark:text-zinc-400">
                {pack.topics.join(" · ")}
              </p>
            </button>
          ))}
        </div>

        {activePack ? (
          <Card className="space-y-4 p-5 lg:col-span-2">
            <CardHeader className="p-0">
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div>
                  <CardTitle>{activePack.company_name} Preparation Blueprint</CardTitle>
                  <CardDescription>
                    Verified Public Source Date: {activePack.verified_date}
                  </CardDescription>
                </div>
                <Button size="sm" variant="primary" onClick={() => onLaunchCompanyMock(activePack)}>
                  <Play className="h-3.5 w-3.5" />
                  Launch {activePack.company_name} Mock
                </Button>
              </div>
            </CardHeader>

            <p className="text-sm text-zinc-700 dark:text-zinc-300">
              {activePack.format_guidance_md}
            </p>

            <div className="grid gap-3 text-xs md:grid-cols-2">
              <div className="rounded-lg border border-zinc-200/80 p-3 dark:border-white/10">
                <p className="mb-1.5 font-semibold text-violet-400">DSA &amp; Problem Focus</p>
                <ul className="list-disc space-y-1 pl-4">
                  {activePack.dsa_topics.map((t) => (
                    <li key={t}>{t}</li>
                  ))}
                </ul>
              </div>
              <div className="rounded-lg border border-zinc-200/80 p-3 dark:border-white/10">
                <p className="mb-1.5 font-semibold text-blue-400">Core Fundamentals</p>
                <ul className="list-disc space-y-1 pl-4">
                  {activePack.fundamentals.map((f) => (
                    <li key={f}>{f}</li>
                  ))}
                </ul>
              </div>
              <div className="rounded-lg border border-zinc-200/80 p-3 dark:border-white/10">
                <p className="mb-1.5 font-semibold text-emerald-400">Behavioral &amp; HR Themes</p>
                <ul className="list-disc space-y-1 pl-4">
                  {[...activePack.behavioral_themes, ...activePack.hr_themes].map((b) => (
                    <li key={b}>{b}</li>
                  ))}
                </ul>
              </div>
              <div className="rounded-lg border border-zinc-200/80 p-3 dark:border-white/10">
                <p className="mb-1.5 font-semibold text-amber-400">Day-Before Prep Checklist</p>
                <ul className="list-disc space-y-1 pl-4">
                  {activePack.checklist.map((c) => (
                    <li key={c}>{c}</li>
                  ))}
                </ul>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-2 border-t border-zinc-200/80 pt-3 text-xs dark:border-white/10">
              <span className="font-medium text-zinc-500">Official Career Links:</span>
              {activePack.source_urls.map((src) => (
                <a
                  key={src.url}
                  href={src.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1 rounded-md border border-zinc-200 px-2.5 py-1 hover:border-violet-400 dark:border-white/10"
                >
                  {src.label}
                  <ExternalLink className="h-3 w-3" />
                </a>
              ))}
            </div>
          </Card>
        ) : null}
      </div>
    </div>
  );
}
