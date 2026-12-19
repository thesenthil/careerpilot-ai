# CareerPilot AI — Extracted Architectural Ideas & Remaining Roadmap

> **Purpose:** Comprehensive distillation of every verified architectural pattern, product enhancement, and security/ops lesson extracted prior to removing the local reference archives, paired with concrete blueprints for the remaining CareerPilot AI modules (**Phase 6F–6G, Phase 7, Phase 8**).  
> **IP & Originality:** Every CareerPilot AI feature must remain 100% original implementation. Concept inspirations listed below do not permit copying source code from All-Rights-Reserved or AGPL-3.0 projects.

---

## 1. Extracted Engineering & Product Ideas (Distilled from Research)

### 1.1 Resume Builder, PDF Export & ATS Intelligence
1. **Static Weight Fonts for ATS Extraction Parity** *(from document-parsing research)*:
   - Avoid variable fonts in headless Chromium / Print-to-PDF routes because variable glyphs can serialize as Type-3 bitmap outlines unreadable by ATS parsers. Always instance explicit static weights (`400` / `700`) and run text-layer extraction parity verification after PDF generation.
2. **Ping-Pong Double-Buffered Live Preview**:
   - Render off-screen/next preview page and swap atomically instead of clearing on keystroke to avoid keystroke white-flash in live split-screen builders.
3. **Constrained Rich-Text Markup**:
   - Restrict resume prose editing to minimal ATS-safe Markdown (`- ` bullets and `**bold**` quantitative highlights) rather than arbitrary rich HTML so DOCX (`python-docx`) and PDF stay visually & structurally identical.
4. **Two-Tier AI Routing + List-Only Discount Scoring**:
   - Route extraction/JSON parsing/quick critiques to low-latency Flash-Lite models (`fast` tier) and deep writing critiques to Reasoning models (`reasoning` tier) with automatic fast-model failover.
   - In deterministic ATS scoring (`v3`), penalize keyword-stuffed uncontextualized lists vs skills demonstrated inside verified action bullets (`ClaimCheck` / Truth Guard).
5. **Resume Version A/B Tracking** *(future enhancement)*:
   - Compare response/interview conversion rates across `resume_versions` and templates for structurally similar job roles without relying on speculative predictions.

### 1.2 Backend Modular Architecture & Extensibility
1. **Inward-Pointing Layer DAG + Dependency Injection**:
   - Keep `schemas/` & `core/config.py` dependency-free -> `models/` -> `repositories/` (`user_id` strictly scoped on every query) -> `services/` & `ai/` -> thin `api/v1/` controllers.
   - Inject gateway protocols (`AIGateway`, `EmbeddingService`, `SpeechToTextGateway`, `TextToSpeechGateway`, `CodeExecutionGateway`) so CI unit tests run 100% deterministically offline with zero paid API calls.
2. **Additive Plugin/Connector Discovery**:
   - Currently job/speech providers live in-tree behind clean registries (`app/adapters/jobs/`, `app/adapters/speech/`). If external connector packages are introduced later, discover them via standard Python `entry_points` populating the exact same registry interface.

### 1.3 Real-Time Voice, Engagement Metrics & Adaptive Policies
1. **Modular Turn-Based Pipeline + Live Duplex Seam**:
   - Keep the modular `VAD / Mic Energy -> STT -> Adaptive Policy -> AIGateway -> TTS` flow decoupled behind `SpeechToTextGateway` and `TextToSpeechGateway` protocols. Browser Web Speech API + `SpeechSynthesis` + Text Fallback remain zero-install defaults; optional `faster-whisper` / `whisper.cpp` (for GPU or >32GB RAM hosts) or `Gemini Live` (`bidiGenerateContent` when available) plug in cleanly via those same interfaces.
2. **Shadow-Mode Adaptive Auditing**:
   - Log rule-based per-turn adaptive policy recommendations (`deepen`, `simplify`, `pivot_concept`, offer pause) to `InterviewSessionEvent` cleanly, verifying rule stability and non-gaming before enabling aggressive difficulty shifts in live mode.
