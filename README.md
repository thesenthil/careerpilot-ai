# CareerPilot AI

> **Your AI-powered career readiness companion.**

CareerPilot AI is an integrated, production-oriented AI career development platform designed for college students, freshers, internship seekers, software developers, experienced professionals, and placement candidates. It guides users seamlessly from resume creation and ATS evidence auditing to job matching, skill gap closure, coding preparation, real-time AI voice interviews, and career analytics.

---

## End-to-End User Journey

```text
Register → Create Profile → Upload Resume → ATS Analysis → Job Matching
   → Skill Gap Analysis → Personalized Learning → Interview Preparation
   → AI Voice Interview → Performance Analytics
```

---

## Core Modules & Advanced Features

### 10 Core Modules
1. **AI Resume Builder** — Structured profile-to-resume authoring, constrained formatting, live paginated preview, single-source DOCX/PDF export, and truth-preserving tailoring.
2. **AI ATS Resume Analyzer** — Hybrid deterministic evidence checks + AI semantic ClaimCheck, keyword coverage, recruiter 10-second scan, and exact diff suggestions.
3. **AI Job Matching System** — Semantic + constraint-based job fit scoring, match rationale, and Kanban/table application tracking (using user-supplied or authorized job sources; never invented postings).
4. **AI Interview Preparation** — Behavioral, technical, system design, and resume-defense prep tailored to target JDs.
5. **Real-Time AI Voice Interviewer** — Hands-free real-time voice interviews (WebSocket/WebRTC + VAD + STT/LLM/TTS) with text fallback, live transcript, and RAG-grounded post-interview feedback.
6. **AI Skill Gap Analyzer** — Evidence-weighted comparison between candidate capabilities and target roles.
7. **Personalized AI Learning Roadmap** — Phased, milestone-driven study plans with curated RAG resources and progress tracking.
8. **Coding Interview Preparation** — Embedded Monaco Editor with Judge0 sandboxed execution, test suites, complexity analysis, and Socratic AI hints.
9. **Career Progress Dashboard** — Readiness trends, ATS trajectory, interview scores, coding velocity, and application funnel analytics.
10. **Gen Z Career Experience (Gamification)** — Tasteful streaks, XP, readiness tiers, and skill quests built inside a sleek Linear/Vercel-inspired dark SaaS UI.

### 10 Advanced Features
- **Career Twin** — Living digital readiness model simulating role fit and "what-if" skill investments.
- **AI Interview Memory** — Longitudinal cross-session memory of strengths, recurring blind spots, and storytelling gaps.
- **Adaptive Interview Difficulty** — Dynamic per-turn follow-up depth, hinting, and difficulty scaling.
- **GitHub Portfolio Analyzer** — Extracts verified engineering evidence from public repositories.
- **Company Interview Preparation** — Company-specific interview loop briefs, engineering values, and rubric alignment.
- **Job Description Decoder** — Surfaces hidden seniority expectations, must-haves vs nice-to-haves, and red flags.
- **AI Application Copilot** — Truth-grounded cover letters, recruiter outreach emails, and screening answers.
- **Multilingual Interview Preparation** — Multi-language voice/text practice and script-safe document rendering.
- **Interview Replay** — Turn-by-turn transcript/audio review with rubric annotations and improved answer drafts.
- **Personalized Career Assistant** — Context-aware RAG + tool-using advisor grounded in the user's Career Twin and Interview Memory.

---

## Technology Stack

| Layer | Technologies |
|---|---|
| **Frontend** | Next.js (App Router), React, TypeScript, Tailwind CSS, shadcn/ui, Lucide Icons, Recharts, Monaco Editor |
| **Backend** | Python 3.12+, FastAPI, SQLAlchemy 2.0 (async), Pydantic v2, Alembic |
| **Database & Cache** | PostgreSQL 16 + `pgvector`, Redis 7 |
| **AI & RAG** | Gemini API (primary) behind `AIGateway` (OpenAI / Anthropic / Ollama compatible), Sentence Transformers, Structured JSON outputs |
| **Documents** | PyMuPDF (`fitz`), `python-docx` |
| **Voice** | WebRTC / WebSocket streaming, Silero VAD, STT/TTS adapters |
| **Code Execution** | Judge0 integration |
| **Infrastructure** | Docker, GitHub Actions, Vercel (Frontend) + Managed Container Host (Backend) |

---

## Documentation Index

> **Current Phase:** Phase 5 Complete & Live Verified (`phase-5g-complete` on `feature/phase-5-coding-interview-prep`). 63 original verified DSA problems across 21 topics (315 tests), Monaco Playground & drafts, consent-gated AI Mentor/Debugger/Problem Generator (`unverified_draft` gated), isolated read-only `:memory:` SQLite SQL Sandbox (12 challenges), 11-algorithm Visualizer, 13 non-affiliated Campus Placement Tracks, server-enforced Timed Mock Assessments (AI locked in scored mode), Phase 4 Skill Gap + Roadmap integration, Coding Analytics, and truthful offline `CodeExecutionGateway` (requires cgroup-v1 Linux/microVM Judge0 worker for live code runs) are complete and verified. Ready for Phase 6 approval.

### Quickstart (Local Development)

1. Start **Docker Desktop**, then boot PostgreSQL (`pgvector`) and Redis:
   ```powershell
   docker compose up -d --wait postgres redis
   ```
2. Apply database migrations and start the FastAPI backend:
   ```powershell
   cd backend
   .\.venv\Scripts\alembic.exe upgrade head
   .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
   ```
