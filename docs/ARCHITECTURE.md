# System Architecture & Technical Design — CareerPilot AI

---

## 1. High-Level System Architecture (Modular Monolith)

CareerPilot AI uses a **Modular Monolith** backend paired with a modern **Next.js App Router** frontend. Domain modules share one PostgreSQL + `pgvector` database and Redis event/job bus, communicating internally through typed Python service interfaces rather than network RPCs—eliminating microservice operational overhead while preserving clean module boundaries.

```mermaid
flowchart TB
    subgraph Client["Client Layer (Browser)"]
        UI["Next.js 15/16 App Router + React 19\nTailwind CSS + shadcn/ui + Recharts + Monaco"]
        Mic["Web Audio / MediaRecorder / WebRTC"]
    end

    subgraph Edge["API & Realtime Edge"]
        API["FastAPI Modular Monolith (REST + WebSocket)\nAuth Middleware · Rate Limiter · x-trace-id"]
    end

    subgraph Modules["Domain Modules (backend/app/modules/)"]
        M_Prof["Profile & GitHub"]
        M_Res["Resume Builder & Export"]
        M_ATS["ATS Evidence Analyzer"]
        M_Job["Job Matcher & JD Decoder & Copilot"]
        M_Gap["Skill Gap & Learning Roadmap"]
        M_Code["Coding Prep"]
        M_Int["Interview Prep, Adaptive & Replay"]
        M_Twin["Career Twin, Memory, Assistant & Gamification"]
    end

    subgraph Shared["Shared Infrastructure Services"]
        AIGW["AIGateway (Gemini / OpenAI / Anthropic / Ollama)"]
        RAG["Hybrid RAG (SentenceTransformers + pgvector)"]
        DocEng["Document Engine (PyMuPDF + python-docx + PDF Render)"]
        VoiceEng["Voice Pipeline (Silero VAD + STT + TTS)"]
        Judge["Judge0 Execution Adapter"]
        Worker["ARQ Async Worker (PDF / GitHub / Memory Consolidation)"]
    end

    subgraph Data["Persistence & State"]
        PG[("PostgreSQL 16 + pgvector")]
        Redis[("Redis 7\nSessions · Queues · Rate Limits")]
        Obj[("Object Storage\nLocal Volume / S3-R2 (Encrypted Resumes & Opt-in Audio)")]
    end

    UI -->|HTTPS JSON + x-trace-id| API
    Mic <-->|WSS Audio / WebRTC| API
    API --> Modules
    Modules --> Shared
    Shared --> Data
    Worker --> Shared
```

---

## 2. Technology Selection & Rationale

| Layer | Choice | Rationale & Trade-Offs |
|---|---|---|
| **Frontend Framework** | **Next.js (App Router) + React + TypeScript** | Industry-standard SSR/RSC + client interactivity, strong routing/layout nesting for multi-module SaaS, end-to-end strict TypeScript. |
| **UI & Styling** | **Tailwind CSS + shadcn/ui + Lucide + Motion** | Full ownership of accessible Radix-based primitives; effortless Linear/Vercel-style dark/light theming without fighting rigid component libraries. |
| **Charts & Code IDE** | **Recharts + Monaco Editor** | Recharts integrates cleanly with React/Tailwind CSS variables; Monaco provides VS Code-grade editing for Coding Prep. |
| **Backend Framework** | **Python 3.12+ + FastAPI** | Best-in-class async I/O (`uvicorn`), automatic OpenAPI docs, native Pydantic v2 validation, and seamless access to Python AI/NLP/PDF libraries. |
| **ORM & Migrations** | **SQLAlchemy 2.0 (async `asyncpg`) + Alembic** | Mature relational modeling, explicit transaction boundaries, full `pgvector` SQLAlchemy support, deterministic schema migrations. |
| **Database & Vectors** | **PostgreSQL 16 + `pgvector`** | Eliminates dual-database sync bugs between relational entities and vector embeddings; supports HNSW indexing + relational metadata pre-filtering in one SQL query. |
| **Cache & Background Jobs** | **Redis 7 + ARQ** | Lightweight Python-native async job queue (simpler than Celery for async FastAPI) plus ephemeral session state, WebSocket pub/sub, and sliding-window rate limiting. |
| **AI & Embeddings** | **Gemini API (`google-genai`) + `AIGateway` + `sentence-transformers`** | Gemini offers fast structured JSON, multimodal/live audio capability, and generous context windows; `AIGateway` abstracts OpenAI/Anthropic/Ollama; local `sentence-transformers` (`all-MiniLM-L6-v2` or `bge-small-en-v1.5`) avoids per-token embedding costs in dev. |
| **Document Processing** | **PyMuPDF (`fitz`) + `python-docx` + LibreOffice/Playwright** | PyMuPDF gives high-speed accurate PDF parsing; `python-docx` + LibreOffice Writer ensures single-source DOCX→PDF export parity (proven in `AI-Resume-Analyzer`), with static ATS-safe fonts. |
| **Voice Processing** | **WebSocket binary PCM/Opus (WebRTC optional) + Silero VAD + Modular STT/TTS** | Works reliably behind corporate/campus NATs over WSS without complex TURN servers initially, while keeping a clean transport interface to upgrade to WebRTC/LiveKit or Gemini Live. |
| **Code Execution** | **Judge0 CE (Docker self-hosted or RapidAPI)** | Battle-tested multi-language sandboxed execution (`cgroups`/isolate) so untrusted candidate code never runs inside the FastAPI container. |
| **Deployment** | **Docker Compose (local/self-host) · Vercel (FE) + Container Host (BE)** | Reproducible local dev with one `docker compose up`; clean split production hosting with managed Postgres + Redis. |

