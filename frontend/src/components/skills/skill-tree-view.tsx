"use client";

import { ArrowRight, CheckCircle2, Circle, Clock, GitBranch, Sparkles } from "lucide-react";
import { useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";

export interface SkillTreeNodeData {
  slug: string;
  label: string;
  category: string;
  state: "completed" | "in_progress" | "planned" | "optional";
  prerequisites: string[];
  estimatedHours?: number;
  detail?: string;
}

const STATE_STYLE: Record<
  SkillTreeNodeData["state"],
  { badge: "emerald" | "violet" | "amber" | "blue"; label: string }
> = {
  completed: { badge: "emerald", label: "Completed / Evidenced" },
  in_progress: { badge: "violet", label: "In Progress / Self-Reported" },
  planned: { badge: "amber", label: "Planned Gap" },
  optional: { badge: "blue", label: "Optional / Stretch" },
};

export function SkillTreeView({ nodes }: { nodes: SkillTreeNodeData[] }) {
  const [viewType, setViewType] = useState<"tree" | "list">("tree");
  const [selectedSlug, setSelectedSlug] = useState<string>(nodes[0]?.slug ?? "");

  const bySlug = new Map(nodes.map((n) => [n.slug, n]));

  function computeDepth(slug: string, seen = new Set<string>()): number {
    const item = bySlug.get(slug);
    if (!item || seen.has(slug)) return 0;
    const validPres = item.prerequisites.filter((p) => bySlug.has(p));
    if (validPres.length === 0) return 0;
    const nextSeen = new Set(seen);
    nextSeen.add(slug);
    return 1 + Math.max(...validPres.map((p) => computeDepth(p, nextSeen)));
  }

  const tiers: SkillTreeNodeData[][] = [[], [], []];
  for (const n of nodes) {
    const d = Math.min(2, computeDepth(n.slug));
    tiers[d].push(n);
  }
  const activeNode = bySlug.get(selectedSlug) ?? nodes[0] ?? null;

  if (nodes.length === 0) {
    return (
      <Card className="p-6 text-xs text-zinc-500">
        Run Skill Gap Analysis or generate a Roadmap to populate the interactive Skill Tree.
      </Card>
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
        <div className="flex flex-wrap items-center gap-2">
          <Badge tone="emerald">Completed / Evidenced</Badge>
          <Badge tone="violet">In Progress</Badge>
          <Badge tone="amber">Planned</Badge>
          <Badge tone="blue">Optional</Badge>
        </div>
        <div className="inline-flex rounded-lg border border-zinc-200 p-0.5 dark:border-[#2A2A35]">
          <button
            type="button"
            onClick={() => setViewType("tree")}
            className={`rounded-md px-2.5 py-1 text-xs ${
              viewType === "tree" ? "bg-violet-600 text-white" : "text-zinc-500"
            }`}
          >
            Prerequisite Tree
          </button>
          <button
            type="button"
            onClick={() => setViewType("list")}
            className={`rounded-md px-2.5 py-1 text-xs ${
              viewType === "list" ? "bg-violet-600 text-white" : "text-zinc-500"
            }`}
          >
            Accessible List
          </button>
        </div>
      </div>

      {viewType === "tree" ? (
        <div className="hidden gap-4 md:grid md:grid-cols-3">
          {["Tier 1 · Foundations", "Tier 2 · Core Role Skills", "Tier 3 · Applied & Scale"].map(
            (tierTitle, idx) => (
              <div
                key={tierTitle}
                className="space-y-2.5 rounded-xl border border-zinc-200/80 bg-zinc-50/70 p-3 dark:border-[#2A2A35] dark:bg-[#111116]/60"
              >
                <p className="text-[11px] font-semibold uppercase tracking-wide text-zinc-500">
                  {tierTitle} ({tiers[idx].length})
                </p>
                {tiers[idx].map((node) => {
                  const cfg = STATE_STYLE[node.state];
                  const isSel = activeNode?.slug === node.slug;
                  return (
                    <button
                      key={node.slug}
                      type="button"
                      onClick={() => setSelectedSlug(node.slug)}
                      aria-pressed={isSel}
                      className={`w-full rounded-xl border p-3 text-left transition focus:outline-none focus:ring-2 focus:ring-violet-500 ${
                        isSel
                          ? "border-violet-500 bg-violet-500/10"
                          : "border-zinc-200 bg-white/80 hover:border-violet-400/60 dark:border-[#2A2A35] dark:bg-[#181820]"
                      }`}
                    >
                      <div className="flex items-start justify-between gap-2">
                        <span className="flex items-center gap-1.5 text-xs font-semibold">
                          {node.state === "completed" ? (
                            <CheckCircle2 className="h-3.5 w-3.5 text-emerald-500" />
                          ) : node.state === "in_progress" ? (
                            <Clock className="h-3.5 w-3.5 text-violet-500" />
                          ) : node.state === "optional" ? (
                            <Sparkles className="h-3.5 w-3.5 text-blue-500" />
                          ) : (
                            <Circle className="h-3.5 w-3.5 text-amber-500" />
                          )}
                          {node.label}
                        </span>
                        <Badge tone={cfg.badge}>{node.estimatedHours ?? 8}h</Badge>
                      </div>
                      {node.prerequisites.length > 0 && (
                        <p className="mt-1.5 flex items-center gap-1 text-[10px] text-zinc-500">
                          <GitBranch className="h-3 w-3" /> Requires:{" "}
                          {node.prerequisites.join(", ")}
                        </p>
                      )}
                    </button>
                  );
                })}
              </div>
            )
          )}
        </div>
      ) : null}

      {/* Mobile always-accessible list view (and desktop when List selected) */}
      <div className={viewType === "list" ? "space-y-2" : "space-y-2 md:hidden"}>
        {nodes.map((node) => {
          const cfg = STATE_STYLE[node.state];
          return (
            <button
              key={node.slug}
              type="button"
              onClick={() => setSelectedSlug(node.slug)}
              className={`flex w-full items-center justify-between gap-2 rounded-xl border p-3 text-left text-xs ${
                activeNode?.slug === node.slug
                  ? "border-violet-500 bg-violet-500/10"
                  : "border-zinc-200 bg-white dark:border-[#2A2A35] dark:bg-[#111116]"
              }`}
            >
              <div>
                <p className="font-semibold">{node.label}</p>
                <p className="text-[11px] text-zinc-500">
                  {node.category.replaceAll("_", " ")}
                  {node.prerequisites.length > 0
                    ? ` · Prerequisites: ${node.prerequisites.join(", ")}`
                    : " · Foundation"}
                </p>
              </div>
              <Badge tone={cfg.badge}>{cfg.label}</Badge>
            </button>
          );
        })}
      </div>

      {activeNode && (
        <Card className="cp-glass space-y-1.5 text-xs">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="font-semibold">
              {activeNode.label}{" "}
              <span className="font-normal text-zinc-500">
                ({activeNode.category.replaceAll("_", " ")})
              </span>
            </p>
            <Badge tone={STATE_STYLE[activeNode.state].badge}>
              {STATE_STYLE[activeNode.state].label}
            </Badge>
          </div>
          {activeNode.prerequisites.length > 0 && (
            <p className="flex items-center gap-1 text-zinc-500">
              <ArrowRight className="h-3 w-3 text-violet-500" /> Builds on:{" "}
              {activeNode.prerequisites.join(" → ")}
            </p>
          )}
          {activeNode.detail && (
            <p className="text-zinc-700 dark:text-zinc-300">{activeNode.detail}</p>
          )}
        </Card>
      )}
    </div>
  );
}
