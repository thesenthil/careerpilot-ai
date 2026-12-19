# GitHub Reference Repository Comparison

> **Inspection Method:** All 6 reference repositories were inspected offline during Phase 0 planning to extract architectural concepts and security lessons (distilled in `docs/FUTURE_IDEAS_AND_ROADMAP.md`); local reference `.zip` archives were subsequently removed to keep the project workspace clean.  
> **IP & Licensing Policy:** CareerPilot AI is a 100% original implementation. No source code is copied or merged from any reference repository—particularly **All Rights Reserved** and **AGPL-3.0** projects.

---

## 1. Executive Comparison Matrix

| Repository | License | Primary Stack | Core Focus | Maintenance / Maturity Signals | Reuse Policy for CareerPilot AI |
|---|---|---|---|---|---|
| **1. `AienTech/dossier`** (`dossier-main.zip`) | `AGPL-3.0-only` | Next.js 16, React 19, TypeScript, Prisma 7, PostgreSQL / SQLite, Playwright Chromium PDF, Ollama/OpenAI/Anthropic, Electron | Self-hosted single-user job search, multi-profile CV builder, job discovery, Gmail/Calendar sync, MCP server | Very rich (`1,256` files, v1.15.2, comprehensive Playwright E2E suite, active Docker/Desktop releases) | **Concepts only** (AGPL-3.0 copyleft; do not copy code) |
| **2. `Kiranism/cvtailor`** (`cvtailor-main.zip`) | `MIT` | Next.js 15, React 19, TypeScript, Hono/jstack, Clerk, Drizzle ORM, Neon Postgres, OpenRouter, `@react-pdf/renderer`, Tiptap | AI resume builder with live PDF preview, JD tailoring, ATS score + keyword gap report | Active (`259` files, `plans/001–040` audit & hardening backlog documented) | **Patterns & lessons only** (original code in CareerPilot AI) |
| **3. `ashnair10/AI-Resume-Analyzer` (TechCV)** (`AI-Resume-Analyzer-master.zip`) | `MIT` | Next.js 16, React 19, Tailwind v4, Motion, FastAPI, Pydantic, PyMuPDF, `python-docx`, LibreOffice Writer, Gemini (`google-genai`), OpenTelemetry | Evidence-first ATS analyzer & truth-aware resume builder with DOCX+PDF export parity | Well-structured (`59` files, clean Next.js + FastAPI split, OTel + `structlog`) | **Architectural inspiration** (FastAPI + Next.js + Truth Guard) |
| **4. `prasodium/ai-interviewer`** (`ai-interviewer-main.zip`) | **All Rights Reserved** | Electron, React 18, TypeScript, Vite, `better-sqlite3`, `pdf-parse`, OpenAI (`gpt-4o-mini`, Whisper, TTS, embeddings), Vitest | Desktop spoken mock interviewer with hands-free mic auto-stop and RAG study notes | Focused desktop app (`94` files, v1.1.1, unit-tested engine/echo/JSON recovery) | **Strict no-code-reuse** (All Rights Reserved; conceptual lessons only) |
| **5. `sougataphd/JOB_HUNT`** (`JOB_HUNT-main.zip`) | `MIT` | Python 3.11+, Pydantic v2, SQLAlchemy 2.0, Alembic, `pdfplumber`, `python-docx`, Jinja2, Typer CLI, Anthropic/OpenAI, Ruff/Mypy/Pytest | Local-first 11-agent CLI pipeline for CV analysis, matching, LaTeX tailoring, prep, and tracking | Very disciplined (`227` files, v0.1.0, ADRs, `>=80%` test coverage, `pip-audit`) | **Architectural inspiration** (layered Python core + `RunContext` DI) |
| **6. `oasis-surveys/oasis-platform`** (`oasis-platform-main.zip`) | `AGPL-3.0-only` | FastAPI, SQLAlchemy async (`asyncpg`), Alembic, PostgreSQL 16 + `pgvector`, Redis 7, Pipecat, LiteLLM, Deepgram/ElevenLabs/Gemini Live, React 18, Caddy 2 | Self-hosted real-time voice/text conversational interview platform with engagement & adaptive policy | Modern & production-minded (`188` files, Docker Compose, Silero VAD, `pgvector` RAG, CI) | **Concepts only** (AGPL-3.0 copyleft; do not copy code) |

---

## 2. Detailed Repository Analysis

