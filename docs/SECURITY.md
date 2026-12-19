# Security, Privacy & Testing Strategy — CareerPilot AI

---

## 1. Security & Threat Model

| Threat Vector | Mitigation in CareerPilot AI |
|---|---|
| **IDOR (Broken Object-Level Authorization)** | Every repository query for user-owned data (`profiles`, `resumes`, `ats_reports`, `applications`, `interviews`, `memories`, `submissions`) requires `user_id == current_user.id` in the SQL `WHERE` clause. Zero trust in client-supplied IDs alone. |
| **Authentication & Session Hijacking** | Passwords hashed with `Argon2id`. Short-lived JWT access tokens (15 min) + `HttpOnly; Secure; SameSite=Lax` rotated refresh tokens stored as SHA-256 hashes in `refresh_tokens`. |
| **Prompt Injection (Resumes / JDs / GitHub READMEs)** | Untrusted text wrapped in strict delimiters, character-capped before AI calls, scanned for injection patterns, and validated strictly against Pydantic output schemas. |
| **Cross-User AI Context Bleed** | Zero shared/global LLM chat sessions. Every `AIGateway` call is stateless and built solely from the authenticated user's request context. |
| **Untrusted Code Execution (Module 8)** | Candidate code is never `eval`/`exec`-ed in FastAPI. `CodeExecutionGateway` fails closed (`HTTP 503`) unless `CODE_EXECUTION_ENABLED=true` connects to a cgroup-v1 Linux/microVM Judge0 worker, enforces size/time/memory/rate bounds, strips hidden tests (`is_hidden=True`) and reference solutions from learner APIs, and runs SQL Practice exclusively in per-request read-only `:memory:` SQLite 3.50+ with `set_authorizer` (`SELECT`/`WITH` allowlist blocking DDL/DML/`ATTACH`/`PRAGMA`/`sqlite_master`) and `set_progress_handler` step timeout. Detailed threat matrix in `docs/SANDBOX_THREAT_MODEL.md`. |
| **PII Leakage in Logs & Telemetry** | Structured JSON logs (`structlog`) record `trace_id`, hashed/UUID `user_id`, route, latency, and token usage—**never** resume text, cover letters, passwords, API keys, or transcripts. |
| **Secret Exposure** | API keys stored solely in server environment variables (or encrypted with envelope AES-GCM if user-supplied BYOK is enabled later), never sent to Next.js client bundles. |
| **Abuse & Cost Runaway** | Redis sliding-window rate limits per user/IP on AI, PDF export, GitHub sync, and Judge0 endpoints. |
| **Public GitHub & Curated Resource Safety** | Private GitHub repos refused (`403`), zero execution/pip/npm install of inspected repos, `gh[pousr]_`/`github_pat_` token redaction, explicit-approval profile import, and SSRF validation (`validate_safe_public_url`) across imported resource/job links. |

---

## 2. Explicit Privacy Controls (Resumes & Voice Recordings)

1. **Voice Audio Recording is OFF by Default:**
   - Transcripts are stored only as part of an interview session the user starts.
   - Raw audio recording (`session_user.wav` / `session_agent.wav`) requires explicit opt-in consent (`consent_records.voice_audio_recording = true` and per-session toggle).
2. **Encryption & Isolation:**
   - Uploaded resumes, generated exports, and opt-in audio files are stored in private, non-public object storage (`S3/R2` SSE or encrypted local Docker volume) accessed only via short-lived authenticated backend streaming endpoints (`Cache-Control: no-store`).
3. **Granular Deletion & Memory Control:**
   - Users can delete individual resumes, purge audio from an Interview Replay while keeping the text report, edit/delete individual **AI Interview Memory** records, or run **Delete Account** for full cascading removal across PostgreSQL, `pgvector` embeddings, Redis, and object storage.
4. **Full Data Portability:**
   - `POST /api/v1/privacy/export` compiles a downloadable ZIP containing profile JSON, resumes, applications, interview transcripts, and memories.

---

## 3. Testing Strategy

### 3.1 Testing Pyramid & Offline CI Rule
**No live paid LLM or Judge0 network calls in unit/integration CI.** All tests inject deterministic `FakeAIGateway` and `FakeJudge0Client` via FastAPI dependency overrides / `RunContext`.

| Layer | Tools | Scope & Coverage Targets |
|---|---|---|
| **Backend Unit Tests** | `pytest`, `pytest-asyncio`, `pytest-cov` | Deterministic ATS rules, truth-guard span checks, adaptive difficulty state machine, VAD energy/echo filters, XP/streak math, repository `user_id` isolation (`>= 80%` core coverage). |
| **Backend Integration Tests** | `pytest`, `httpx.AsyncClient`, PostgreSQL (`pgvector`) + Redis test containers | Full FastAPI route contracts, Alembic up/down migrations, IDOR negative tests (User A cannot read/patch User B's resources → `404`/`403`), hybrid RAG SQL queries. |
| **Document Parity Tests** | `pytest`, `PyMuPDF`, `python-docx` | Verify DOCX → PDF generation produces valid non-empty text layers, static fonts (no Type 3 glyph regressions), and matching extracted content. |
| **AI Schema & Eval Tests** | `pytest` (golden fixture suite) | Validate prompt templates + Pydantic JSON recovery against malformed/adversarial LLM outputs and prompt-injection payloads. |
| **Frontend Unit & Component** | `Vitest`, React Testing Library | Stores, constrained rich-text serializer, ATS diff UI, coding IDE state, theme toggle, voice fallback state machine. |
| **End-to-End & Accessibility** | `Playwright`, `@axe-core/playwright` | Critical user journeys (Register → Profile → Resume/ATS → Job Match → Coding Run → Text/Mock Voice Interview → Dashboard) + WCAG AA contrast & keyboard checks. |
| **Static Analysis & Supply Chain** | `ruff`, `mypy --strict`, `tsc --noEmit`, `eslint`, `pip-audit`, `npm audit` | Enforced on every phase milestone before creating a Git checkpoint. |
| **Voice, Audio & Rubric Isolation (Phase 6)** | Opt-out consents, WebM/OGG/WAV/MP4/MP3 magic bytes, UUID paths, `<untrusted_answer>` prompt caps & assessment rubric redaction | Enforced cleanly across REST & JWT-authenticated WebSocket transport. See [AUDIO_PRIVACY_AND_RETENTION.md](AUDIO_PRIVACY_AND_RETENTION.md). |