---

## 3. Complete Module Dependency Map

All internal Python dependencies **point inward** toward `core/` and `schemas/`. Cross-module writes happen only via explicit service interfaces or domain events—never by reaching into another module's SQLAlchemy models directly.

```mermaid
flowchart LR
    Routers["api/v1/* (HTTP & WS Controllers)"]
    Services["modules/*/service.py (Business Logic)"]
    Repos["modules/*/repository.py (User-Scoped DB Access)"]
    Models["modules/*/models.py (ORM)"]
    Schemas["modules/*/schemas.py + shared/schemas.py"]
    AIGW["ai/gateway.py + ai/prompts/"]
    RAG["rag/ (pgvector + SentenceTransformers)"]
    Infra["core/ (config, db, redis, security, telemetry)"]
    Adapters["adapters/ (documents, voice, judge0, github, jobs)"]

    Routers --> Services
    Routers --> Schemas
    Services --> Repos
    Services --> Schemas
    Services --> AIGW
    Services --> RAG
    Services --> Adapters
    Repos --> Models
    Repos --> Schemas
    Models --> Infra
    AIGW --> Infra
    AIGW --> Schemas
    RAG --> Infra
    Adapters --> Infra
    Adapters --> Schemas
```

### Cross-Module Event & Data Flow Rules
- **Profile Update** → emits `profile.updated` → invalidates stale ATS caches & queues Career Twin recomputation.
- **ATS Analysis / JD Decode** → feeds **Skill Gap Analyzer** & **Application Copilot**.
- **Coding Submission / Interview Completion** → emits `activity.completed` → updates **Gamification (XP/Streaks)**, **AI Interview Memory**, **Skill Mastery**, and **Career Twin**.
- **Strict Boundary Rule:** `services/` must never import `fastapi` HTTP objects, and `repositories/` must require `user_id: UUID` on every user-owned read/write method.

---

## 4. Frontend Page & Navigation Map

### 4.1 Visual Direction & Theme Tokens
- **Aesthetic:** Linear / Notion / Vercel inspired SaaS workspace.
- **Dark Theme (Default):** Background `#09090B` (Obsidian), Surface `#111116`, Elevated Card `#18181F`, Border `rgba(255,255,255,0.08)`, Primary Violet `#7C3AED`, Accent Electric Blue `#3B82F6`, Success `#10B981`, Warning `#F59E0B`.
- **Light Theme (Toggleable):** Background `#FAFAFC`, Surface `#FFFFFF`, Border `#E4E4E7`, Primary Violet `#6D28D9`, Accent Blue `#2563EB`.
- **Typography:** `Geist` / `Inter` for UI, `JetBrains Mono` for code, metrics, and trace IDs.

### 4.2 Route & Navigation Tree

```text
/                                   Landing page (Product overview, journey preview, CTA)
/login · /register                  Auth & onboarding wizard (persona, target roles, language, privacy consent)

/(app)                              Authenticated App Shell (Collapsible Sidebar + Top Command Bar + Assistant Drawer)
  ├── /dashboard                    Module 9 & 10: Readiness Index, Charts, Funnel, Streaks/XP, Next Actions
  ├── /twin                         Advanced: Career Twin Digital Model & "What-If" Readiness Simulator
  ├── /profile                      Master Profile Editor + Import Resume + GitHub Portfolio Analyzer
  ├── /resumes                      Module 1: Resume Library & Templates
  │     └── /[id]                   Split-pane Resume Editor + Constrained Rich Text + Live Paginated Preview + Export
  ├── /ats                          Module 2: ATS Evidence Workspace (Upload/Select Resume + JD -> Score, ClaimCheck, Diffs)
  ├── /jobs                         Module 3: Job Matching Feed + JD Decoder + Kanban Application Tracker + Copilot
  │     └── /[id]                   Job Detail, Decoded JD, Fit Breakdown, Cover Letter & Outreach Copilot
  ├── /skills                       Module 6 & 7: Skill Gap Matrix + Personalized AI Learning Roadmap
  ├── /coding                       Module 8: Coding Problem Bank + Filters (Company, Topic, Difficulty)
  │     └── /[slug]                 Monaco IDE + Judge0 Test Runner + Socratic AI Mentor + Complexity Review
  ├── /interviews                   Module 4 & 5: Interview Hub (Company Prep Packs, Setup Wizard, Past History)
  │     ├── /live/[sessionId]       Real-Time AI Voice / Text Interview Room (Audio Orb, Live Transcript, Adaptive Badge)
  │     └── /replay/[sessionId]     Advanced: Interview Replay (Audio + Transcript + Turn Scorecards + Rewrites)
  ├── /memory                       Advanced: AI Interview Memory Vault (Inspect, Pin, Edit, or Forget Insights)
  ├── /quests                       Module 10: Gamification Hub (XP Tiers, Quests, Badges, Streak Calendar)
  └── /settings                     AI Provider Preferences, Multilingual Defaults, Privacy/Audio Consent, Export/Delete Data

Global Overlay:
  └── Career Assistant Slide-Over Drawer (Cmd/Ctrl + K or Sparkle button, grounded in Twin + Memory)
```

