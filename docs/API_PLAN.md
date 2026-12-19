# Backend API Endpoint Plan — CareerPilot AI

> **Base URL:** `/api/v1` (REST JSON) and `/ws/v1` (WebSockets)  
> **Authentication:** `Authorization: Bearer <access_jwt>` + HttpOnly `refresh_token` cookie.  
> **Tracing:** Every request accepts/generates `x-trace-id` header, echoed in response headers and structured logs.  
> **Error Format:** `RFC 7807` Problem Details (`type`, `title`, `status`, `detail`, `trace_id`, `errors[]`).  
> **Pagination:** Cursor or `?page=1&page_size=20` envelope `{ items, total, page, page_size }`.

---

## 1. System, Auth & Privacy Endpoints

| Method | Path | Purpose | Auth |
|---|---|---|---|
| `GET` | `/health` | Liveness + DB/Redis readiness probe | Public |
| `POST` | `/auth/register` | Create account, initialize CareerTwin & GamificationProfile | Public |
| `POST` | `/auth/login` | Issue JWT access token + HttpOnly refresh cookie | Public |
| `POST` | `/auth/refresh` | Rotate refresh token | Cookie |
| `POST` | `/auth/logout` | Revoke refresh token | User |
| `GET` | `/users/me` | Get current user settings, language, theme, consents | User |
| `PATCH` | `/users/me` | Update persona, preferred language, theme, AI provider pref | User |
| `GET` | `/privacy/consents` | View explicit consent states (`voice_audio_recording`, etc.) | User |
| `PUT` | `/privacy/consents` | Grant or revoke consent flags | User |
| `POST` | `/privacy/export` | Trigger async full user data ZIP export (JSON + resumes) | User |
| `DELETE` | `/privacy/account` | Permanent cascading deletion of user, files, vectors, and audio | User |

---

## 2. Profile & GitHub Portfolio Analyzer

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/profiles` | List user's role profiles |
| `POST` | `/profiles` | Create a new role profile (e.g., *Backend SWE*) |
| `GET` / `PATCH` / `DELETE` | `/profiles/{profile_id}` | Read, update, or delete profile (`user_id` scoped) |
| `POST` | `/profiles/{profile_id}/import-resume` | Upload PDF/DOCX (`PyMuPDF`/`python-docx`) → return structured preview draft |
| `POST` | `/profiles/{profile_id}/experiences` | CRUD endpoints (`/experiences/{id}`, `/projects`, `/educations`, `/certifications`, `/skills`) |
| `POST` | `/github/analyze` | Enqueue/run GitHub public portfolio analysis for username |
| `GET` | `/github/analyses/{analysis_id}` | Retrieve analyzed repo signals & suggested verified project bullets |
| `POST` | `/github/analyses/{analysis_id}/accept-bullets` | Explicitly approve and import verified project bullets into profile |

---

## 3. AI Resume Builder, Uploads & ATS Resume Analyzer

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/ai/status` | Report active AI provider, configured flag, and fast/reasoning model names |
| `POST` / `GET` | `/uploads` | Upload PDF/DOCX resume with validation/sanitization or list upload history |
| `GET` / `PATCH` / `DELETE` | `/uploads/{upload_id}` | Inspect/edit parsed draft, run optional AI extraction (`/ai-parse`), merge (`/apply-to-profile`), or securely delete |
| `GET` / `POST` | `/resumes` | List user's resumes or create (`blank`, `profile`, `upload`) across 4 ATS templates |
| `GET` / `PATCH` / `DELETE` | `/resumes/{resume_id}` | Read, autosave content/template/section order, duplicate (`/duplicate`), or delete |
| `POST` | `/resumes/{resume_id}/ai/summary` · `ai/improve-bullets` · `ai/tailor` | Grounded AI proposals returned cleanly for explicit user approval (never auto-applied) |
| `POST` / `GET` | `/resumes/{resume_id}/versions` | Save/list immutable snapshots and restore (`/versions/{version_id}/restore`) |
| `POST` | `/resumes/{resume_id}/export` | Single-source DOCX (`python-docx`) or selectable-text PDF (`PyMuPDF Story`) download (`?format=pdf\|docx`) |
| `GET` | `/resumes/{resume_id}/export-checks` | Automated DOCX-vs-PDF selectable text-layer parity verification |
| `POST` | `/ats/analyze` · `/ats/analyze-upload` | Hybrid deterministic 10-category + optional consent-gated Gemini ATS compatibility report |
| `GET` / `DELETE` | `/ats/reports` · `/ats/reports/{report_id}` | List history, inspect detailed evidence citations/weak bullets/actions, or delete |
| `GET` | `/ats/compare` | Side-by-side before/after score deltas & newly matched skills (`?before_id=...&after_id=...`) |
| `POST` | `/ats/reports/{report_id}/apply` | Apply truth-safe ATS suggestions onto resume snapshot + optional automatic re-score |

