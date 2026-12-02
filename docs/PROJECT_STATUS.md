# Project Status — CareerPilot AI

> **Last Updated:** 2026-12-02  
> **Current Phase:** Phase 5F — Timed Mock Coding Assessments, Adaptive Recommender & Coding Analytics (In Progress on `feature/phase-5-coding-interview-prep` · **5A–5E Complete**)  
> **Status:** 🟢 Phase 1–4 Complete (`356332a`) · 🟢 **5A–5E Complete** (`63` original DSA problems / `315` test cases, Monaco Playground, AI Mentor/Debugger/Generator, isolated `:memory:` SQLite SQL Sandbox across `12` challenges, `11`-algorithm Visualizer & `13` Campus Placement Tracks verified) · Building **5F Mock Assessments & Analytics**

---

## 1. Phase Progress Tracker

| Phase | Milestone | Status | Verification Gate | Target Artifacts / Modules |
|---|---|---|---|---|
| **Phase 0** | Requirements, Reference Audit, Architecture & Docs | 🟢 **Complete** | All 17 deliverables written in `/docs`, `README.md`, `AGENTS.md` | `README.md`, `AGENTS.md`, `docs/*.md` |
| **Phase 1** | Foundation Monorepo, Auth, DB Migrations, Theme & Shell | 🟢 **Complete** | `2f9855c` (`phase-1-foundation-complete`) verified end-to-end | `backend/`, `frontend/`, `docker-compose.yml` |
| **Phase 2A** | Master Profile Extensions & DB Migrations | 🟢 **Complete** | `a3a9faa` (`phase-2a-master-profile-complete`) · Migration `0002` + tests | `profile/` extensions, `/profile` UI |
| **Phase 2B** | Resume Upload & Deterministic Parsing | 🟢 **Complete** | `b7f496e` (`phase-2b-resume-upload-complete`) · Migration `0003` + upload security & IDOR tests | `adapters/documents/`, `modules/resume/`, `/resumes/upload` |
| **Phase 2C** | Gemini AI Gateway | 🟢 **Complete** | Verified `gemini-3.5-flash-lite` & `gemini-3.8-flash` on official docs & live API key (`26` accessible models); `google-genai`, strict `ParsedResumeAI` schema, `404`/`403`/`429` + `503` reasoning->fast failover, consent enforcement & `verify_live_ai.py --require-key` PASSED | `ai/gateway.py`, `ai/schemas.py`, `ai/rate_limiter.py`, `/api/v1/ai/status` |
| **Phase 2D** | AI Resume Builder & 4 ATS Templates | 🟢 **Complete** | Migration `0004` on PostgreSQL, split-screen editor (all sections), 4 templates, autosave, undo/redo, version restore, truth-guarded AI (`12/12` backend tests, frontend lint/typecheck/tests pass) | `modules/resume/`, `/resumes` workspace |
| **Phase 2E** | PDF & DOCX Document Export | 🟢 **Complete** | Single-source `python-docx` + PyMuPDF Story selectable-text PDF across all 4 templates, multi-page flow, text-layer parity verification, IDOR checks (`14/14` tests pass) | `adapters/documents/exporter.py`, `/resumes/{id}/export` |
| **Phase 2F** | Hybrid ATS Resume Analyzer | 🟢 **Complete** | Migration `0005` on PostgreSQL, deterministic 10-category scoring + evidence citations + optional consent-gated Gemini review + safe apply & before/after compare (`16/16` backend tests pass) | `modules/ats/`, `/ats` workspace |
| **Phase 2G** | Phase 2 Integration, Browser E2E & Docs | 🟢 **Complete** | Full stack verified: `16/16` backend tests (`ruff`, `mypy`), `5/5` frontend tests (`tsc`, `eslint`, `next build` 20 routes), PostgreSQL `0005`, live browser E2E, docs updated | Release readiness |
| **Phase 3** | **3A–3G:** JD Decoder, Job Discovery, Hybrid Match, Workspace UI, Copilot & Tracker | 🟢 **Complete** | **3A–3G Verified:** `0008_phase3e_copilot`, live discovery (`Remotive`, `Arbeitnow`, `Greenhouse`, `Lever`), `pgvector` HNSW + `all-MiniLM-L6-v2`, Gemini JD Decoder & Copilot (6 formats + Truth Guard + PDF/DOCX), Kanban/Table Tracker + CSV safety, `31/31` backend pytest, `7/7` frontend vitest, `22/22` Next.js build routes, live browser E2E passed | `jobs/`, `applications/`, `copilot-studio.tsx` |
| **Phase 4** | GitHub Analyzer, Skill Gap & Learning Roadmap | 🟢 **Complete** | `ruff`, `mypy`, `37` backend tests (`test_github_analyzer.py`, `test_github_portfolio_review.py`, `test_skill_gaps.py`, `test_roadmap_engine.py`, `test_resources_projects.py`, `test_roadmap_adaptation.py`), `tsc`, `eslint`, `vitest` (`10` tests), `next build` (`23` routes), live GitHub + Gemini + pgvector (`verify_phase4_live.py`), and Playwright browser E2E passed | `/github`, `/skills`, `/roadmap`, `/api/v1/github/*`, `/skills/*`, `/roadmaps/*`, `/resources/*`, `/projects/*` |
| **Phase 5** | Coding Interview Prep + Judge0 Integration | 🟡 **In Progress** | **5A–5E Complete** (`0012_phase5a_coding`, `CodeExecutionGateway` w/ truthful worker blocker, `63` DSA problems / `315` tests across `21` topics, Monaco Playground, AI Mentor/Debugger/Generator, isolated `:memory:` SQLite SQL Sandbox w/ authorizer & timeout, `11`-algorithm Visualizer & `13` Campus Placement Tracks verified with `ruff`, `mypy`, `pytest`, `tsc`, `eslint`, `vitest`, `next build`); building **5F Assessments & Analytics** | `adapters/execution/`, `modules/coding/`, `/coding`, `/api/v1/coding/*` |
| **Phase 6** | AI Interview Prep, Real-Time Voice, Memory & Replay | ⚪ Pending | WS/WebRTC audio pipeline tests, VAD/echo guards, Replay UI | Modules 4, 5 + Memory, Adaptive, Multilingual, Company Prep, Replay |
| **Phase 7** | Career Twin, Assistant, Dashboard & Gamification | ⚪ Pending | Twin simulation math, Assistant RAG tools, Recharts & XP tests | Modules 9, 10 + Career Twin, Assistant |
| **Phase 8** | Security Hardening, E2E Suite, Observability & Deploy | ⚪ Pending | Playwright E2E, axe accessibility, `pip-audit`, deploy configs | Full platform release readiness |

