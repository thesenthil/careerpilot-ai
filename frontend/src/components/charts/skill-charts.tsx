"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

export interface CategoryScoreDatum {
  category: string;
  score: number;
}

const CATEGORY_LABELS: Record<string, string> = {
  programming_language: "Languages",
  backend_api: "Backend",
  frontend_ui: "Frontend",
  database: "Databases",
  cloud_devops: "Cloud/Ops",
  testing_quality: "Testing",
  cs_fundamentals: "CS Core",
  interview_competency: "Interview",
  architecture: "Arch",
  ai_ml: "AI / ML",
  collaboration: "Teamwork",
};

function shortCategoryLabel(raw: string): string {
  const key = raw.trim().toLowerCase().replaceAll(" ", "_");
  return CATEGORY_LABELS[key] ?? raw;
}

export function SkillRadarBreakdownChart({ data }: { data: CategoryScoreDatum[] }) {
  if (data.length === 0) return null;
  const formatted = data.map((d) => ({ ...d, category: shortCategoryLabel(d.category) }));
  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <RadarChart data={formatted} outerRadius="58%" margin={{ top: 12, right: 32, bottom: 12, left: 32 }}>
          <PolarGrid stroke="rgba(148,163,184,0.22)" />
          <PolarAngleAxis dataKey="category" tick={{ fontSize: 11, fill: "#94a3b8" }} />
          <PolarRadiusAxis domain={[0, 100]} tick={{ fontSize: 10, fill: "#94a3b8" }} />
          <Radar
            name="Coverage %"
            dataKey="score"
            stroke="#7c3aed"
            fill="#7c3aed"
            fillOpacity={0.35}
          />
          <Tooltip
            contentStyle={{
              backgroundColor: "#111116",
              border: "1px solid rgba(255,255,255,0.12)",
              borderRadius: "0.75rem",
              color: "#f8fafc",
              fontSize: "12px",
            }}
          />
        </RadarChart>
      </ResponsiveContainer>
    </div>
  );
}

export function PortfolioCategoryChart({ data }: { data: CategoryScoreDatum[] }) {
  if (data.length === 0) return null;
  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 8, right: 12, left: -18, bottom: 20 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.18)" />
          <XAxis
            dataKey="category"
            tick={{ fontSize: 10, fill: "#94a3b8" }}
            interval={0}
            angle={-15}
            textAnchor="end"
          />
          <YAxis domain={[0, 100]} tick={{ fontSize: 11, fill: "#94a3b8" }} />
          <Tooltip
            contentStyle={{
              backgroundColor: "#111116",
              border: "1px solid rgba(255,255,255,0.12)",
              borderRadius: "0.75rem",
              color: "#f8fafc",
              fontSize: "12px",
            }}
          />
          <Bar dataKey="score" fill="#7c3aed" radius={[6, 6, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
