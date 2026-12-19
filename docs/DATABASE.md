# Database Architecture & Schema Proposal — CareerPilot AI

> **Engine:** PostgreSQL 16 + `pgvector` extension (`vector(384)` for `all-MiniLM-L6-v2` / `bge-small-en-v1.5`, configurable via migration if switching to `1536`-dim cloud embeddings).  
> **ORM & Migrations:** SQLAlchemy 2.0 (async `asyncpg`) + Alembic.  
> **Tenant Isolation:** Every user-owned table includes a non-null indexed `user_id` foreign key (directly or via verified parent ownership) enforced at the repository layer.

---

## 1. Entity-Relationship (ER) Diagram

```mermaid
erDiagram
    users ||--o{ profiles : owns
    users ||--o{ resumes : owns
    users ||--o{ job_postings : saves
    users ||--o{ applications : tracks
    users ||--o{ skill_gaps : has
    users ||--o{ learning_roadmaps : follows
    users ||--o{ coding_submissions : submits
    users ||--o{ interview_sessions : takes
    users ||--o{ interview_memories : stores
    users ||--|| career_twins : has
    users ||--|| gamification_profiles : has
    users ||--o{ consent_records : grants

    profiles ||--o{ experiences : contains
    profiles ||--o{ projects : contains
    profiles ||--o{ educations : contains
    profiles ||--o{ certifications : contains
    profiles ||--o{ profile_skills : lists
    profiles ||--o{ github_analyses : links

    resumes ||--o{ resume_versions : snapshots
    resumes ||--o{ ats_reports : evaluated_by
    job_postings ||--o| jd_decodings : decoded_into
    job_postings ||--o{ ats_reports : targets
    job_postings ||--o{ applications : linked_to
    resumes ||--o{ applications : submitted_with

    learning_roadmaps ||--o{ roadmap_milestones : contains
    coding_problems ||--o{ coding_submissions : tested_by

    interview_sessions ||--o{ interview_turns : records
    interview_sessions ||--o| interview_replays : produces
    interview_sessions ||--o{ interview_memories : extracts

    knowledge_documents ||--o{ knowledge_chunks : embedded_into
    gamification_profiles ||--o{ xp_events : logs
    gamification_profiles ||--o{ user_badges : earns
```

---

## 2. Complete Schema Proposal

### 2.1 Identity, Privacy & Audit
- **`users`**
  - `id` (`UUID`, PK), `email` (`CITEXT`, unique, not null), `password_hash` (`TEXT`, Argon2id, nullable if OAuth-only), `full_name` (`TEXT`), `persona` (`ENUM`: `student`, `fresher`, `intern`, `developer`, `experienced`), `preferred_language` (`VARCHAR(10)`, default `'en'`), `theme_preference` (`VARCHAR(10)`, default `'dark'`), `is_active` (`BOOLEAN`), `created_at`, `updated_at` (`TIMESTAMPTZ`).
- **`refresh_tokens`**
  - `id` (`UUID`, PK), `user_id` (`UUID`, FK → `users.id` CASCADE), `token_hash` (`TEXT`, unique), `expires_at` (`TIMESTAMPTZ`), `revoked_at` (`TIMESTAMPTZ`, nullable).
- **`consent_records`**
  - `id` (`UUID`, PK), `user_id` (`UUID`, FK → `users.id` CASCADE), `consent_type` (`ENUM`: `voice_audio_recording`, `github_analysis`, `ai_processing`, `analytics`), `granted` (`BOOLEAN`), `updated_at` (`TIMESTAMPTZ`).
- **`audit_logs`**
  - `id` (`UUID`, PK), `user_id` (`UUID`, indexed), `trace_id` (`VARCHAR(64)`), `action` (`VARCHAR(100)`), `resource_type` (`VARCHAR(50)`), `resource_id` (`UUID`, nullable), `metadata_json` (`JSONB` — strictly PII-free), `created_at` (`TIMESTAMPTZ`).