---

## 2. Phase 1 Verification Record

- **Docker & Database:** `careerpilot-postgres` (`pgvector/pgvector:pg16`, `vector 0.8.7` extension enabled) and `careerpilot-redis` (`redis:7-alpine`, `PING -> PONG`) running healthy. Alembic migration `0001_phase1_foundation` applied cleanly (`upgrade -> downgrade -> upgrade`).
- **Backend (`backend/`):** `ruff check` (0 issues), `mypy --strict` (0 issues in 29 files), `pytest` (3/3 passed), live PostgreSQL API roundtrip (`register`, `profile`, IDOR `404`, `logout`) verified, `GET /api/v1/health` returns `{"status": "ok", "database": "connected"}`.
- **Frontend (`frontend/`):** `tsc --noEmit` (0 errors), `eslint src` (0 errors), `vitest run` (3/3 passed), `next build` (19/19 static routes built).
- **Browser E2E (`http://localhost:3000`):** Verified landing page, Dark/Light theme toggle, mobile (`375x812`) & desktop (`1280x800`) responsiveness, registration -> `/dashboard` -> `/profile` update & skill creation -> `/dashboard` live score update (`0% -> 24%`) -> `/resumes` & `/ats` Phase 2 placeholders -> `/settings` privacy consents -> sign out -> invalid password `401` error with `trace_id` -> valid sign in, with zero console errors.

---

## 3. Phase 2 Verification Record (2A–2G)

