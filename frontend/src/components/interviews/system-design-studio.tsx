"use client";

import { Boxes, CheckCircle2, Plus, RotateCcw, Sparkles } from "lucide-react";
import { useEffect, useState } from "react";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Textarea } from "@/components/ui/input";
import {
  interviewsApi,
  type SystemDesignCheckResult,
  type SystemDesignScenario,
} from "@/lib/api/interviews";

const PALETTE_BLOCKS = [
  "Client",
  "CDN Edge",
  "API Gateway",
  "FastAPI Cluster",
  "Redis Cache",
  "Async Queue",
  "Worker Pool",
  "PostgreSQL",
  "pgvector Store",
  "Object Storage",
];

export function SystemDesignStudioTab() {
  const [scenarios, setScenarios] = useState<SystemDesignScenario[]>([]);
  const [selectedSlug, setSelectedSlug] = useState("url-shortener");
  const [blocks, setBlocks] = useState<string[]>([
    "Client",
    "API Gateway",
    "FastAPI Cluster",
    "Redis Cache",
    "PostgreSQL",
  ]);
  const [reqNotes, setReqNotes] = useState("");
  const [capNotes, setCapNotes] = useState("");
  const [dataNotes, setDataNotes] = useState("");
  const [tradeoffNotes, setTradeoffNotes] = useState("");
  const [result, setResult] = useState<SystemDesignCheckResult | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    void interviewsApi
      .listSystemDesignScenarios()
      .then((rows) => {
        setScenarios(rows);
        if (rows.length > 0) {
          setSelectedSlug(rows[0].slug);
        }
      })
      .catch(() => undefined);
  }, []);

  const currentScenario = scenarios.find((s) => s.slug === selectedSlug) || null;
  const connections = blocks.slice(0, -1).map((b, i) => `${b} -> ${blocks[i + 1]}`);

  function togglePaletteBlock(name: string) {
    setBlocks((prev) => (prev.includes(name) ? prev.filter((x) => x !== name) : [...prev, name]));
  }

  async function handleEvaluate() {
    setBusy(true);
    try {
      const res = await interviewsApi.evaluateSystemDesign({
        scenario_slug: selectedSlug,
        components: blocks,
        connections,
        requirements_notes: reqNotes,
        capacity_notes: capNotes,
        data_model_notes: dataNotes,
        tradeoffs_notes: tradeoffNotes,
      });
      setResult(res);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-4">
      <Card className="space-y-4 p-4">
        <CardHeader className="p-0">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <CardTitle className="flex items-center gap-2 text-base">
                <Boxes className="h-4 w-4 text-blue-400" />
                System Design Studio &amp; Interactive Architecture Flow
              </CardTitle>
              <CardDescription>
                Select a real scalability prompt, compose lightweight architecture pipeline blocks,
                and verify coverage of capacity math, schema keys, and failure tradeoffs.
              </CardDescription>
            </div>
            <Badge tone="blue">Architecture Practice</Badge>
          </div>
        </CardHeader>

        <div className="grid gap-3 md:grid-cols-2">
          <div className="space-y-2">
            <label className="text-xs font-medium text-zinc-500 dark:text-zinc-400">
              Scenario
            </label>
            <select
              aria-label="System Design Scenario"
              value={selectedSlug}
              onChange={(e) => {
                setSelectedSlug(e.target.value);
                setResult(null);
              }}
              className="w-full rounded-lg border border-zinc-200 bg-white px-3 py-2 text-sm dark:border-white/10 dark:bg-[#18181f]"
            >
              {scenarios.map((sc) => (
                <option key={sc.slug} value={sc.slug}>
                  {sc.title} ({sc.difficulty})
                </option>
              ))}
            </select>
            {currentScenario ? (
              <div className="rounded-lg border border-zinc-200/80 p-3 text-xs dark:border-white/10">
                <p className="font-medium">{currentScenario.prompt_md}</p>
                <p className="mt-1 text-zinc-500 dark:text-zinc-400">
                  Target Scale: {currentScenario.target_scale}
                </p>
              </div>
            ) : null}
          </div>

          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium text-zinc-500 dark:text-zinc-400">
                Architecture Block Palette (Click to add/remove in flow)
              </span>
              <Button size="sm" variant="ghost" onClick={() => setBlocks(["Client", "API Gateway", "PostgreSQL"])}>
                <RotateCcw className="h-3 w-3" />
                Reset
              </Button>
            </div>
            <div className="flex flex-wrap gap-1.5">
              {PALETTE_BLOCKS.map((name) => {
                const active = blocks.includes(name);
                return (
                  <button
                    key={name}
                    type="button"
                    onClick={() => togglePaletteBlock(name)}
                    className={`inline-flex items-center gap-1 rounded-md border px-2.5 py-1 text-xs transition ${
                      active
                        ? "border-violet-500 bg-violet-500/15 font-medium text-violet-600 dark:text-violet-300"
                        : "border-zinc-200 hover:border-zinc-400 dark:border-white/10"
                    }`}
                  >
                    <Plus className="h-3 w-3" />
                    {name}
                  </button>
                );
              })}
            </div>

            {/* Lightweight accessible SVG Block Pipeline */}
            <div className="overflow-x-auto rounded-lg border border-zinc-200/80 bg-zinc-50/70 p-3 dark:border-white/10 dark:bg-black/20">
              <svg
                role="img"
                aria-label="Architecture diagram flow"
                width={Math.max(420, blocks.length * 145)}
                height={74}
                className="block"
              >
                {blocks.map((block, idx) => {
                  const x = 12 + idx * 140;
                  return (
                    <g key={block}>
                      <rect
                        x={x}
                        y={16}
                        width={116}
                        height={40}
                        rx={8}
                        fill="rgba(124, 58, 237, 0.14)"
                        stroke="rgba(124, 58, 237, 0.65)"
                        strokeWidth={1.5}
                      />
                      <text
                        x={x + 58}
                        y={40}
                        textAnchor="middle"
                        fontSize={11}
                        fill="currentColor"
                      >
                        {block.slice(0, 16)}
                      </text>
                      {idx < blocks.length - 1 ? (
                        <line
                          x1={x + 116}
                          y1={36}
                          x2={x + 140}
                          y2={36}
                          stroke="rgba(59, 130, 246, 0.8)"
                          strokeWidth={2}
                        />
                      ) : null}
                    </g>
                  );
                })}
              </svg>
            </div>
          </div>
        </div>

        <div className="grid gap-3 md:grid-cols-2">
          <div className="space-y-1">
            <label className="text-xs font-medium text-zinc-500">1. Functional &amp; API Scope</label>
            <Textarea
              rows={3}
              aria-label="Requirements notes"
              placeholder="Write/Read endpoints, HTTP status semantics, auth boundary, non-goals..."
              value={reqNotes}
              onChange={(e) => setReqNotes(e.target.value)}
            />
          </div>
          <div className="space-y-1">
            <label className="text-xs font-medium text-zinc-500">2. Back-of-Envelope Scale</label>
            <Textarea
              rows={3}
              aria-label="Capacity estimation notes"
              placeholder="10000 RPS reads, avg 500B metadata, ~100GB storage over 5 years..."
              value={capNotes}
              onChange={(e) => setCapNotes(e.target.value)}
            />
          </div>
          <div className="space-y-1">
            <label className="text-xs font-medium text-zinc-500">3. Data Model &amp; Keys</label>
            <Textarea
              rows={3}
              aria-label="Data model notes"
              placeholder="Primary keys, composite indexes on (user_id, created_at), TTL cleanup..."
              value={dataNotes}
              onChange={(e) => setDataNotes(e.target.value)}
            />
          </div>
          <div className="space-y-1">
            <label className="text-xs font-medium text-zinc-500">4. Bottlenecks &amp; Tradeoffs</label>
            <Textarea
              rows={3}
              aria-label="Tradeoff notes"
              placeholder="Cache-Aside Redis with jittered TTL, queue retries + DLQ, failover policy..."
              value={tradeoffNotes}
              onChange={(e) => setTradeoffNotes(e.target.value)}
            />
          </div>
        </div>

        <div className="flex justify-end">
          <Button size="sm" variant="primary" disabled={busy} onClick={() => void handleEvaluate()}>
            <Sparkles className="h-3.5 w-3.5" />
            {busy ? "Checking Coverage..." : "Evaluate System Design"}
          </Button>
        </div>
      </Card>

      {result ? (
        <Card className="space-y-2 border-blue-500/30 p-4 text-xs">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="text-sm font-semibold">
              Design Coverage Estimate: {result.readiness_estimate}/100 ({result.block_count} blocks,{" "}
              {result.connection_count} links)
            </p>
            <Badge tone={result.missing_areas.length === 0 ? "emerald" : "amber"}>
              {result.missing_areas.length === 0 ? "All Core Areas Covered" : "Needs Refinement"}
            </Badge>
          </div>
          {result.covered_areas.map((c) => (
            <p key={c} className="flex items-center gap-1.5 text-emerald-500 dark:text-emerald-300">
              <CheckCircle2 className="h-3.5 w-3.5" />
              Covered: {c}
            </p>
          ))}
          {result.missing_areas.length > 0 ? (
            <Alert variant="info" title="Next Improvement Areas" message={result.guidance} />
          ) : null}
        </Card>
      ) : null}
    </div>
  );
}