---

## 5. Complete Project Folder Structure

```text
careerpilot-ai/
├── AGENTS.md
├── README.md
├── .gitignore
├── .env.example
├── docker-compose.yml
├── docs/
│   ├── SRS.md
│   ├── ARCHITECTURE.md
│   ├── DATABASE.md
│   ├── API_PLAN.md
│   ├── AI_ARCHITECTURE.md
│   ├── REFERENCE_REPOSITORIES.md
│   ├── SECURITY.md
│   ├── DEVELOPMENT_ROADMAP.md
│   └── PROJECT_STATUS.md
├── infra/
│   ├── caddy/Caddyfile
│   ├── judge0/judge0.conf
│   └── scripts/
├── frontend/
│   ├── package.json
│   ├── tsconfig.json
│   ├── next.config.ts
│   ├── components.json
│   ├── vitest.config.ts
│   ├── playwright.config.ts
│   ├── public/
│   │   └── fonts/                  # Static OFL font weights (Inter/Geist/IBM Plex/Noto subset)
│   └── src/
│       ├── app/                    # Next.js App Router pages ((auth), (app)/*)
│       ├── components/
│       │   ├── ui/                 # shadcn/ui primitives
│       │   ├── layout/             # Sidebar, Topbar, ThemeToggle, AssistantDrawer
│       │   ├── charts/             # Recharts wrappers
│       │   ├── resume/             # Split editor, paginated preview, templates
│       │   ├── coding/             # Monaco wrapper, test output panel
│       │   └── voice/              # Mic/VAD hook, waveform, transcript stream
│       ├── lib/
│       │   ├── api/                # Typed fetch client with x-trace-id + auth refresh
│       │   ├── stores/             # Zustand UI/session state
│       │   └── utils/
│       └── tests/                  # Vitest + Playwright E2E
└── backend/
    ├── pyproject.toml
    ├── alembic.ini
    ├── Dockerfile
    ├── alembic/
    │   └── versions/
    ├── knowledge_base/             # Curated study guides & company prep seeds
    ├── app/
    │   ├── main.py                 # FastAPI app factory, CORS, trace middleware
    │   ├── worker.py               # ARQ async worker entrypoint
    │   ├── core/                   # config, db, redis, security, telemetry, exceptions
    │   ├── ai/
    │   │   ├── gateway.py          # Single AIGateway interface + provider adapters
    │   │   ├── schemas.py          # Shared structured output base schemas
    │   │   ├── guardrails.py       # Input limits, PII/injection filters, ClaimCheck
    │   │   └── prompts/            # Versioned prompt templates
    │   ├── rag/                    # Chunking, SentenceTransformer embeddings, pgvector retriever
    │   ├── adapters/
    │   │   ├── documents/          # PyMuPDF parser, python-docx builder, LibreOffice PDF parity
    │   │   ├── voice/              # Silero VAD, STT, TTS, echo detector, audio storage
    │   │   ├── judge0/             # Judge0 REST client
    │   │   ├── github/             # GitHub API client
    │   │   └── jobs/               # Authorized job source adapters
    │   ├── modules/
    │   │   ├── auth/
    │   │   ├── profile/
    │   │   ├── resume/
    │   │   ├── ats/
    │   │   ├── jobs/
    │   │   ├── skills/
    │   │   ├── coding/
    │   │   ├── interview/
    │   │   ├── twin/
    │   │   ├── gamification/
    │   │   └── privacy/
    │   └── api/
    │       └── v1/                 # Thin FastAPI routers + WebSocket endpoints
    └── tests/
        ├── conftest.py             # Fake AIGateway, Fake Judge0, test DB fixtures
        ├── unit/
        ├── integration/
        └── eval/                   # Deterministic AI schema & golden-set tests
```