### 2.2 Multi-Profile & Verified Evidence Store
- **`profiles`**
  - `id` (`UUID`, PK), `user_id` (`UUID`, FK → `users.id` CASCADE), `name` (`VARCHAR(120)` e.g. `"Backend Engineer"`), `is_default` (`BOOLEAN`), `headline` (`TEXT`), `summary` (`TEXT`), `contact_json` (`JSONB`: email, phone, location, LinkedIn, GitHub, portfolio — never auto-invented), `target_roles` (`TEXT[]`), `experience_level` (`VARCHAR(40)`), `embedding` (`VECTOR(384)`, nullable), `created_at`, `updated_at`.
- **`profile_skills`**
  - `id` (`UUID`, PK), `profile_id` (`UUID`, FK → `profiles.id` CASCADE), `name` (`CITEXT`), `category` (`VARCHAR(60)`), `proficiency` (`SMALLINT`, 1–5), `evidence_source` (`ENUM`: `manual`, `resume_import`, `github`, `coding`, `interview`), `verified` (`BOOLEAN`). Unique `(profile_id, name)`.
- **`experiences`**
  - `id` (`UUID`, PK), `profile_id` (`UUID`, FK → `profiles.id` CASCADE), `role` (`TEXT`), `company` (`TEXT`), `location` (`TEXT`), `is_volunteering` (`BOOLEAN`), `start_date` (`DATE`, nullable), `end_date` (`DATE`, nullable), `is_current` (`BOOLEAN`), `bullets_md` (`TEXT` — constrained `- ` / `**bold**`), `sort_order` (`INT`).
- **`projects`**
  - `id` (`UUID`, PK), `profile_id` (`UUID`, FK → `profiles.id` CASCADE), `name` (`TEXT`), `url` (`TEXT`), `repo_full_name` (`TEXT`, nullable), `bullets_md` (`TEXT`), `tech_stack` (`TEXT[]`), `sort_order` (`INT`).
- **`educations`**
  - `id` (`UUID`, PK), `profile_id` (`UUID`, FK → `profiles.id` CASCADE), `institution` (`TEXT`), `degree` (`TEXT`), `field_of_study` (`TEXT`), `start_year` (`SMALLINT`), `end_year` (`SMALLINT`, nullable), `gpa` (`VARCHAR(20)`), `highlights_md` (`TEXT`).
- **`certifications`**
  - `id` (`UUID`, PK), `profile_id` (`UUID`, FK → `profiles.id` CASCADE), `name` (`TEXT`), `issuer` (`TEXT`), `issued_at` (`DATE`), `credential_id` (`TEXT`), `verify_url` (`TEXT`).
- **`github_analyses`**
  - `id` (`UUID`, PK), `user_id` (`UUID`, FK → `users.id` CASCADE), `profile_id` (`UUID`, FK → `profiles.id` SET NULL), `github_username` (`VARCHAR(100)`), `repo_summaries_json` (`JSONB`), `top_languages_json` (`JSONB`), `engineering_signals_json` (`JSONB` — tests, CI, docs, commit consistency), `analyzed_at` (`TIMESTAMPTZ`).

- **`achievements`** & **`profile_languages`** *(Migration `0002`)*
  - `achievements`: `id`, `profile_id`, `title`, `context`, `date_label`, `sort_order`.
  - `profile_languages`: `id`, `profile_id`, `name`, `proficiency`.
- **`uploaded_resumes`** *(Migration `0003`)*
  - `id`, `user_id`, `original_filename`, `file_extension`, `file_size_bytes`, `sha256_hex`, `storage_rel_path`, `page_count`, `extracted_text`, `parsed_draft_json`, `warnings_json`, `injection_flagged`, `parse_method`, `created_at`.

### 2.3 Resumes & ATS Evidence Analyzer *(Migrations `0004` & `0005`)*
- **`resumes`**
  - `id` (`UUID`, PK), `user_id` (`UUID`, FK → `users.id` CASCADE), `profile_id` (`UUID`, FK → `profiles.id` SET NULL), `title` (`VARCHAR(160)`), `template_id` (`VARCHAR(40)`), `section_order_json` (`TEXT[]`), `content_json` (`JSONB`), `created_at`, `updated_at`.
