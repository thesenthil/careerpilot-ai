import {
  BarChart3,
  Briefcase,
  ClipboardList,
  Code2,
  Compass,
  FileSearch,
  FileText,
  Flame,
  FolderGit2,
  LayoutDashboard,
  Map,
  MessageSquare,
  Mic,
  Settings,
  Sparkles,
  UserCircle2,
  type LucideIcon,
} from "lucide-react";

export interface NavItem {
  label: string;
  href: string;
  icon: LucideIcon;
  moduleNumber?: number;
  phase: "Live" | `Phase ${number}`;
  description: string;
}

export const WORKSPACE_NAV: NavItem[] = [
  {
    label: "Progress Dashboard",
    href: "/dashboard",
    icon: LayoutDashboard,
    moduleNumber: 9,
    phase: "Live",
    description: "Readiness index, profile completeness, and journey analytics.",
  },
  {
    label: "Master Profile",
    href: "/profile",
    icon: UserCircle2,
    phase: "Live",
    description: "Verified experience, skills, projects, and education store.",
  },
  {
    label: "Application Tracker",
    href: "/applications",
    icon: ClipboardList,
    phase: "Live",
    description: "Kanban pipeline stages, interview dates, follow-ups, and CSV export.",
  },
  {
    label: "AI Application Copilot",
    href: "/copilot",
    icon: Sparkles,
    phase: "Live",
    description: "Truth-grounded cover letters, recruiter outreach, and PDF/DOCX exports.",
  },
  {
    label: "GitHub Portfolio",
    href: "/github",
    icon: FolderGit2,
    phase: "Live",
    description: "Public repository stack, testing, CI/CD, and evidence readiness analysis.",
  },
];

export const MODULE_NAV: NavItem[] = [
  {
    label: "AI Resume Builder",
    href: "/resumes",
    icon: FileText,
    moduleNumber: 1,
    phase: "Phase 2",
    description: "Split-pane ATS-safe resume editor with single-source DOCX/PDF export.",
  },
  {
    label: "ATS Resume Analyzer",
    href: "/ats",
    icon: FileSearch,
    moduleNumber: 2,
    phase: "Phase 2",
    description: "Deterministic evidence audit, ClaimCheck truth guard, and diff patches.",
  },
  {
    label: "AI Job Matching",
    href: "/jobs",
    icon: Briefcase,
    moduleNumber: 3,
    phase: "Phase 3",
    description: "JD Decoder, hybrid semantic fit scoring, and Kanban pipeline tracker.",
  },
  {
    label: "Skill Gap Analyzer",
    href: "/skills",
    icon: Compass,
    moduleNumber: 6,
    phase: "Live",
    description: "Evidence-weighted gap matrix comparing profile vs target roles.",
  },
  {
    label: "Learning Roadmap",
    href: "/roadmap",
    icon: Map,
    moduleNumber: 7,
    phase: "Live",
    description: "Phased weekly study milestones grounded in free curated resources.",
  },
  {
    label: "Coding Interview Prep",
    href: "/coding",
    icon: Code2,
    moduleNumber: 8,
    phase: "Live",
    description: "63 DSA problems, Monaco IDE, SQL sandbox, AI mentor & mock assessments.",
  },
  {
    label: "AI Interview Prep",
    href: "/interviews",
    icon: MessageSquare,
    moduleNumber: 4,
    phase: "Phase 6",
    description: "Company prep packs, STAR/system-design drills, and text mock practice.",
  },
  {
    label: "AI Voice Interviewer",
    href: "/voice-interview",
    icon: Mic,
    moduleNumber: 5,
    phase: "Phase 6",
    description: "Real-time adaptive voice interviews with Replay and Interview Memory.",
  },
  {
    label: "Career Quests & XP",
    href: "/quests",
    icon: Flame,
    moduleNumber: 10,
    phase: "Phase 7",
    description: "Streaks, readiness tiers, skill quests, and Career Twin simulator.",
  },
];

export const ACCOUNT_NAV: NavItem[] = [
  {
    label: "Settings & Privacy",
    href: "/settings",
    icon: Settings,
    phase: "Live",
    description: "Account preferences, theme, language, and explicit privacy consents.",
  },
  {
    label: "Readiness Analytics",
    href: "/analytics",
    icon: BarChart3,
    phase: "Phase 7",
    description: "Longitudinal Career Twin projections and funnel conversion metrics.",
  },
];
