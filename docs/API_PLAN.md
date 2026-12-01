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

## 3. AI Resume Builder & ATS Resume Analyzer

| Method | Path | Purpose |
|---|---|---|
| `GET` / `POST` | `/resumes` | List user's resumes or create from a Profile + Template |
| `GET` / `PATCH` / `DELETE` | `/resumes/{resume_id}` | Read, update constrained rich-text content, or delete |
| `POST` | `/resumes/{resume_id}/tailor` | AI tailor resume against `job_posting_id` (Truth-Guard enforced, returns diff proposals) |
| `POST` | `/resumes/{resume_id}/versions` | Save immutable snapshot version |
| `GET` | `/resumes/{resume_id}/versions` | List version history |
| `POST` | `/resumes/{resume_id}/export` | Generate single-source DOCX + ATS-safe PDF + `checks.json` extraction parity |
| `GET` | `/resumes/{resume_id}/preview-pdf` | Stream rendered PDF for split-pane ping-pong preview |
| `POST` | `/ats/analyze` | Run deterministic evidence checks + optional Gemini `ClaimCheck` & 10s scan |
| `GET` | `/ats/reports` | List ATS reports (filter by `resume_id` or `job_posting_id`) |
| `GET` | `/ats/reports/{report_id}` | Fetch detailed Role Evidence Score, ClaimCheck verdicts, keyword gaps, and diffs |
| `POST` | `/ats/reports/{report_id}/apply-diff` | Apply one user-approved rewrite diff (verifying exact span match) |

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