- **`resume_versions`**
  - `id` (`UUID`, PK), `resume_id` (`UUID`, FK → `resumes.id` CASCADE), `version_number` (`INT`), `template_id` (`VARCHAR(40)`), `section_order_json` (`TEXT[]`), `content_json` (`JSONB`), `change_note` (`VARCHAR(240)`), `created_at`.
- **`ats_reports`**
  - `id` (`UUID`, PK), `user_id` (`UUID`, FK → `users.id` CASCADE), `resume_id` (`UUID`, FK → `resumes.id` SET NULL), `uploaded_resume_id` (`UUID`, FK → `uploaded_resumes.id` SET NULL), `source_label` (`VARCHAR(180)`), `job_title` (`VARCHAR(160)`), `company_name` (`VARCHAR(160)`), `job_description` (`TEXT`), `overall_score` (`INT`), `analysis_method` (`VARCHAR(40)`), `ai_status` (`VARCHAR(60)`), `category_scores_json` (`JSONB`), `matched_skills_json` (`TEXT[]`), `missing_skills_json` (`TEXT[]`), `report_json` (`JSONB`), `created_at`.

### 2.4 Jobs, JD Decoder & Application Tracker
- **`job_postings`**
  - `id` (`UUID`, PK), `user_id` (`UUID`, FK → `users.id` CASCADE), `source` (`ENUM`: `manual`, `adzuna`, `jsearch`, `demo_fixture`), `external_id` (`VARCHAR(200)`, nullable), `dedupe_hash` (`VARCHAR(64)`), `title` (`TEXT`), `company` (`TEXT`), `location` (`TEXT`), `work_mode` (`ENUM`: `onsite`, `hybrid`, `remote`, `unknown`), `raw_description` (`TEXT`), `apply_url` (`TEXT`), `embedding` (`VECTOR(384)`, nullable), `created_at`. Unique `(user_id, dedupe_hash)`.
- **`jd_decodings`**
  - `id` (`UUID`, PK), `job_posting_id` (`UUID`, FK → `job_postings.id` CASCADE, unique), `must_have_skills` (`TEXT[]`), `nice_to_have_skills` (`TEXT[]`), `inferred_seniority` (`VARCHAR(50)`), `responsibilities` (`JSONB`), `buzzword_translations` (`JSONB`), `red_flags` (`JSONB`), `decoded_at` (`TIMESTAMPTZ`).
- **`applications`**
  - `id` (`UUID`, PK), `user_id` (`UUID`, FK → `users.id` CASCADE), `job_posting_id` (`UUID`, FK → `job_postings.id` SET NULL, nullable), `profile_id` (`UUID`, FK → `profiles.id` SET NULL, nullable), `resume_id` (`UUID`, FK → `resumes.id` SET NULL, nullable), `resume_version_id` (`UUID`, FK → `resume_versions.id` SET NULL, nullable), `company_name` (`VARCHAR(180)`), `role_title` (`VARCHAR(240)`), `location` (`VARCHAR(180)`), `job_url` (`VARCHAR(500)`), `status` (`VARCHAR(30)`: `saved`, `tailoring`, `applied`, `assessment`, `interview`, `offer`, `rejected`, `archived`), `applied_at`, `interview_at`, `follow_up_at`, `notes` (`TEXT`), `status_history_json` (`JSONB`), `created_at`, `updated_at`.
- **`copilot_documents`**
  - `id` (`UUID`, PK), `user_id` (`UUID`, FK → `users.id` CASCADE), `job_posting_id` (`UUID`, FK → `job_postings.id` SET NULL, nullable), `application_id` (`UUID`, FK → `applications.id` SET NULL, nullable), `profile_id` (`UUID`, FK → `profiles.id` SET NULL, nullable), `resume_id` (`UUID`, FK → `resumes.id` SET NULL, nullable), `parent_document_id` (`UUID`, FK → `copilot_documents.id` SET NULL, nullable), `root_document_id` (`UUID`, nullable), `version_number` (`INT`), `doc_type` (`VARCHAR(40)`: `cover_letter`, `application_email`, `recruiter_message`, `linkedin_outreach`, `referral_request`, `follow_up_email`), `tone` (`VARCHAR(20)`), `title`, `subject_line`, `body_text` (`TEXT`), `generation_mode` (`gemini_ai`, `deterministic`, `edited`), `ai_model_used`, `used_evidence_facts` (`TEXT[]`), `missing_jd_requirements` (`TEXT[]`), `truth_warnings_json` (`TEXT[]`), `created_at`, `updated_at`.