3. **Speech Hygiene & Fairness Guardrails**:
   - Energy-threshold gating + TTS acoustic barge-in cancellation stop self-echo transcription loops.
   - Compute strictly objective transcript metrics (word count, duration-verified WPM when duration >= 1s, filler word counts, pause latency) — **never** infer personality, emotion, honesty, accent quality, or fake employability probabilities.
4. **Hybrid Exact-Tag + Semantic Study/Memory Recall**:
   - Pure vector cosine similarity on short queries (`"SQL"`, `"GIL"`) can drift toward generic notes. Always filter/boost exact normalized topic slugs first, then rank by `pgvector` HNSW `all-MiniLM-L6-v2` cosine similarity, while requiring `user_verified` controls and opt-in `interview_memory` consent (`OFF` by default).

### 1.4 Career Automation & Developer Integrations (Future v2 Enhancements)
1. **Email Reply Status Signal Detector (Opt-In Human-in-the-Loop)**:
   - Optional OAuth Gmail reader scanning interview invite / rejection keywords to **propose** `Application` stage updates (`Saved -> Screening -> Interview`) for explicit user approval — never mutating tracker statuses automatically without review.
2. **Historical Outcome Calibration**:
   - Optional user-scoped calibration weighting job match/readiness explanations using the candidate's own historical application feedback outcomes (kept clearly separated from deterministic skill scores and documented via explicit ADR).
3. **Local MCP Server Integration**:
   - Expose read-only candidate profile, active job postings, coding drills, and roadmap checklists as an optional authenticated MCP server so coding IDEs/AI assistants can assist while respecting strict Truth Guardrails.

### 1.5 Security, Privacy & Production Ops Blueprints
1. **Stateless Per-Request AI Prompts & Strict Delimiters**:
   - Never share module-level LLM chat objects across users/requests. Wrap all untrusted resumes, JDs, GitHub READMEs, and candidate answers in explicit `<untrusted_*>` delimiters backed by deterministic Python schema & score-cap guardrails.
2. **Isolated Audio & Sandbox Security**:
   - Audio recording stays **OFF** by default; uploaded clips require explicit session opt-in + consent, strict MIME/magic-byte verification, chunked byte-cap validation (`15 MB`), UUID-randomized paths, retention TTL metadata, and full cascade delete (`DELETE /api/v1/interviews/audio`).
   - Keep `CODE_EXECUTION_ENABLED=false` on host OS / WSL2 cgroup v2 environments; run untrusted code strictly inside an isolated Linux cgroup v1 Judge0/Firecracker/gVisor worker rather than host subprocesses or mounted Docker sockets.
3. **Self-Hosted Cloud Deployment Layout**:
   - Reverse proxy TLS via Caddy 2 (auto-HTTPS) -> stateless Next.js (`output: 'standalone'`) + multi-worker FastAPI containers -> managed or containerized PostgreSQL 16 (`pgvector`) + Redis 7 inside private bridge network, UFW firewall + fail2ban, structured JSON `x-trace-id` logs with PII scrubbing.

---

## 2. Remaining Implementation Plan for CareerPilot AI

### Remaining Phase 6 Tasks (Currently Built Through Phase 6E)
- **Already Completed on `feature/phase-6-ai-interview-voice`:**
  - **6A:** Migration `0013_phase6a_interviews` (`14` ORM tables), opt-out default privacy consents, `31` categories, `9` non-impersonating personas, `310` original quality-verified questions & hidden rubrics.
  - **6B:** `InterviewContextBuilder`, 18-format adaptive `InterviewEngine`, anti-gaming difficulty rules (verbosity alone never increases tier), pause/resume/idempotency recovery, `en`/`hi`/`ta` bilingual support, hidden live-assessment rubrics.
  - **6C:** Modular `SpeechToTextGateway` / `TextToSpeechGateway` protocols, JWT-authenticated WebSocket `VoiceSessionManager`, opt-in WebM audio storage + purge, `/voice-interview` Web Speech + `SpeechSynthesis` + `AnalyserNode` meter + seamless Text Fallback UI.
  - **6D:** Technical Studio (linked to Phase 5 Coding/SQL Sandbox), Truth-Guarded Behavioral STAR Coach, Interactive SVG System Design Studio, and 13 Company Prep Packs with verified public career URLs & non-affiliation disclaimers.
  - **6E:** Hybrid AI + deterministic answer evaluator (prompt-injection score caps), objective speech analytics, `pgvector` opt-in Interview Memory CRUD/purge, chronological Interview Replay & Markdown export (`backend` 100% green; `frontend` replay-memory tabs built & tested cleanly).
