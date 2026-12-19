# AGENTS.md — Persistent Rules for Antigravity Sessions

> **Scope:** Binding engineering, architectural, security, and workflow rules for all AI coding sessions on **CareerPilot AI**.

---

## 1. Project Identity & Core Principles

- **Product:** CareerPilot AI — *Your AI-powered career readiness companion.*
- **Architecture Style:** Modular Monolith (`frontend/` Next.js + `backend/` FastAPI + PostgreSQL/pgvector + Redis). Avoid premature microservices.
- **Core Integrity Rules (Non-Negotiable):**
  - **No fake UI buttons:** Every visible control must trigger a real implemented workflow or be explicitly gated/hidden until its phase is built.
  - **No hardcoded AI outputs:** Never stub production endpoints with fake static AI JSON. Use real provider calls at runtime and explicit mock/fake providers *only* inside test suites.
  - **No invented job openings:** Job listings must come from user-supplied postings, verified authorized APIs, or explicit fixture seeds clearly labeled as demo fixtures in dev.
  - **No invented candidate qualifications:** Resume tailoring, ATS rewrites, and application copilots must strictly cite facts present in the candidate's verified profile/evidence store (`ClaimCheck` / Truth Guard). Gaps must be surfaced, never fabricated.

---

## 2. Repository & Workspace Discipline

1. **Inspect before editing:** Always read target files and check `docs/PROJECT_STATUS.md` before creating or modifying code. Never overwrite working code without inspecting it first.
2. **Phase-by-phase execution:** Implement strictly according to `docs/DEVELOPMENT_ROADMAP.md`. Never scaffold or generate all 10 modules in one pass.
3. **Keep the app runnable:** Every phase must leave `frontend` and `backend` runnable with passing typechecks, lint, and tests.
4. **Git checkpoints:** Create a clean, descriptive Git commit after each verified milestone (after running tests and asking before any destructive git operation).
5. **Explain commands first:** Before asking the user to run a terminal command (especially installs, migrations, or Docker commands), explain what it does and why.
6. **Ask before destructive or paid actions:** Ask explicit user confirmation before deleting data/files, resetting databases, or connecting/spending on paid external APIs.
7. **Maintain living docs:** Update `docs/PROJECT_STATUS.md` at the end of every milestone and update `docs/API_PLAN.md` / `docs/DATABASE.md` whenever endpoints or schemas change.

---

## 3. Technology & Architectural Boundaries

### Frontend (`frontend/`)
- **Stack:** Next.js (App Router), React, TypeScript (strict), Tailwind CSS, shadcn/ui, Lucide icons, Recharts, Monaco Editor.
- **Design System:** Dark-first premium SaaS aesthetic (inspired by Linear, Notion, Vercel) with full Light Mode support, violet (`#7C3AED`) and electric blue (`#3B82F6`) accents, crisp typography, responsive layout.
- **API Access:** Communicate with FastAPI exclusively through typed API client wrappers (`src/lib/api/`), propagating an `x-trace-id` header per request.

### Backend (`backend/`)
- **Stack:** Python 3.12+, FastAPI, SQLAlchemy 2.0 (async), Pydantic v2, Alembic, PostgreSQL 16 (`pgvector`), Redis 7.
- **Layering Rule (Dependencies Point Inward):**
  - `schemas/` (Pydantic DTOs) & `core/config.py` → depend on nothing internal.
  - `models/` (SQLAlchemy ORM) → depends on `core/db.py`.
  - `repositories/` → depends on `models/`, `schemas/`. Every user-owned query **must** filter by `user_id` (zero IDOR).
  - `services/` & `ai/` → depends on `repositories/`, `schemas/`, `ai/gateway.py`. Never import FastAPI `Request`/`Response` into services.
  - `api/v1/` (routers) → depends on `services/`, `schemas/`, `core/security.py`. Thin controllers only.
- **No cross-user shared AI state:** Every AI call must be stateless per request, explicitly scoped to the authenticated user's context. Never keep module-level chat histories.