### 2.5 Skill Gaps, Learning Roadmaps & Coding Prep
- **`skill_gaps`**
  - `id` (`UUID`, PK), `user_id` (`UUID`, FK → `users.id` CASCADE), `profile_id` (`UUID`, FK → `profiles.id` CASCADE), `target_role` (`VARCHAR(120)`), `skill_name` (`CITEXT`), `severity` (`ENUM`: `critical`, `important`, `nice_to_have`), `current_evidence_score` (`NUMERIC(4,2)`), `target_score` (`NUMERIC(4,2)`), `estimated_hours` (`INT`), `status` (`ENUM`: `open`, `in_progress`, `closed`), `updated_at`.
- **`learning_roadmaps`**
  - `id` (`UUID`, PK), `user_id` (`UUID`, FK → `users.id` CASCADE), `profile_id` (`UUID`, FK → `profiles.id` CASCADE), `title` (`TEXT`), `target_role` (`VARCHAR(120)`), `weekly_hours_budget` (`SMALLINT`), `total_weeks` (`SMALLINT`), `status` (`ENUM`: `active`, `completed`, `archived`), `created_at`.
- **`roadmap_milestones`**
  - `id` (`UUID`, PK), `roadmap_id` (`UUID`, FK → `learning_roadmaps.id` CASCADE), `week_number` (`SMALLINT`), `title` (`TEXT`), `description` (`TEXT`), `skills_covered` (`TEXT[]`), `resources_json` (`JSONB` — RAG-grounded citations), `is_completed` (`BOOLEAN`, default `false`), `completed_at` (`TIMESTAMPTZ`, nullable).
- **`coding_problems`**
  - `id` (`UUID`, PK), `slug` (`VARCHAR(120)`, unique), `title` (`TEXT`), `difficulty` (`ENUM`: `easy`, `medium`, `hard`), `topics` (`TEXT[]`), `company_tags` (`TEXT[]`), `prompt_md` (`TEXT`), `starter_code_json` (`JSONB`), `test_cases_json` (`JSONB` — sample + hidden), `time_limit_ms` (`INT`), `memory_limit_kb` (`INT`).
- **`coding_submissions`**
  - `id` (`UUID`, PK), `user_id` (`UUID`, FK → `users.id` CASCADE), `problem_id` (`UUID`, FK → `coding_problems.id` CASCADE), `language` (`VARCHAR(30)`), `source_code` (`TEXT`), `judge0_token` (`VARCHAR(100)`), `verdict` (`VARCHAR(40)`), `passed_cases` (`INT`), `total_cases` (`INT`), `runtime_ms` (`INT`, nullable), `memory_kb` (`INT`, nullable), `ai_review_json` (`JSONB`, nullable), `created_at`.

### 2.6 Interviews, Adaptive Engine, Replay & Memory
- **`company_prep_packs`**
  - `id` (`UUID`, PK), `slug` (`VARCHAR(100)`, unique), `company_name` (`TEXT`), `is_system` (`BOOLEAN`), `owner_user_id` (`UUID`, FK → `users.id` CASCADE, nullable), `stages_json` (`JSONB`), `values_json` (`JSONB`), `rubric_weights_json` (`JSONB`), `sample_topics` (`TEXT[]`).