- **Database & Migrations:** PostgreSQL 16 (`pgvector`) & Redis 7 healthy; Alembic migrations `0002_phase2a_profile_ext` through `0005_phase2f_ats_reports (head)` applied cleanly (`upgrade -> downgrade -> upgrade`). Destructive migration checks were not re-run during live AI verification to preserve existing DB state.
- **Backend (`backend/`):** `ruff check` (0 issues), `mypy --strict` (0 issues across 50 source files), `pytest` (**20/20 passed**: auth, health, profiles, uploads & malware/IDOR guards, Gemini `AIGateway` missing-key/consent/quota/timeout/rate-limit tests, `test_ai_guardrails.py` invalid-model `404`, auth `403`, secret redaction, malformed-JSON retry failure & runtime Truth-Guard stripping across AI parse/summary/bullets/tailor, single-source DOCX/PDF export parity, and hybrid ATS analyzer + compare/apply).
- **Frontend (`frontend/`):** `tsc --noEmit` (0 errors), `eslint src` (0 errors), `vitest run` (**5/5 tests across 4 files**), `next build` (**20/20 routes built cleanly**).
- **Live Browser E2E (`http://localhost:3000`):** Verified landing theme/mobile -> `/register` -> `/profile` persistence -> `/resumes/upload` (invalid PDF `400` with `trace_id`, valid PDF parse, `503` missing-key alert on AI parse, import to profile) -> `/resumes/[id]` split editor across templates + PyMuPDF `100%` text-layer parity verification + PDF & DOCX export -> `/ats` compatibility score (`72/100`), 10 category sub-scores, matched/missing skills, citations, weak bullets, and transparent deterministic fallback banner with zero uncaught console or page errors.
- **Live Gemini API Verification (`PASSED`):**
  - Confirmed `GEMINI_API_KEY` loaded from `backend/.env` without exposure (`paid_services_active: false`); `GeminiProvider.list_generate_models()` enumerated `26` models including both configured free-tier models (`gemini-3.5-flash-lite`, `gemini-3.8-flash`). Official `ai.google.dev` documentation confirms Free Tier eligibility (`Free of charge` for Standard requests).
  - Resolved Gemini Developer API `additionalProperties` rejection during live testing by replacing open dicts with strict typed `ParsedResumeAI` sub-models, and added automatic fast-model failover (`gemini-3.8-flash` -> `gemini-3.5-flash-lite`) when Google's `3.8-flash` free pool returns transient `503 UNAVAILABLE` load spikes.
  - `backend/scripts/verify_live_ai.py --require-key` exited `0` (`live_api_status: "PASSED"`): verified consent block (`ForbiddenError`), synthetic AI resume parsing (`ai_resume_parse` 4 skills, 0 hallucinated), summary generation (`gemini-3.5-flash-lite`, 422 tokens), bullet improvement (`requires_metric_confirmation: true`), JD tailoring (flagged missing `Kubernetes`), hybrid AI ATS (`overall_score: 73`, `ai_status: "completed"`), `404` invalid-model guard, and 5 PII-safe token audit entries inside an isolated in-memory test DB.
  - **Live Browser E2E of AI Features (`http://localhost:3000`):** Verified synthetic `Casey Jordan` upload -> `AI Refine Parse` (`HTTP 200`, `ai_assisted`), split editor `Generate Summary` + approve, `Improve Bullets` + approve, `Tailor Resume to JD` (`Missing skills (not invented): Kubernetes`) + approve, `/settings` consent toggle OFF -> `/ats` deterministic `skipped_no_consent` (`80/100`, 0 quota spent), consent toggle ON -> `/ats` live `hybrid_ai` report (`83/100`, `10-Second Recruiter Scan (AI)`, `509` tokens) and Before & After comparison (`80 -> 83, +3`) with zero console errors.
  - **Observed Limitation:** `gemini-3.8-flash` experienced intermittent upstream `503 UNAVAILABLE` high-demand spikes during testing; `AIGateway` automatically failed over cleanly to `gemini-3.5-flash-lite`, which completed all 5 AI workflows in ~1.7–4.0s per request.

---

## 4. Phase 3 Verification Record (3A–3G)