- **Remaining in Phase 6:**
  - **Phase 6F (Readiness Analytics & Cross-Module Links):**
    - Aggregated interview readiness breakdown separating Technical, Behavioral STAR, Communication, Topic Coverage, and Self-Reported Confidence (explicit documented formulas, zero employer-rating claims).
    - Post-interview personalized coaching recommendations linking missed concepts directly to Phase 5 Coding/SQL drills and Phase 4 Free Resources + explicit-approval **"Add to Roadmap"** (`RoadmapService.add_task`).
    - **"Prepare in Interview Studio"** launch button directly inside `/applications` Kanban/table rows passing `applicationId` + `jobId` + `role` cleanly.
  - **Phase 6G (Final Phase 6 Security, Live Verification & Docs):**
    - Dedicated `test_interview_security.py` suite, controlled live Gemini E2E script (`en`/`hi`/`ta`), live Playwright Browser E2E + Manual Physical Microphone Test Checklist, and dedicated architecture/privacy docs (`INTERVIEW_ENGINE_ARCHITECTURE.md`, `VOICE_INTERVIEW_ARCHITECTURE.md`, `INTERVIEW_EVALUATION_RUBRICS.md`, `AUDIO_PRIVACY_AND_RETENTION.md`).

### Phase 7 — Career Twin, Grounded Assistant & Verification-First Gamification (`/analytics`, `/quests`)
1. **Cross-Module Funnel & Readiness Analytics (`/analytics`):**
   - Combine ATS resume score trajectories, Coding topic readiness, Skill Gap coverage, Application pipeline conversion metrics, and Interview technical/communication trends into Recharts dashboards with CSV/JSON exports.
2. **Career Twin ("What-If" Simulation Engine):**
   - Transparent formula projecting how closing specific skill gaps, adding verified GitHub/portfolio projects, or improving coding/interview topic scores changes role alignment — explicitly labeled as educational planning projections, never hiring guarantees.
3. **AI Career Assistant (Stateful-Free Hybrid RAG Tool Runner):**
   - Persistent assistant drawer backed by `pgvector` + exact topic retrieval across candidate Profile, Resume, GitHub repos, Roadmap, and opt-in Interview Memory with strict Truth Guardrails and clickable evidence links.
4. **Verification-First Quests & XP (`/quests`):**
   - Deterministic XP rules tied strictly to verified completed actions (profile milestones, solved coding challenges, completed roadmap tasks, finished practice mocks) with supportive streak-freeze mechanics and zero punitive/shame copy.

### Phase 8 — Release Hardening, Observability, Accessibility & Cloud Deploy
1. **Automated Security & Dependency Auditing:** CI gates adding `pip-audit`, `npm audit --production`, secret scanning, and automated OWASP/IDOR regression checks.
2. **Accessibility & End-to-End Suite:** Automated Playwright E2E regression across Phases 1–7 plus `axe-core` WCAG 2.1 AA audits in Dark and Light themes (`>= 375px` mobile viewports).
3. **Production Observability & Deployment:** OpenTelemetry OTLP exporter (`x-trace-id` spans across FastAPI -> Postgres -> Gemini), production multi-stage Docker Compose + Caddy HTTPS config, encrypted cloud/object storage adapter for opt-in uploads/audio, and full GDPR-style JSON/ZIP export + cascading user deletion verification.
4. **Optional Deferred Upgrades (Hardware/API Dependent):**
   - Linux cgroup v1 / microVM worker host to enable live Judge0 execution (`CODE_EXECUTION_ENABLED=true`).
   - Upgraded server/GPU host to enable local `faster-whisper` / `whisper.cpp` STT or `Gemini Live` bidirectional WebSocket audio.
