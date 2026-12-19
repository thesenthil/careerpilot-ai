"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { CategoryReadinessItem, SessionTrendItem } from "@/lib/api/interviews";

export function InterviewCategoryMasteryChart({ items }: { items: CategoryReadinessItem[] }) {
  if (items.length === 0) return null;
  const shown = items.slice(0, 10);
  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={shown} margin={{ top: 8, right: 12, left: -14, bottom: 24 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.2)" />
          <XAxis
            dataKey="category"
            tick={{ fontSize: 10, fill: "#94a3b8" }}
            interval={0}
            angle={-20}
            textAnchor="end"
          />
          <YAxis domain={[0, 100]} tick={{ fontSize: 11, fill: "#94a3b8" }} />
          <Tooltip
            contentStyle={{
              backgroundColor: "#111116",
              border: "1px solid #2A2A35",
              borderRadius: "8px",
              fontSize: "12px",
              color: "#f4f4f5",
            }}
          />
          <Bar
            dataKey="avg_score_est"
            name="Avg Practice Est."
            fill="#7c3aed"
            radius={[4, 4, 0, 0]}
          />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

export function InterviewScoreTrendChart({ items }: { items: SessionTrendItem[] }) {
  if (items.length === 0) return null;
  const formatted = items.map((s, idx) => ({
    ...s,
    label: `S${idx + 1} (${s.date.slice(5)})`,
  }));
  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={formatted} margin={{ top: 8, right: 12, left: -14, bottom: 8 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.2)" />
          <XAxis dataKey="label" tick={{ fontSize: 10, fill: "#94a3b8" }} />
          <YAxis domain={[0, 100]} tick={{ fontSize: 11, fill: "#94a3b8" }} />
          <Tooltip
            contentStyle={{
              backgroundColor: "#111116",
              border: "1px solid #2A2A35",
              borderRadius: "8px",
              fontSize: "12px",
              color: "#f4f4f5",
            }}
          />
          <Legend wrapperStyle={{ fontSize: "11px" }} />
          <Line
            type="monotone"
            dataKey="technical_score_est"
            name="Technical Est."
            stroke="#7c3aed"
            strokeWidth={2}
            dot={{ r: 3 }}
          />
          <Line
            type="monotone"
            dataKey="communication_score_est"
            name="Communication Est."
            stroke="#3b82f6"
            strokeWidth={2}
            dot={{ r: 3 }}
          />
          <Line
            type="monotone"
            dataKey="behavioral_score_est"
            name="Behavioral STAR Est."
            stroke="#10b981"
            strokeWidth={2}
            dot={{ r: 3 }}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