- **Database & Migrations:** PostgreSQL 16 (`pgvector`) & Redis 7 healthy; Alembic migrations `0006_phase3a_jobs_jd`, `0007_phase3c_profile_pgvector` (HNSW `ix_job_postings_embedding_hnsw` index on `job_postings.embedding` + `profiles.embedding`), and `0008_phase3e_copilot` (`applications` & `copilot_documents` tables) applied cleanly on PostgreSQL without data loss.
- **Live Public Job Discovery (`discovery.py`):** Verified against real public unauthenticated feeds (`Remotive`, `Arbeitnow`, `Greenhouse` `stripe`/`databricks`, `Lever` `spotify`/`palantir` returning live job postings with `ProviderFetchStatus`, TTL caching, deduplication, and India/fresher prioritization; graceful degradation per provider when an endpoint is unavailable/times out; zero invented vacancies).
- **SSRF & Prompt Injection Hardening (`url_importer.py`):** Verified URL validation blocks loopback (`127.0.0.1`), private IPv4/IPv6 ranges, AWS/GCP/Azure metadata IPs (`169.254.169.254`), and unsafe HTTP redirects (`302` -> loopback) with HTTP `400`, while wrapping untrusted JD content in delimiters cleanly.
- **Embeddings & Live PostgreSQL `pgvector`:** Installed `sentence-transformers 6.3.0` (`CPU`) on `D:`; cached `all-MiniLM-L6-v2` (384-dim) in `backend/data/models/`; fixed `Vector384Type` PostgreSQL SQL comparator via explicit `cast(JobPosting.embedding, Vector(384)).cosine_distance(...)`; live verification (`verify_phase3_live.py`) confirmed SQL `<=>` ranking (`top_similarity=0.7473`) and explainable Hybrid Match (`81/100`) with explicit disclaimer.
- **Live Gemini AI (`verify_phase3_live.py`):** Confirmed live free-tier `gemini-3.5-flash-lite` JD Decoder (`hybrid_ai`, 386 tokens) and live Copilot `cover_letter` (`fallback_from_tier=reasoning -> gemini-3.5-flash-lite`, 676 tokens) with missing requirements (`REST APIs`, `Kubernetes`, `Terraform`) transparently surfaced rather than claimed.
- **AI Application Copilot & Smart Application Tracker:** Implemented all 6 Copilot document formats, consent gate, Truth-Guard numeric/skill detection, linear version history (`v1`, `v2`), DOCX & selectable-text PDF exports, Kanban + Table pipeline tracker across 8 stages with audit history, resume version linking, funnel analytics, and CSV formula-injection neutralization (`'=+-@`).
- **Live Browser E2E (`http://localhost:3000`):** Verified full user journey across `/register` -> `/dashboard` (`API Connected`) -> `/profile` -> `/jobs` (live Python discovery across 6 public sources -> SSRF `127.0.0.1:8000` URL block `400` -> manual JD decode -> `87/100` match + disclaimer -> live Gemini AI enrichment -> `Track in Pipeline`) -> `/copilot` (live Gemini `cover_letter` `v1` + Truth Guard + `v2` linear version + PDF & DOCX downloads) -> `/applications` (Kanban stage transition `Saved -> Interview`, `Interview Conversion 100%`, Table view, `careerpilot_applications.csv` export) + Light/Dark toggle & `390x844` mobile layout check with zero console or 5xx errors; synthetic E2E test account cleaned up from DB afterward.

---

## 5. Phase 4 Verification Record (4A–4G)

- **Database & Migrations:** PostgreSQL 16 (`pgvector`) & Redis 7 healthy; Alembic migrations `0009_phase4a_github` (`github_connections`, `github_repositories`, `portfolio_reports`), `0010_phase4c_skills` (`skill_taxonomy_nodes` w/ HNSW `Vector(384)` index, `skill_gap_reports`, `skill_gap_items`), and `0011_phase4d_roadmap` (`learning_roadmaps`, `roadmap_versions`, `roadmap_milestones`, `learning_tasks`, `learning_resources`, `resource_bookmarks`, `project_recommendations`, `learning_progress_events`) applied cleanly at `0011_phase4d_roadmap (head)`.
- **Backend (`backend/`):** `ruff check .` (0 errors), `mypy --config-file pyproject.toml app` (0 issues across 100 source files), full `pytest -v` (**37/37 passed** cleanly offline/mocked across Phases 1–4 including IDOR isolation, private-repo blocks, secret/PAT scrubbing, consent gating, prerequisite DAG ordering `linux < docker < kubernetes`, time-budget fitting, SSRF-safe curated links, and user-approved adaptive roadmap versioning + Markdown export).
- **Frontend (`frontend/`):** `tsc --noEmit` (0 errors), `eslint src` (0 errors, 0 warnings), `vitest run` (**10/10 tests across 6 files** including navigation/theme toggle + Phase 4 client modules), `next build` (**23/23 routes compiled cleanly**).
- **Controlled Live Verification (`backend/scripts/verify_phase4_live.py`):**
  - Ran inside a rolled-back PostgreSQL transaction with HuggingFace cache on `D:\careerpilot-ai\backend\data\models`.
  - Verified local `SentenceTransformer("all-MiniLM-L6-v2")` 384-dim embeddings + PostgreSQL `pgvector` `<=>` query (`cosine_similarity = 1.0`).
  - Verified public GitHub REST inspection (`octocat/Hello-World`, 1 repo inspected cleanly) and 3 free-tier `gemini-3.5-flash-lite` AI calls (`github_portfolio_review` 695 tokens, `skill_gap_insights` 610 tokens, `roadmap_refine` 302 tokens; `paid_services_active: false`).
