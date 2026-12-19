# Development Roadmap, Deployment & Complexity Estimates — CareerPilot AI

---

## 1. Phase-by-Phase Development Roadmap

Each phase leaves the application **runnable, tested, and checkpointed in Git**, with `docs/PROJECT_STATUS.md` updated at completion.

| Phase | Scope & Modules Covered | Key Deliverables & Verification Gate |
|---|---|---|
| **Phase 0** *(Done)* | Architecture & Documentation | `README.md`, `AGENTS.md`, full `/docs/*.md` suite. **Gate:** User approval. |
| **Phase 1** *(Done)* | Foundation & Auth Shell | Monorepo init (`frontend/`, `backend/`), Docker Compose (`pgvector` + `Redis`), Alembic baseline, JWT/Argon2 auth, `x-trace-id` telemetry, Dark/Light Linear-style App Shell + Sidebar + Settings. **Gate:** Auth + `/health` tests, `next build`. |
| **Phase 2** *(Done)* | Profile, Resume Builder & ATS Analyzer *(Modules 1 & 2)* | Multi-profile CRUD, PDF/DOCX import (`PyMuPDF`/`python-docx`), split-pane resume editor + live paginated preview + single-source DOCX/PDF export, deterministic ATS engine + Gemini `ClaimCheck` + exact diff apply. **Gate:** IDOR tests, DOCX/PDF parity tests, ATS unit tests. |
| **Phase 3** *(Done)* | JD Decoder, Job Matching & Application Copilot *(Module 3 + Adv. 6, 7)* | Real job ingestion + optional authorized board connectors, `pgvector` hybrid job scoring, JD Decoder, Kanban Application Tracker, Truth-grounded Cover Letter/Outreach Copilot. **Gate:** Schema & deduplication tests, Kanban E2E. |
| **Phase 4** *(Done)* | GitHub Analyzer, Skill Gap & Learning Roadmap *(Modules 6, 7 + Adv. 4)* | Public GitHub Portfolio Analyzer & AI Reviewer + approved bullet import, evidence-weighted Skill Gap Matrix (`all-MiniLM-L6-v2` + `pgvector`), prerequisite-ordered Adaptive Learning Roadmap + curated free resources (NPTEL/SWAYAM) + original project briefs. **Gate:** GitHub/Gap/Roadmap tests + live E2E. |
| **Phase 5** *(Done)* | Coding Interview Prep *(Module 8)* | 63 original DSA problems across 21 topics (315 verified tests), 6-language Monaco Playground, truthful Judge0 `CodeExecutionGateway` (disabled on WSL2 cgroup v2 by design), consent-gated AI Mentor/Debugger/Generator, isolated `:memory:` SQLite SQL Sandbox, 11-algorithm Visualizer, 13 non-affiliated Placement Tracks, server-enforced Timed Assessments, Adaptive Recommender + Roadmap link & Analytics. **Gate:** Security/sandbox/judging/AI tests + live Gemini + browser E2E. |
| **Phase 6** | AI Interview Prep, Voice, Adaptive, Memory, Company & Replay *(Modules 4, 5 + Adv. 2, 3, 5, 8, 9)* | Company prep packs, multilingual prep, WebSocket voice pipeline (`Silero VAD -> STT -> Adaptive Engine -> TTS`) + instant text fallback, echo/energy guards, Interview Replay, AI Interview Memory extraction & management. **Gate:** Audio state machine tests, memory RAG tests, live text+voice smoke test. |
| **Phase 7** | Career Twin, Career Assistant, Analytics & Gamification *(Modules 9, 10 + Adv. 1, 10)* | Career Twin readiness computation & "What-If" simulator, tool-using RAG Career Assistant drawer, Recharts analytics dashboard, XP/streaks/quests/tiers. **Gate:** Twin math tests, Assistant tool-call tests, dashboard render tests. |
| **Phase 8** | Hardening, Full E2E & Production Deployment | Playwright E2E + `@axe-core` accessibility audit, privacy export/delete verification, `pip-audit`, Docker production profiles, deployment scripts & runbook. **Gate:** Full CI green + release tag. |

---

## 2. Deployment Architecture