---

## 4. Job Matching, JD Decoder & Application Copilot

| Method | Path | Purpose |
|---|---|---|
| `GET` / `POST` | `/jobs` | List saved/ingested jobs or manually ingest a real job posting |
| `POST` | `/jobs/search` | Query authorized job connectors (if configured) with deduplication & rate budget |
| `GET` / `DELETE` | `/jobs/{job_id}` | View or delete saved posting |
| `POST` | `/jobs/{job_id}/decode` | Run **JD Decoder** (must-haves, seniority, buzzwords, red flags) |
| `POST` | `/jobs/{job_id}/score-fit` | Compute hybrid semantic + constraint match score against active profile |
| `GET` / `POST` | `/applications` | List Kanban/table applications or create from `job_id` |
| `PATCH` / `DELETE` | `/applications/{app_id}` | Move pipeline stage, attach resume version, update notes |
| `POST` | `/applications/{app_id}/copilot` | Generate truth-grounded cover letter, recruiter email, or screening answers |

---

## 5. Skill Gap Analyzer & Personalized Learning Roadmap

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/skills/analyze-gaps` | Compare profile + GitHub + interview evidence against target role or saved JDs |
| `GET` | `/skills/gaps` | List prioritized skill gaps (`critical`, `important`, `nice_to_have`) |
| `POST` | `/roadmaps/generate` | Generate phased weekly learning roadmap grounded in RAG resources |
| `GET` | `/roadmaps` | List active & archived roadmaps |
| `GET` | `/roadmaps/{roadmap_id}` | Fetch roadmap with weekly milestones & citations |
| `PATCH` | `/roadmaps/{roadmap_id}/milestones/{milestone_id}` | Toggle milestone completion (updates XP & Career Twin) |

---

## 6. Coding Interview Preparation (Monaco + Judge0)

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/coding/problems` | Browse/filter problem bank (`difficulty`, `topic`, `company_tag`) |
| `GET` | `/coding/problems/{slug}` | Get problem prompt, constraints, starter templates, sample cases |
| `POST` | `/coding/submissions/run` | Execute code against **sample** test cases via Judge0 |
| `POST` | `/coding/submissions/submit` | Execute against full **sample + hidden** suite, persist verdict, award XP |
| `GET` | `/coding/submissions/{submission_id}` | Poll/retrieve Judge0 verdict, runtime, memory, and AI complexity review |
| `POST` | `/coding/problems/{slug}/hint` | Request progressive Socratic AI hint (`nudge` / `approach` / `edge_case`) |

---

## 7. AI Interview Prep, Real-Time Voice, Memory, Company Prep & Replay

| Method | Path | Purpose |
|---|---|---|
| `GET` / `POST` | `/company-packs` | List built-in & user-created company interview prep packs |
| `POST` | `/interviews/prep-questions` | Generate tailored practice question bank (role + JD + company + language) |
| `POST` | `/interviews/sessions` | Create voice or text interview session (sets `record_audio_opt_in`, difficulty, language) |
| `GET` | `/interviews/sessions` | List past interview sessions |
| `GET` | `/interviews/sessions/{session_id}` | Fetch session details, live/final transcript, and scored report + RAG study notes |
| `POST` | `/interviews/sessions/{session_id}/turns` | Text-mode turn submission (fallback or text interview) |
| `POST` | `/interviews/sessions/{session_id}/end` | Finalize interview, trigger scoring, RAG notes, Replay generation, and Memory extraction |
| `WS` | `/ws/v1/interviews/{session_id}/voice` | Real-time bidirectional voice stream (audio frames, VAD events, TTS audio, live transcript, adaptive difficulty updates) |
| `GET` | `/interviews/sessions/{session_id}/replay` | Fetch **Interview Replay** (signed/streamed opt-in audio URIs, turn annotations, suggested rewrites) |
| `DELETE` | `/interviews/sessions/{session_id}/audio` | Delete recorded audio while optionally keeping text transcript |
| `GET` | `/memory/interviews` | List user's **AI Interview Memory** insights |
| `PATCH` / `DELETE` | `/memory/interviews/{memory_id}` | Pin, edit, or forget specific interview memory entries |

---