### 2.1 `AienTech/dossier`
- **Architecture:** Next.js full-stack monolith backed by Prisma (supporting PostgreSQL or SQLite) and Playwright headless Chromium for PDF rendering. Includes an optional Electron shell and MCP connector.
- **Strengths & Useful Features:**
  - **Multi-profile evidence model:** Shared core identity (`ProfileField`) alongside specialized role profiles (`Profile` e.g., "Backend", "Frontend") with ordered sections, skills join tables (`ExperienceSkill`, `ProjectSkill`), certifications with verification URLs, and flexible `CustomSection` formats.
  - **Truthfulness principle:** *"Never invents experience"* — drafts only cite facts present in the profile and surface missing JD requirements explicitly as gaps.
  - **PDF parser safety:** Discovered and documented that variable fonts cause Chromium to emit Type 3 glyph outlines that break ATS text extraction; resolved by instancing static font weights (`400`–`700`) and script-specific font fallbacks (Arabic, Devanagari, CJK).
  - **Multi-source job aggregation:** Deduplicates postings across JSearch, Adzuna, FreeHire, and startup boards with rolling source request budgets.
- **Dependencies & Licensing:** `AGPL-3.0-only`. Heavy Next.js monolith with Playwright Chromium bundled (~1.7 GB Docker image).
- **Inspiration for CareerPilot AI:** Multi-profile schema design, strict non-fabrication rule, static font instancing for ATS-readable PDFs, and job-source deduplication + rate-budgeting.

### 2.2 `Kiranism/cvtailor`
- **Architecture:** Next.js 15 + Hono (`jstack`) + Drizzle ORM + Neon Postgres + Clerk Auth + OpenRouter AI + client/server `@react-pdf/renderer`.
- **Strengths & Useful Features:**
  - **Constrained rich-text subset:** Stores minimal Markdown (`- ` bullets and `**bold**` metrics) instead of arbitrary HTML, keeping ATS PDF rendering clean and preventing layout corruption.
  - **Two-tier AI routing:** Separates fast/cheap model tier (chat edits, keyword extraction, ATS scoring) from higher-capability writing tier (resume generation/critique).
  - **Ping-pong PDF preview buffer:** Prevents keystroke white-flash during live paginated preview updates.
- **Critical Production Pitfalls Documented in `plans/`:**
  - *IDOR vulnerability:* Early router endpoints omitted `user_id` ownership checks—caught and fixed in Plan 004.
  - *Shared AI session bleed:* Sharing a single module-level Gemini chat session across requests leaks PII between users—fixed in Plan 005 via stateless per-request calls.
  - *`@react-pdf` Standard-14 bold bug:* `fontWeight` alone fails in Standard-14 fonts unless explicit `Helvetica-Bold` family is used.
- **Dependencies & Licensing:** `MIT`. Tightly coupled to Clerk/Neon/OpenRouter; we will use FastAPI + PostgreSQL + our own `AIGateway` instead.

### 2.3 `ashnair10/AI-Resume-Analyzer` (TechCV)
- **Architecture:** Clean separation between Next.js/React/Tailwind v4/Motion frontend and FastAPI/Pydantic backend, connected via `x-trace-id` propagation and structured JSON logs (`structlog` + optional OpenTelemetry).
- **Strengths & Useful Features:**
  - **Evidence-first ATS scoring:** Separates deterministic lexical/structural/action-metric checks (works offline, zero AI cost) from optional Gemini semantic review (`ClaimCheck`, recruiter 10-second scan, exact-match rewrite diffs).
  - **Single-source DOCX + PDF parity:** Generates DOCX via `python-docx` and converts to PDF via LibreOffice Writer in isolated per-request temp profiles, outputting extraction parity checks (`checks.json`) so DOCX and PDF never diverge.
  - **AI Gateway & Guardrails:** Isolates all LLM calls behind `core/ai_gateway.py` with input character caps (20k resume / 14k JD) and lightweight PII/prompt-injection checks.
- **Dependencies & Licensing:** `MIT`. Very closely aligned with CareerPilot AI's `Next.js + FastAPI + PyMuPDF + python-docx + Gemini` stack.

### 2.4 `prasodium/ai-interviewer`
- **Architecture:** Electron desktop app with React renderer, typed IPC bridge, local SQLite (`better-sqlite3`), local `pdf-parse`, and OpenAI API (`gpt-4o-mini`, Whisper, TTS, `text-embedding-3-small`).
- **Strengths & Useful Features:**
  - **Voice safeguards:** Measures speech-volume energy before sending audio to Whisper (eliminates Whisper silence hallucinations like *"Thank you for watching!"*) and runs acoustic echo detection comparing transcribed text against the AI's spoken question.
  - **Hands-free turn-taking:** Automatic silence detection stops recording without push-to-talk friction, while keeping typing as an instant fallback.
  - **Hybrid RAG for study notes:** Discovered that pure semantic search on short weak-topic queries (e.g., `"Kafka"`) drifts toward generic notes; fixed by prioritizing exact topic tag matches first, then ranking via embedding similarity, and displaying verbatim source notes alongside AI synthesis.