### 2.1 Local Development (Docker Compose)
- `postgres`: `pgvector/pgvector:pg16` (persistent volume)
- `redis`: `redis:7-alpine`
- `backend`: FastAPI + Uvicorn (hot reload in dev)
- `worker`: ARQ background worker
- `frontend`: Next.js dev/production server
- `judge0` *(optional compose profile `--profile coding`)*: Self-hosted Judge0 CE + Redis/Postgres worker for zero-cost local code execution (requires Linux cgroups / Docker Desktop WSL2).

### 2.2 Production Topology
```text
Users (Browser / Mic)
   │
   ├──► Vercel (Next.js App Router, Static Assets, Edge CDN)
   │
   └──► Container Host (Railway / Fly.io / Render / Ubuntu VPS + Caddy HTTPS)
           ├── FastAPI API Container (REST + WSS Voice)
           ├── ARQ Background Worker Container
           ├── Managed PostgreSQL 16 + pgvector (Neon / Supabase / RDS)
           ├── Managed Redis 7 (Upstash / Redis Cloud)
           ├── Object Storage (Cloudflare R2 / AWS S3 — private encrypted resumes & opt-in audio)
           └── Judge0 CE (Dedicated sandboxed VM or Judge0 Cloud)
```

---

## 3. Complexity & External Service Requirements

### 3.1 Complexity Assessment
| Workstream | Complexity | Key Technical Risk & Mitigation |
|---|---|---|
| **Auth, Multi-Profile, Dashboard, Gamification** | **Low–Medium** | Standard SaaS CRUD + Recharts; mitigate IDOR with repository-level `user_id` scoping. |
| **Resume Builder & Single-Source PDF Export** | **Medium–High** | Live preview flash & ATS font parsing bugs; mitigate via ping-pong PDF buffer and static OFL font instances + parity checks. |
| **Hybrid ATS, JD Decoder, Twin, RAG Assistant** | **Medium** | LLM JSON drift & hallucinated candidate skills; mitigate via Pydantic schema recovery + `ClaimCheck` span matching. |
| **Coding Prep + Judge0** | **Medium** | Judge0 CE requires cgroup v1/v2 configuration on some hosts; support both local Docker profile and Judge0 API adapter. |
| **Real-Time Voice Interviewer + Replay** | **High** | Mic echo, silence hallucinations, turn-taking latency; mitigate via energy gate, playback mic-mute, echo filter, and seamless text fallback. |

### 3.2 External Services & Cost Control (User Approval Required Before Paid APIs)
| Service | Free / Local-First Option | Production / Paid Option | Required For |
|---|---|---|---|
| **LLM Inference** | Gemini API Free Tier / Local Ollama (`llama3.1`) | Gemini Pay-as-you-go / OpenAI / Anthropic | AI tailoring, ClaimCheck, Interviews, Assistant |
| **Embeddings** | Local `sentence-transformers` (`all-MiniLM-L6-v2`, CPU/free) | Gemini / OpenAI Embeddings | Job matching, RAG study notes, Interview Memory |
| **Speech-to-Text (STT)** | Local `faster-whisper` / browser fallback | Deepgram / OpenAI Whisper API / Gemini Live | Voice Interviewer (Module 5) |
| **Text-to-Speech (TTS)** | Local Kokoro/Piper TTS or browser `SpeechSynthesis` | ElevenLabs / Cartesia / OpenAI TTS | Voice Interviewer (Module 5) |
| **Code Execution** | Self-hosted Judge0 CE Docker container | Judge0 CE on RapidAPI | Coding Interview Prep (Module 8) |
| **GitHub Portfolio** | Public GitHub REST API (60 req/hr unauth, 5,000/hr free PAT) | GitHub OAuth App | GitHub Portfolio Analyzer |
| **Job Feeds** | Manual JD paste/import + dev fixture seeds | Adzuna / JSearch APIs (free tiers exist) | Job Matching (Module 3) |
| **AI Interviews & Real-Time Voice (Phase 6)** | Modular Web Speech STT + SpeechSynthesis TTS + JWT WS (`0013_phase6a_interviews`, 310 Qs, `en`/`hi`/`ta`) | Gemini Live `bidiGenerateContent` & local `faster-whisper`/`whisper.cpp` (`D:` storage once `C:` space is expanded) | Mock Interviews & Coaching (Phase 6 Complete) |