### AI & Document & Voice Boundaries
- **Single AI Boundary:** All LLM and embedding calls go through `backend/app/ai/gateway.py` (`AIGateway`). Business services never import `google-genai`, `openai`, or `anthropic` SDKs directly.
- **Structured Outputs:** All machine-consumed AI responses must validate against a Pydantic schema with deterministic JSON recovery and fallback handling.
- **Secrets:** All API keys live in `.env` / environment variables (never hardcoded, never committed, never sent to client logs).
- **Document Processing:** Use `PyMuPDF` (`fitz`) and `python-docx`. For PDF export, generate from a single authoritative source and verify text-layer extraction parity.
- **Voice Processing:** Support modular real-time voice (`VAD -> STT -> LLM -> TTS` over WebSocket/WebRTC) with automatic text fallback, energy-threshold gating, echo detection, and explicit opt-in consent for audio recording.

---

## 4. Security, Privacy & Licensing Rules

1. **IDOR Prevention:** Every endpoint fetching or mutating a user resource (`profile`, `resume`, `application`, `interview`, `coding_submission`, `roadmap`) must enforce `resource.user_id == current_user.id` at the repository layer.
2. **PII-Safe Logging:** Never log raw resume text, cover letters, passwords, JWTs, API keys, or raw transcripts in application logs. Log only `trace_id`, `user_id` (hashed/UUID), route, status, latency, and token counts.
3. **Prompt Injection Defense:** Treat uploaded resumes, scraped/pasted job descriptions, and GitHub READMEs as untrusted text. Wrap untrusted inputs in clear delimiters and validate outputs against strict schemas.
4. **Explicit Privacy Controls:** Users must be able to toggle voice audio recording, export all personal data, and permanently delete resumes, recordings, or their entire account.
5. **Reference Repo IP & License Compliance:**
   - All CareerPilot AI code must be **100% original implementation**.
   - Never copy or port code from `prasodium/ai-interviewer` (**All Rights Reserved**) or copyleft `AGPL-3.0` repositories (`AienTech/dossier`, `oasis-surveys/oasis-platform`). Use inspected repositories strictly for architectural inspiration and lessons learned.

---

## 5. Testing & Quality Gates

Before marking any phase complete:
- **Backend:** `ruff check`, `mypy`, `pytest` (all unit & integration tests must pass with fake/mocked `AIGateway` and `Judge0Client` — **no live paid LLM calls in CI**).
- **Frontend:** `tsc --noEmit`, `eslint`, `vitest run`, `next build` (must succeed cleanly).
- **Schema/API:** Alembic migrations apply cleanly up and down; OpenAPI schema validates without warnings.

---

## 6. Mandatory GitHub Synchronization Workflow

- Automatically commit verified implementation milestones and push completed checkpoints to the connected GitHub repository (`origin`: `https://github.com/thesenthil/careerpilot-ai.git`) on the active feature branch.
- Work on appropriate feature branches (`feature/...`) and maintain clean, descriptive commit messages and traceable history.
- Before every commit and push:
  1. Run relevant backend (`ruff check`, `mypy`, `pytest`) and frontend (`tsc --noEmit`, `eslint`, `vitest run`, `next build` where applicable) tests and confirm the app remains runnable.
  2. Update `docs/PROJECT_STATUS.md`, `docs/DEVELOPMENT_BACKLOG.md` (when applicable), and technical documentation cleanly.
  3. Review `git status` and `git diff --check`, and verify no `.env`, API keys, tokens, passwords, private user data, resumes, audio recordings, model weights, virtual environments, `node_modules`, or build caches are staged.
- After pushing, verify remote synchronization via `git rev-parse HEAD`, `git ls-remote --heads origin <branch>`, and `git status -sb`.
- Preserve existing user changes, never rewrite remote history, and **never** use `git push --force`, `git push --force-with-lease`, or destructive resets.
- **Never** automatically merge feature branches into `main` or `master` without explicit user approval.
- Apply this workflow permanently across Phase 6, Phase 7, Phase 8, feature additions, bug fixes, UI updates, documentation updates, security patches, performance work, and approved maintenance.