- **Dependencies & Licensing:** **All Rights Reserved** (proprietary copyright). **Zero code may be copied.** We adopt only the conceptual safeguards (energy gate, echo check, hybrid exact+semantic RAG).

### 2.5 `sougataphd/JOB_HUNT`
- **Architecture:** Pure Python layered architecture (`schemas/` → `storage/` & `documents/` & `llm/` → `agents/` → `orchestration/` → `cli/`).
- **Strengths & Useful Features:**
  - **`Agent.run(input, ctx)` with `RunContext` DI:** Every agent is decoupled from the CLI and receives settings, DB repositories, and `LLMProvider` through `RunContext`, enabling 100% deterministic unit tests using a fake LLM provider with zero network calls.
  - **Acyclic dependency discipline:** All dependencies point inward toward `schemas/` (Pydantic models) and `config/`.
  - **Engineering governance:** Built-in ADR log, `ruff`, strict `mypy`, `>=80%` pytest coverage gate, and `pip-audit` security checks.
- **Dependencies & Licensing:** `MIT`. Strongly informs CareerPilot AI's backend package structure, testability, and `RunContext` service pattern.

### 2.6 `oasis-surveys/oasis-platform`
- **Architecture:** 5-container Docker Compose stack (Caddy 2, React frontend, FastAPI backend with Pipecat + LiteLLM, PostgreSQL 16 + `pgvector`, Redis 7).
- **Strengths & Useful Features:**
  - **Dual voice pipeline options:** Supports both modular `VAD (Silero) -> STT -> LLM -> TTS` (full turn-level control, adaptive policy injection, lower lock-in) and direct `Voice-to-Voice` (`Gemini Live` / `OpenAI Realtime`) for ultra-low latency.
  - **Semi-structured interview backbone:** Combines structured question guides with dynamic follow-up probing and transition logic.
  - **Engagement & adaptive behavior engine:** Computes per-turn signals (word count, hedging markers, response latency, voiced energy) and feeds a rule-based adaptive policy (with shadow-mode auditing).
  - **Explicit audio privacy architecture:** Recording is **off by default**, requires explicit toggle, stores dual mono WAVs + `manifest.json` with sanitized paths (`local` or `S3`), and keeps PostgreSQL transcripts decoupled from raw audio toggles.
- **Dependencies & Licensing:** `AGPL-3.0-only`. **No code reused**; provides proven architectural blueprints for CareerPilot AI's Real-Time Voice Interviewer, Adaptive Difficulty, and Audio Privacy controls.

---

## 3. Synthesis: What CareerPilot AI Adopts

| Capability | Architectural Decision for CareerPilot AI | Inspired By |
|---|---|---|
| **Core Backend Topology** | FastAPI modular monolith; inward-pointing dependency DAG; `RunContext` / DI for offline testing | `JOB_HUNT`, `AI-Resume-Analyzer` |
| **Multi-Profile & Evidence Store** | Shared user identity + multiple role-targeted profiles + verified evidence/skills graph | `dossier`, `AI-Resume-Analyzer` |
| **Truth-First Resume & Copilot** | Deterministic evidence checks + AI `ClaimCheck`; constrained `**bold**`/`- ` editing; single-source DOCX/PDF parity with static ATS-safe fonts | `AI-Resume-Analyzer`, `cvtailor`, `dossier` |
| **AI Provider Abstraction** | Single `AIGateway` interface supporting Gemini (default), OpenAI, Anthropic, and Ollama/compatible endpoints; stateless per-request calls; two-tier routing | `AI-Resume-Analyzer`, `cvtailor`, `oasis-platform` |
| **Real-Time Voice & Adaptive Engine** | Modular WebSocket/WebRTC pipeline (`Silero VAD -> STT -> Engagement/Difficulty Engine -> LLM -> TTS`) + optional Gemini Live adapter; energy gate + echo check + text fallback | `oasis-platform`, `ai-interviewer` |
| **RAG & Interview Memory** | PostgreSQL + `pgvector` HNSW + hybrid exact-topic + semantic retrieval for study notes, Career Assistant, and longitudinal Interview Memory | `oasis-platform`, `ai-interviewer` |
| **Security & Privacy** | Mandatory `user_id` repository scoping (anti-IDOR), `x-trace-id` PII-free logging, opt-in voice recording, full export/delete | `cvtailor` (audit plans), `AI-Resume-Analyzer`, `oasis-platform` |