- **Live Browser E2E (`http://localhost:3000`):**
  - Verified full synthetic user flow (`Taylor Synthetic`, cleaned up from DB afterward) across `/register` -> `/settings` -> `/profile` -> `/jobs` (live immediate refresh after creating jobs) -> `/github` (public `octocat/Hello-World` analysis, AI Portfolio Reviewer `16/100` + explicit non-employer disclaimer, explicit-approval single-repo import into Master Profile) -> `/skills` (`23/100`, formula transparency, unclipped Recharts Radar & Tier 1–3 Skill Tree) -> `/roadmap` (30d `v1` plan, completing task, `Check Adaptive Updates` + explicit approval `v2` preserving completed tasks, `.md` export, saving free resources, generating original project brief + attaching milestones, `Progress & Versions` activity log) -> Dark/Light mode switching (via deterministic React `ThemeProvider`) & `390x844` mobile layout with **0 console errors** and **0 authenticated `>= 400` / `5xx` errors**.

---

## 6. Architectural Decision Log (ADR)

| ID | Date | Decision | Rationale |
|---|---|---|---|
| **ADR-001** | 2026-12-01 | **Modular Monolith over Microservices** | Keeps deployment, transactions, and type contracts simple while isolating domain modules cleanly inside `backend/app/modules/`. |
| **ADR-002** | 2026-12-01 | **FastAPI + Next.js App Router Split** | Combines Python's AI/PDF/NLP ecosystem with Next.js/React/shadcn-style SaaS UX. |
| **ADR-003** | 2026-12-01 | **PostgreSQL 16 + pgvector + Redis 7** | Single relational + vector database avoids syncing a separate vector DB; Redis handles async jobs, rate limits, and real-time interview session state. |
| **ADR-004** | 2026-12-01 | **Single `AIGateway` Abstraction (Gemini Default)** | Prevents SDK lock-in; enables two-tier model routing and future OpenAI/Anthropic/Ollama swap without touching domain logic. |
| **ADR-005** | 2026-12-01 | **Truth-First Evidence Guard (`ClaimCheck`)** | Protects candidate integrity: AI never fabricates skills, employers, metrics, or job openings; gaps are flagged explicitly. |
| **ADR-006** | 2026-12-01 | **Hybrid Deterministic + LLM ATS Scoring** | Deterministic rules provide instant, zero-cost, reproducible feedback; LLM adds semantic nuance when enabled. |
| **ADR-007** | 2026-12-01 | **Modular Voice Pipeline First + Live API Adapter** | `VAD -> STT -> Adaptive Engine -> LLM -> TTS` guarantees transcript fidelity, adaptive difficulty injection, and multi-provider portability. |
| **ADR-008** | 2026-12-01 | **Clean-Room Original Implementation** | Respects `All Rights Reserved` (`ai-interviewer`) and `AGPL-3.0` (`dossier`, `oasis-platform`) licenses; zero external source code copied. |
| **ADR-009** | 2026-12-01 | **Portable SQLAlchemy Column Types (`JSONType`, `StringListType`)** | Maps to native `JSONB`/`TEXT[]` on PostgreSQL and `JSON` on SQLite so fast offline tests run without weakening PostgreSQL production schema. |
| **ADR-010** | 2026-12-02 | **Explicit-Approval Evidence Import & Non-Silent Roadmap Adaptation** | AI/GitHub project & skill detections and adaptive schedule refreshes surface as explicit preview diffs requiring candidate approval (`approved=true`) before mutating Master Profiles or active study roadmaps. |
| **ADR-011** | 2026-12-02 | **Deterministic React Context `ThemeProvider`** | Replaces third-party `<script>`-injecting theme wrappers with a zero-hydration-mismatch React 19 `ThemeContext` + `localStorage` + `html.classList` state so Dark/Light switching is synchronous and deterministic across App Router navigations. |