## 8. Career Twin, Career Assistant, Analytics & Gamification

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/twin` | Fetch current **Career Twin** readiness index, dimensions, and trajectory |
| `POST` | `/twin/simulate` | Run **"What-If" Simulation** (e.g., closing selected skill gaps or completing N problems) |
| `POST` | `/assistant/chat` | Streaming SSE/JSON turn with **Personalized Career Assistant** (grounded in Twin + Memory + RAG) |
| `GET` | `/analytics/dashboard` | Aggregated metrics for Recharts (ATS trends, interview scores, coding velocity, application funnel) |
| `GET` | `/gamification/status` | Get XP, tier, streak count, streak freezes, active quests, and earned badges |
| `POST` | `/gamification/quests/{quest_id}/claim` | Claim completed quest reward |

---

## 9. Verified Implemented Endpoints Added in Phase 3

- **Jobs Discovery & Decoder (`/api/v1/jobs/*`):** `/jobs/connectors`, `/jobs/discover`, `/jobs/ingest-discovered`, `/jobs/import-url`, `/jobs/{id}/decode`, `/jobs/{id}/match`, `/jobs/recommendations`, `/jobs/compare`, `/jobs/{id}/save`
- **AI Application Copilot (`/api/v1/copilot/*`):** `/copilot/generate` (6 formats + Truth Guard + consent gating), `/copilot/documents`, `/copilot/documents/{id}`, `/copilot/documents/{id}/versions`, `/copilot/documents/{id}/export?format=pdf|docx`
- **Smart Application Tracker (`/api/v1/applications/*`):** `/applications`, `/applications/analytics`, `/applications/export.csv` (formula-injection safe), `/applications/{id}`, `/applications/{id}/status`

---

## 10. Verified Implemented Endpoints Added in Phase 4

- **GitHub Portfolio Intelligence (`/api/v1/github/*`):**
  - `POST /api/v1/github/analyze`, `GET /api/v1/github/connections`, `GET /api/v1/github/connections/{id}`, `POST /api/v1/github/connections/{id}/refresh`, `DELETE /api/v1/github/connections/{id}`
  - `POST /api/v1/github/connections/{id}/portfolio-report`, `GET /api/v1/github/reports`, `GET /api/v1/github/reports/{report_id}`, `POST /api/v1/github/reports/{report_id}/import-to-profile` (explicit approval only)
- **Skill Taxonomy & Hybrid Gap Analyzer (`/api/v1/skills/*`):**
  - `GET /api/v1/skills/taxonomy`, `POST /api/v1/skills/gap-analysis`, `GET /api/v1/skills/gap-reports`, `GET /api/v1/skills/gap-reports/{report_id}`, `DELETE /api/v1/skills/gap-reports/{report_id}`
- **Adaptive Personalized Learning Roadmap (`/api/v1/roadmaps/*`):**
  - `GET /api/v1/roadmaps`, `POST /api/v1/roadmaps`, `GET /api/v1/roadmaps/progress/summary`
  - `GET /api/v1/roadmaps/{id}`, `PATCH /api/v1/roadmaps/{id}`, `DELETE /api/v1/roadmaps/{id}`
  - `POST /api/v1/roadmaps/{id}/regenerate`, `GET /api/v1/roadmaps/{id}/adaptation-check`, `POST /api/v1/roadmaps/{id}/adapt`, `GET /api/v1/roadmaps/{id}/export`
  - `POST /api/v1/roadmaps/{id}/tasks`, `PATCH /api/v1/roadmaps/{id}/tasks/{task_id}`
- **Curated Free Learning Resources & Project Ideas (`/api/v1/resources/*`, `/api/v1/projects/*`):**
  - `GET /api/v1/resources`, `PUT /api/v1/resources/{id}/bookmark`, `POST /api/v1/resources/{id}/report-broken`
  - `GET /api/v1/projects`, `POST /api/v1/projects/recommend`, `POST /api/v1/projects/{id}/add-to-roadmap`

---

## 11. Verified Implemented Endpoints Added in Phase 5

- **Sandbox Health & Runtimes (`/api/v1/coding/*`):**
  - `GET /api/v1/coding/runtimes`, `GET /api/v1/coding/worker-health` (truthfully reports `worker_reachable=false` on Windows WSL2 cgroup v2 when no Linux cgroup-v1 Judge0 worker is attached)
- **DSA Problem Catalog, Drafts & Judging:**
  - `GET /api/v1/coding/topics`, `GET /api/v1/coding/problems`, `GET /api/v1/coding/problems/{problem_id}` (strips `is_hidden=True` test inputs/outputs and reference solutions)
  - `POST /api/v1/coding/problems/{problem_id}/reveal` (blocked with `403` during scored timed assessments)
  - `PUT /api/v1/coding/problems/{problem_id}/draft`, `DELETE /api/v1/coding/problems/{problem_id}/draft`
  - `POST /api/v1/coding/problems/{problem_id}/run`, `POST /api/v1/coding/problems/{problem_id}/submit` (returns honest `503` if execution worker offline)
  - `GET /api/v1/coding/submissions`, `GET /api/v1/coding/submissions/{submission_id}`, `DELETE /api/v1/coding/submissions/{submission_id}`
- **AI Coding Mentor, Debugger, Reviewer & Generator:**
  - `GET /api/v1/coding/problems/{problem_id}/hints`, `POST /api/v1/coding/problems/{problem_id}/hints` (5 progressive levels; AI consent-gated, `<untrusted_code>` fenced, `403` when scored assessment locked)
  - `GET /api/v1/coding/problems/{problem_id}/reviews`, `POST /api/v1/coding/problems/{problem_id}/review` (outputs estimated complexity & preview-only diff patch)
  - `POST /api/v1/coding/problems/generate` (creates `unverified_draft` + `is_assessment_eligible=False`), `POST /api/v1/coding/problems/{problem_id}/verify`
- **Isolated SQL Sandbox & Campus Placement Tracks:**
  - `GET /api/v1/coding/sql/challenges`, `GET /api/v1/coding/sql/challenges/{challenge_id}`, `POST /api/v1/coding/sql/challenges/{challenge_id}/execute` (per-request `:memory:` SQLite read-only `set_authorizer` + `set_progress_handler` timeout), `POST /api/v1/coding/sql/challenges/{challenge_id}/reveal`
  - `GET /api/v1/coding/placement/tracks`, `GET /api/v1/coding/placement/tracks/{track_slug}`, `POST /api/v1/coding/placement/tracks/{track_slug}/evaluate`
- **Timed Mock Assessments, Adaptive Practice & Coding Analytics:**
  - `GET /api/v1/coding/assessments`, `POST /api/v1/coding/assessments`, `POST /api/v1/coding/assessments/{assessment_id}/start`
  - `GET /api/v1/coding/assessments/attempts`, `GET /api/v1/coding/assessments/attempts/{attempt_id}`, `PUT /api/v1/coding/assessments/attempts/{attempt_id}/autosave`, `POST /api/v1/coding/assessments/attempts/{attempt_id}/finalize`
  - `GET /api/v1/coding/adaptive-recommendations`, `POST /api/v1/coding/adaptive-recommendations/add-to-roadmap`, `GET /api/v1/coding/analytics`

### Phase 6 — AI Interview Prep & Real-Time Voice (`interviews` router)
- **Catalog & Company Packs:** `GET /api/v1/interviews/categories`, `GET /api/v1/interviews/personas`, `GET /api/v1/interviews/questions`, `GET /api/v1/interviews/questions/{id}` (`?hide_rubric_keys=true` redaction), `POST /api/v1/interviews/questions/custom`, `GET /api/v1/interviews/company-packs`
- **Context & Lifecycle:** `POST /api/v1/interviews/context/preview`, `GET/POST /api/v1/interviews/sessions`, `GET /api/v1/interviews/sessions/{id}`, `POST /api/v1/interviews/sessions/{id}/start`, `pause`, `resume`, `cancel`, `POST /api/v1/interviews/sessions/{id}/turns` (`client_turn_id` idempotent), `PATCH /sessions/{id}/turns/{turn_id}/bookmark`
- **Voice, WS & Opt-In Audio:** `GET /api/v1/interviews/voice/status`, `WS /api/v1/interviews/ws/{session_id}`, `POST /api/v1/interviews/sessions/{id}/audio`, `DELETE /api/v1/interviews/audio/{artifact_id}`, `DELETE /api/v1/interviews/audio`
- **Specialized Studios:** `POST /api/v1/interviews/star-coach`, `GET /api/v1/interviews/system-design/scenarios`, `POST /api/v1/interviews/system-design/evaluate`
- **Transcript Correction, Replay & Memory:** `PATCH /api/v1/interviews/sessions/{id}/turns/{turn_id}/transcript`, `GET /api/v1/interviews/sessions/{id}/replay`, `GET /api/v1/interviews/sessions/{id}/replay/export`, `POST /sessions/{id}/memories/capture`, `GET/PATCH/DELETE /api/v1/interviews/memories`
- **Analytics & Cross-Module Integrations:** `GET /api/v1/interviews/analytics`, `POST /api/v1/interviews/sessions/{id}/confidence`, `GET /api/v1/interviews/sessions/{id}/coaching`, `POST /api/v1/interviews/sessions/{id}/add-to-roadmap`
