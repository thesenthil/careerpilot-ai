# Interview Engine Architecture (Phase 6)

> **Module:** `backend/app/modules/interviews/` · **Router:** `/api/v1/interviews`

---

## 1. Core Architectural Components

```
+-----------------------------------------------------------------------+
| FastAPI Router (app/api/v1/interviews.py)                             |
| - User ownership + Consent checks + RFC 7807 errors + trace_id logs   |
+-----------------------------------+-----------------------------------+
                                    |
        +---------------------------+---------------------------+
        v                           v                           v
InterviewContextBuilder       InterviewEngine         Analytics & Coaching
(context_builder.py)          (engine.py)             (analytics_integrations.py)
- Verified Profile            - 18 Interview Types     - Separated Metrics
- Resume Claims               - 9 Personas             - Self-Confidence Rating
- GitHub Repo Stack           - Anti-Gaming Difficulty - Coding / SQL Links
- Skill Gap Report            - En / Hi / Ta Prompts   - Free Resources
- JD / Application Context    - Idempotent Turns       - Add to Roadmap Tasks
- Opt-In Memory (pgvector)    - Pause/Resume Lifecycle - Non-Predictive Notice
```

## 2. Supported Interview Modes & Types

- **18 Interview Types:** `technical`, `backend`, `frontend`, `full_stack`, `system_design`, `coding_walkthrough`, `sql_database`, `data_ml_ai`, `behavioral`, `hr`, `project_deep_dive`, `resume_defense`, `job_specific`, `company_focused`, `campus_placement`, `internship`, `communication_confidence`, `panel_round`.
- **9 Configurable Personas:** `friendly_mentor`, `professional_hr`, `technical_interviewer`, `senior_engineer`, `engineering_manager`, `campus_placement`, `startup_interviewer`, `system_design_interviewer`, `data_science_interviewer` across 5 communication styles (`supportive`, `formal`, `concise`, `challenging`, `conversational`).
- **Session Modes:** `guided_practice`, `realistic_mock`, and `assessment` (locks rubrics, replay score summaries, and post-interview coaching hints until completion).
- **Lifecycle States:** `ready`, `in_progress`, `paused`, `completed`, `cancelled`, `interrupted`, `failed`. Turn submission supports `client_turn_id` idempotency so transient browser retries never double-score.

## 3. Grounded Context Preview & Truth Guardrails

Before starting a session, `InterviewContextBuilder` inspects only authenticated `user_id` records (Master Profile, selected Resume, GitHub Repo Snapshots, Skill Gap Report, Job Description/Application, and opt-in `InterviewMemory` when `interview_memory` consent is granted). Candidate context is previewable and editable (`context_approved`, `approved_context_overrides`) before prompting `AIGateway`. AI never invents projects, employers, or metrics.

## 4. Adaptive Questioning & Anti-Gaming Controls

- Adaptive tier (`1..3`) progression considers concept hit rate, explanation depth, and elapsed pacing — **never raw answer word count or filler padding**.
- When external `AIGateway` is unconfigured, disabled by user consent (`ai_processing=false`), or encounters quota/network failure, `InterviewEngine` automatically falls back to deterministic multilingual prompts and deterministic concept-coverage evaluation.