- **`interview_sessions`**
  - `id` (`UUID`, PK), `user_id` (`UUID`, FK → `users.id` CASCADE), `profile_id` (`UUID`, FK → `profiles.id` SET NULL), `job_posting_id` (`UUID`, FK → `job_postings.id` SET NULL), `company_pack_id` (`UUID`, FK → `company_prep_packs.id` SET NULL), `mode` (`ENUM`: `voice`, `text`), `interview_type` (`ENUM`: `behavioral`, `technical`, `system_design`, `resume_defense`, `mixed`), `language` (`VARCHAR(10)`, default `'en'`), `starting_difficulty` (`SMALLINT`, 1–4), `current_difficulty` (`SMALLINT`, 1–4), `record_audio_opt_in` (`BOOLEAN`, default `false`), `status` (`ENUM`: `created`, `active`, `completed`, `aborted`), `overall_score` (`NUMERIC(5,2)`, nullable), `summary_report_json` (`JSONB`, nullable), `started_at`, `ended_at`.
- **`interview_turns`**
  - `id` (`UUID`, PK), `session_id` (`UUID`, FK → `interview_sessions.id` CASCADE), `turn_index` (`INT`), `speaker` (`ENUM`: `interviewer`, `candidate`), `transcript_text` (`TEXT`), `difficulty_tier` (`SMALLINT`), `response_latency_ms` (`INT`, nullable), `engagement_signals_json` (`JSONB`), `rubric_scores_json` (`JSONB`, nullable), `adaptive_decision_json` (`JSONB`, nullable), `audio_offset_ms` (`INT`, nullable), `created_at`.
- **`interview_replays`**
  - `id` (`UUID`, PK), `session_id` (`UUID`, FK → `interview_sessions.id` CASCADE, unique), `user_id` (`UUID`, FK → `users.id` CASCADE), `user_audio_uri` (`TEXT`, nullable), `agent_audio_uri` (`TEXT`, nullable), `manifest_json` (`JSONB`), `suggested_rewrites_json` (`JSONB`), `created_at`.
- **`interview_memories`**
  - `id` (`UUID`, PK), `user_id` (`UUID`, FK → `users.id` CASCADE), `source_session_id` (`UUID`, FK → `interview_sessions.id` SET NULL), `memory_type` (`ENUM`: `weak_topic`, `strength`, `communication_habit`, `story_gap`), `topic` (`VARCHAR(120)`), `insight_text` (`TEXT`), `confidence` (`NUMERIC(3,2)`), `is_pinned` (`BOOLEAN`, default `false`), `embedding` (`VECTOR(384)`), `created_at`, `updated_at`.

### 2.7 Career Twin, Gamification & RAG Knowledge Base
- **`career_twins`**
  - `id` (`UUID`, PK), `user_id` (`UUID`, FK → `users.id` CASCADE, unique), `readiness_index` (`NUMERIC(5,2)`), `dimension_scores_json` (`JSONB`: resume, technical, coding, communication, portfolio), `trajectory_json` (`JSONB`), `simulation_baseline_json` (`JSONB`), `updated_at`.
- **`gamification_profiles`**
  - `id` (`UUID`, PK), `user_id` (`UUID`, FK → `users.id` CASCADE, unique), `xp_total` (`INT`, default `0`), `tier` (`VARCHAR(40)`, default `'Explorer'`), `current_streak_days` (`INT`, default `0`), `longest_streak_days` (`INT`, default `0`), `streak_freezes_left` (`SMALLINT`, default `1`), `last_activity_date` (`DATE`, nullable).
- **`xp_events`**
  - `id` (`UUID`, PK), `user_id` (`UUID`, FK → `users.id` CASCADE), `event_type` (`VARCHAR(60)`), `xp_delta` (`INT`), `reference_id` (`UUID`, nullable), `created_at`.
- **`user_badges`**
  - `id` (`UUID`, PK), `user_id` (`UUID`, FK → `users.id` CASCADE), `badge_code` (`VARCHAR(60)`), `earned_at` (`TIMESTAMPTZ`). Unique `(user_id, badge_code)`.
- **`knowledge_documents`** & **`knowledge_chunks`**
  - `knowledge_documents`: `id`, `title`, `domain` (`interview_prep`, `system_design`, `dsa`, `career_strategy`), `topic_tags` (`TEXT[]`), `source_label`, `created_at`.
  - `knowledge_chunks`: `id`, `document_id` (FK CASCADE), `chunk_index`, `topic_tags` (`TEXT[]`), `content` (`TEXT`), `embedding` (`VECTOR(384)`).