3. Start the Next.js frontend in a second terminal:
   ```powershell
   cd frontend
   npm run dev
   ```
4. Open `http://localhost:3000` (API Swagger docs at `http://127.0.0.1:8000/docs`).
5. *(Optional Live AI & GitHub Check)* Add a free-tier Google AI Studio `GEMINI_API_KEY` (and optional `GITHUB_API_TOKEN` for higher GitHub REST quotas) inside `backend/.env` and run synthetic live verification:
   ```powershell
   backend\.venv\Scripts\python.exe backend\scripts\verify_live_ai.py
   backend\.venv\Scripts\python.exe backend\scripts\verify_phase4_live.py
   backend\.venv\Scripts\python.exe backend\scripts\verify_phase5_live.py
   ```

| Document | Contents |
|---|---|
| [AGENTS.md](file:///D:/careerpilot-ai/AGENTS.md) | Persistent engineering, security, and Antigravity workflow rules |
| [docs/SRS.md](file:///D:/careerpilot-ai/docs/SRS.md) | Complete Software Requirements Specification (10 modules + 10 advanced features + NFRs) |
| [docs/ARCHITECTURE.md](file:///D:/careerpilot-ai/docs/ARCHITECTURE.md) | System architecture, tech selection rationale, module dependency map, UI/navigation map, folder structure |
| [docs/DATABASE.md](file:///D:/careerpilot-ai/docs/DATABASE.md) | Database ER diagram and complete PostgreSQL + pgvector schema proposal |
| [docs/API_PLAN.md](file:///D:/careerpilot-ai/docs/API_PLAN.md) | REST & WebSocket API endpoint contracts across all modules |
| [docs/AI_ARCHITECTURE.md](file:///D:/careerpilot-ai/docs/AI_ARCHITECTURE.md) | Multi-provider AI Gateway, agent pipelines, RAG, and real-time voice interview architecture |
| [docs/REFERENCE_REPOSITORIES.md](file:///D:/careerpilot-ai/docs/REFERENCE_REPOSITORIES.md) | Analysis, comparison, and licensing audit of the 6 GitHub reference repositories |
| [docs/SECURITY.md](file:///D:/careerpilot-ai/docs/SECURITY.md) | Security, privacy controls, threat model, and testing strategy |
| [docs/DEVELOPMENT_ROADMAP.md](file:///D:/careerpilot-ai/docs/DEVELOPMENT_ROADMAP.md) | Phase-by-phase build roadmap, deployment topology, complexity & external service estimates |
| [docs/PROJECT_STATUS.md](file:///D:/careerpilot-ai/docs/PROJECT_STATUS.md) | Living project tracker, milestone status, and architectural decision log |
| [docs/INTERVIEW_ENGINE_ARCHITECTURE.md](file:///D:/careerpilot-ai/docs/INTERVIEW_ENGINE_ARCHITECTURE.md) | Phase 6 adaptive interview engine, 18 modes, truth guardrails & lifecycle |
| [docs/VOICE_INTERVIEW_ARCHITECTURE.md](file:///D:/careerpilot-ai/docs/VOICE_INTERVIEW_ARCHITECTURE.md) | Modular STT/TTS gateways, WebSocket voice transport, Text Fallback & deferrals |
| [docs/INTERVIEW_EVALUATION_RUBRICS.md](file:///D:/careerpilot-ai/docs/INTERVIEW_EVALUATION_RUBRICS.md) | Hybrid AI + deterministic rubrics, pacing telemetry & separated readiness metrics |
| [docs/INTERVIEW_QUESTION_AUTHORING.md](file:///D:/careerpilot-ai/docs/INTERVIEW_QUESTION_AUTHORING.md) | Curated 310-question clean-room catalog & 13 public company packs |
| [docs/AUDIO_PRIVACY_AND_RETENTION.md](file:///D:/careerpilot-ai/docs/AUDIO_PRIVACY_AND_RETENTION.md) | Strict opt-out consents, container magic-byte validation & deletion guarantees |

---

## Phase 6 Highlights & Local Startup Commands

- **AI Interview Prep Studio (`/interviews`):** 310 clean-room questions across 31 categories, 18 interview modes (`en`, `hi`, `ta`), 9 personas, anti-gaming difficulty adaptation, Truth-Guarded Behavioral STAR Coach, interactive SVG System Design Studio, 13 Company Prep Packs with non-affiliation disclaimers, Session Replay & `.md` export, opt-in `pgvector` Interview Memory, and Readiness & Coaching Analytics linked directly to Coding, isolated SQL Sandbox, free resources, and Learning Roadmap tasks.
- **Real-Time Voice Interviewer (`/voice-interview`):** Opt-out default microphone/recording consents, Vendor Cloud Speech disclosure banner, Web Speech API STT + editable transcript + `SpeechSynthesis` playback + Web Audio `AnalyserNode` meter + JWT-authenticated FastAPI WebSocket + instant Text Input Fallback. `gemini_live_enabled=false`, `local_stt_installed=false`, and `CODE_EXECUTION_ENABLED=false` remain enforced safely.

### Exact Local Startup Commands

```powershell
# 1. Infrastructure (when Docker Desktop is started with healthy disk space)
docker compose up -d postgres redis
cd backend ; .venv\Scripts\python.exe -m alembic upgrade head

# 2. Backend API (http://127.0.0.1:8000)
cd D:\careerpilot-ai\backend
D:\careerpilot-ai\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000

# 3. Frontend Production Server (http://localhost:3000)
cd D:\careerpilot-ai\frontend
.\node_modules\.bin\next start -p 3000
```
