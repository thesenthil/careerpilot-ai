"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type {
  ActivityDayItem,
  DifficultyBreakdownItem,
  TopicAnalyticsItem,
} from "@/lib/api/coding";

export function TopicReadinessChart({ items }: { items: TopicAnalyticsItem[] }) {
  const activeOrCore = items.filter((t) => t.total_submissions > 0).slice(0, 10);
  const shown = activeOrCore.length > 0 ? activeOrCore : items.slice(0, 8);
  return (
    <div className="h-60 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={shown} margin={{ top: 8, right: 12, left: -12, bottom: 20 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.2)" />
          <XAxis
            dataKey="name"
            tick={{ fontSize: 10, fill: "#94a3b8" }}
            interval={0}
            angle={-22}
            textAnchor="end"
          />
          <YAxis domain={[0, 100]} tick={{ fontSize: 10, fill: "#94a3b8" }} />
          <Tooltip
            contentStyle={{
              backgroundColor: "#111116",
              border: "1px solid #2A2A35",
              borderRadius: "8px",
              fontSize: "12px",
              color: "#f4f4f5",
            }}
          />
          <Bar dataKey="readiness_estimate" name="Readiness %" fill="#7c3aed" radius={[4, 4, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

export function DifficultyProgressChart({ items }: { items: DifficultyBreakdownItem[] }) {
  return (
    <div className="h-52 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={items} margin={{ top: 8, right: 12, left: -12, bottom: 4 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.2)" />
          <XAxis dataKey="difficulty" tick={{ fontSize: 11, fill: "#94a3b8" }} />
          <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: "#94a3b8" }} />
          <Tooltip
            contentStyle={{
              backgroundColor: "#111116",
              border: "1px solid #2A2A35",
              borderRadius: "8px",
              fontSize: "12px",
              color: "#f4f4f5",
            }}
          />
          <Bar dataKey="solved" name="Solved" fill="#10b981" radius={[4, 4, 0, 0]} />
          <Bar dataKey="total" name="Curated Total" fill="#3b82f6" radius={[4, 4, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

export function CodingActivityHeatmap({ days }: { days: ActivityDayItem[] }) {
  return (
    <div className="grid grid-cols-7 gap-2 sm:grid-cols-14">
      {days.map((d) => {
        const bg =
          d.accepted > 0
            ? "border-emerald-500/40 bg-emerald-500/20 text-emerald-700 dark:text-emerald-300"
            : d.events > 0
              ? "border-violet-500/40 bg-violet-500/15 text-violet-700 dark:text-violet-300"
              : "border-zinc-200 bg-zinc-50 text-zinc-400 dark:border-[#2A2A35] dark:bg-[#0D0D12]";
        return (
          <div
            key={d.date}
            title={`${d.date}: ${d.events} actions, ${d.accepted} accepted`}
            className={`rounded-lg border p-2 text-center text-[10px] ${bg}`}
          >
            <p className="font-mono">{d.date.slice(5)}</p>
            <p className="text-xs font-bold">{d.events}</p>
          </div>
        );
      })}
    </div>
  );
}