### 2.8 Phase 4 Tables (`0009`–`0011`)
- **`github_connections`**, **`github_repositories`**, **`portfolio_reports`** (`0009_phase4a_github`): Public GitHub profile snapshots, bounded repository stack/architecture/hygiene evidence, and portfolio readiness evaluations with 4-tier evidence citations.
- **`skill_taxonomy_nodes`**, **`skill_gap_reports`**, **`skill_gap_items`** (`0010_phase4c_skills`): Normalized 9-category skill taxonomy with prerequisites/aliases + HNSW `VECTOR(384)` index (`ix_skill_taxonomy_nodes_embedding_hnsw`), transparent readiness reports, and prioritized gap items.
- **`learning_roadmaps`**, **`roadmap_versions`**, **`roadmap_milestones`**, **`learning_tasks`**, **`learning_resources`**, **`resource_bookmarks`**, **`project_recommendations`**, **`learning_progress_events`** (`0011_phase4d_roadmap`): Prerequisite-ordered multi-mode study plans, preserved-progress version history, curated free resources (including NPTEL/SWAYAM), original scoped project briefs, and user study activity audit trail.

### 2.9 Phase 5 Tables (`0012_phase5a_coding`)
20 normalized coding platform tables created cleanly via reversible Alembic migration `0012_phase5a_coding`:
- **Curriculum & Authoring:** `coding_topics` (21 DSA/CS categories), `coding_problems` (63 verified curated + user-scoped AI drafts with `verification_status` and `is_assessment_eligible`), `coding_problem_versions`, `language_runtimes` (6 runtimes), `problem_starter_code`, `problem_test_cases` (`is_hidden` & `is_edge_case` flags), `problem_reference_solutions`.
- **Workspace, Judging & AI Mentor:** `coding_drafts`, `coding_submissions` (distinguishes `run_public`, `run_custom`, `submit_judge`), `execution_jobs`, `coding_hint_history`, `coding_review_reports` (with preview-only `suggested_patch` diffs).
- **SQL Sandbox & Campus Placement:** `sql_challenges` (12 synthetic challenges evaluated in per-request `:memory:` SQLite), `practice_tracks` (13 non-affiliated educational tracks & role presets), `practice_questions`.
- **Timed Assessments & Analytics:** `assessment_definitions`, `assessment_attempts` (server `expires_at`, `autosave_state_json`, `results_summary_json`), `assessment_submissions`, `topic_progress`, `coding_activity_events`.

---

## 3. Indexing & Migration Strategy
1. **Tenant Indexes:** Composite B-tree indexes on `(user_id, created_at DESC)` across `resumes`, `ats_reports`, `applications`, `interview_sessions`, `coding_submissions`.
2. **Vector Indexes:** HNSW indexes (`USING hnsw (embedding vector_cosine_ops)`) on `knowledge_chunks.embedding`, `interview_memories.embedding`, `job_postings.embedding`, and `profiles.embedding`.
3. **Full-Text Search:** GIN index on `job_postings` (`to_tsvector('english', title || ' ' || raw_description)`) and `topic_tags` (`GIN`) for hybrid exact-topic + vector RAG retrieval.
4. **Migrations:** All schema changes managed solely via `alembic revision --autogenerate` with reviewed `upgrade()` / `downgrade()` scripts.
5. **Phase 6 Interview & Voice Schema (`0013_phase6a_interviews`):** Adds 14 normalized tables (`interview_question_categories`, `interview_questions`, `interview_question_versions`, `interview_evaluation_rubrics`, `interviewer_personas`, `company_prep_packs`, `interview_sessions`, `interview_turns`, `interview_evaluations`, `interview_speech_metrics`, `interview_audio_artifacts`, `interview_reports`, `interview_memories` with 384-dim `Vector384Type`, and `interview_session_events`) cleanly scoped by `user_id`. See [INTERVIEW_ENGINE_ARCHITECTURE.md](INTERVIEW_ENGINE_ARCHITECTURE.md).
