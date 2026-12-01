# Software Requirements Specification (SRS) — CareerPilot AI

> **Version:** 1.0 (Phase 0 Baseline)  
> **Product:** CareerPilot AI — *Your AI-powered career readiness companion.*

---

## 1. Purpose, Scope & Target Personas

CareerPilot AI unifies resume engineering, evidence-based ATS auditing, job discovery/decoding, skill-gap remediation, coding drills, and real-time AI voice interviews into one cohesive, truth-grounded platform.

### 1.1 Target User Personas
| Persona | Primary Pain Points | Key Platform Workflows |
|---|---|---|
| **College Student / Placement Candidate** | Weak resume structure, unclear DSA readiness, interview anxiety | Resume Builder, Coding Interview Prep, AI Voice Interview, Gen Z Quests/Streaks |
| **Fresher / Internship Seeker** | Limited work experience; projects buried; ATS rejections | GitHub Portfolio Analyzer, Project-first Resume Templates, Skill Gap & Roadmap |
| **Software Developer (1–5 YOE)** | Tailoring resumes per role, system design & coding rounds | JD Decoder, Evidence-based ATS Tailor, Adaptive Technical Voice Interview |
| **Experienced / Switching Professional** | Translating legacy domain impact, company-specific behavioral loops | Multi-profile Resume Manager, Company Interview Prep, Career Twin Simulation |

### 1.2 End-to-End User Journey
1. **Register & Onboard** → Select persona/career track, target roles, language preference, and privacy defaults.
2. **Create Profile & Import Evidence** → Build structured Master Profile (or import PDF/DOCX resume + link public GitHub).
3. **Author / Tailor Resume** → Generate role-specific resume with live paginated preview and DOCX/PDF export.
4. **ATS & Evidence Analysis** → Run deterministic + AI ClaimCheck audit; apply verified diffs.
5. **Job Matching & JD Decoding** → Import or search real postings, decode hidden requirements, score fit, and generate truthful cover letters/outreach.
6. **Skill Gap Analysis** → Inspect prioritized missing/weak skills derived from target JDs vs verified profile evidence.
7. **Personalized Learning Roadmap** → Follow RAG-grounded weekly milestones and track completion.
8. **Coding & Interview Preparation** → Solve DSA/coding tasks in Monaco + Judge0 and study company/role question banks.
9. **Real-Time AI Voice Interview** → Complete adaptive spoken (or text-fallback) interviews; review Interview Replay and update AI Interview Memory.
10. **Performance Analytics & Career Twin** → Track readiness trajectory, gamified XP/streaks, and consult the Personalized Career Assistant.

---

## 2. Functional Requirements — 10 Core Modules

### FR-M1: AI Resume Builder
- **FR-M1.1 Multi-Profile Master Evidence:** Users maintain a shared identity (`name`, `contact`, `links`, `languages`) and one or more role-focused profiles (e.g., *Backend SWE*, *ML Intern*) with experiences, projects, education, certifications, publications, skills, and custom sections.
- **FR-M1.2 Import Pipeline:** Parse uploaded PDF (`PyMuPDF`) and DOCX (`python-docx`) into structured JSON draft for user review before saving.
- **FR-M1.3 Constrained Rich-Text Authoring:** Support ATS-safe formatting (`- ` bullet lists and `**bold**` metric emphasis) with undo/redo and version snapshots.
- **FR-M1.4 Live Paginated Preview & Templates:** Offer at least 4 clean, ATS-safe templates (Single-Column Classic, Modern Accent, Compact Technical, Academic/Research) with ping-pong buffered live preview (no white-flash on typing).
- **FR-M1.5 Single-Source Export & Parity Check:** Export authoritative DOCX + ATS-readable PDF (embedding static font weights, never Type 3 variable glyphs) and return a text-extraction parity verification summary.
- **FR-M1.6 Truth Guard:** AI bullet/summary tailoring may rephrase, quantify only from user-confirmed facts, or suggest placeholders—never invent tools, metrics, or employers.

### FR-M2: AI ATS Resume Analyzer
- **FR-M2.1 Deterministic Baseline Engine (Offline/Zero-Cost):** Always run structural checks (section completeness, contact links, date consistency, bullet length, passive voice, action-verb density, quantified-impact ratio, lexical JD keyword coverage) even when no LLM key is configured.
- **FR-M2.2 AI Semantic Audit (`ClaimCheck`):** When AI is enabled, map JD requirements to concrete resume evidence (`strong`, `partial`, `missing`), flag unverified claims, and produce a 10-second recruiter scan summary.
- **FR-M2.3 Explainable Role Evidence Score:** Display transparent sub-scores (Keyword Match, Evidence Strength, Impact Quantification, Formatting/Parseability) rather than an opaque black-box percentage.
- **FR-M2.4 Exact-Match Rewrite Diffs:** Propose inline diff patches bound to unique exact text spans; user accepts/rejects individually; any edit marks stale reviews for re-check.

### FR-M3: AI Job Matching System
- **FR-M3.1 Real Job Ingestion Only:** Support manual JD paste/URL text import, CSV/JSON import, and opt-in authorized job board connectors (e.g., Adzuna, JSearch, public startup boards) with strict deduplication. **Never fabricate job openings.**
- **FR-M3.2 Hybrid Fit Scoring:** Combine `pgvector` semantic similarity (profile vs JD) with hard-constraint checks (experience band, location/remote mode, mandatory skills) to produce match scores and explicit gap reasons.
- **FR-M3.3 Application Pipeline Tracker:** Kanban board + table (`Saved`, `Tailoring`, `Applied`, `OA/Coding`, `Interview`, `Offer`, `Rejected`, `Archived`) linked directly to tailored resume versions and interview prep sessions.

### FR-M4: AI Interview Preparation
- **FR-M4.1 Role & Mode Packs:** Generate structured interview prep sets across Behavioral (STAR), Technical Core, System Design, and Resume-Defense modes, grounded in the user's resume and target JD.
- **FR-M4.2 Sample Frameworks & Self-Practice:** Provide rubric criteria, key talking points, and follow-up traps per question (without encouraging rote memorization).
- **FR-M4.3 Text Mock Mode:** Allow full turn-by-turn text practice sharing the same evaluation rubric as voice interviews.

### FR-M5: Real-Time AI Voice Interviewer
- **FR-M5.1 Real-Time Transport:** Low-latency bidirectional audio over WebSocket/WebRTC with automatic seamless fallback to text input if mic/audio fails.
- **FR-M5.2 Hands-Free Turn-Taking & Safeguards:** Client/server Voice Activity Detection (Silero VAD) auto-stops recording after configurable silence; speech-energy gate prevents sending silence to STT; acoustic echo check rejects STT outputs that mirror the active AI prompt.
- **FR-M5.3 Live Transcript & Controls:** Stream real-time diarized transcript, mute/pause/skip controls, and timer/progress indicator.
- **FR-M5.4 Post-Interview Scoring & Hybrid RAG Study Notes:** Generate question-by-question rubric scores, communication diagnostics (latency, filler/hedging ratio, STAR completeness), and study recommendations retrieved via hybrid exact-topic + `pgvector` RAG (displaying verbatim reference notes).

### FR-M6: AI Skill Gap Analyzer
- **FR-M6.1 Evidence-Weighted Gap Matrix:** Compare target role/JD clusters (or multiple saved JDs) against verified skills from Master Profile, ATS evidence, GitHub repos, and past interview scores.
- **FR-M6.2 Gap Classification:** Categorize gaps into `Critical Blocker`, `Differentiator`, and `Emerging`, estimating remediation hours and readiness lift.

### FR-M7: Personalized AI Learning Roadmap
- **FR-M7.1 Phased Roadmap Generation:** Build week-by-week learning plans ordered by prerequisite graph and user's weekly study hours budget.
- **FR-M7.2 RAG-Grounded Resources & Checkpoints:** Attach curated learning modules, practice coding problems, and mock interview checkpoints to each milestone; recompute Career Twin readiness as milestones are checked off.

### FR-M8: Coding Interview Preparation
- **FR-M8.1 Monaco IDE:** Multi-language code editor (`Python`, `TypeScript/JavaScript`, `Java`, `C++`, `Go`) with syntax highlighting, keyboard shortcuts, and problem split-pane.
- **FR-M8.2 Sandboxed Judge0 Execution:** Run code against public sample tests and hidden evaluation suites via Judge0 (`stdout`, `stderr`, runtime ms, memory KB, verdict).
- **FR-M8.3 Socratic AI Mentor & Complexity Review:** Provide progressive hints (nudge → approach → edge case) without leaking full solutions prematurely; review accepted/failed submissions for Big-O time/space complexity and code cleanliness.

### FR-M9: Career Progress Dashboard
- **FR-M9.1 Unified Readiness Analytics:** Recharts visualizations for Career Readiness Index, ATS Score Progression, Interview Score Trend (Technical vs Behavioral vs Clarity), Coding Mastery by Topic, and Application Conversion Funnel.
- **FR-M9.2 Actionable Next-Best-Action Feed:** Surface prioritized daily actions (e.g., *"3 critical gaps block Backend SWE roles"* or *"Re-run ATS check on updated resume"*).

### FR-M10: Gen Z Career Experience & Gamification
- **FR-M10.1 Motivation Loop:** XP awards for verified progress (improving ATS evidence, completing roadmap milestones, passing coding suites, finishing mock interviews), daily consistency streaks with streak freeze protection, and readiness tiers (`Explorer` → `Contender` → `Interview-Ready` → `Offer-Ready`).
- **FR-M10.2 Skill Quests & Badges:** Weekly/role quests (e.g., *7-Day DSA Sprint*, *Zero-Gap Resume*) rendered in a crisp, mature Linear/Vercel-inspired dark UI—never juvenile or cluttered.

---

## 3. Functional Requirements — 10 Advanced Features

| ID | Feature | Functional Requirements |
|---|---|---|
| **FR-A1** | **Career Twin** | Maintain an evolving digital readiness representation aggregating profile depth, GitHub signals, ATS scores, coding accuracy, and interview rubrics. Support interactive **"What-If" Simulation** (e.g., *"Completing System Design + 15 Graph problems increases Target Role Readiness from 64% to 81%"*). |
| **FR-A2** | **AI Interview Memory** | Extract structured episodic memories after each interview (`weak_topics`, `recurring_habits`, `strong_stories`, `technical_misconceptions`) stored with `pgvector` embeddings. Automatically inject relevant past memory into future interviews and Assistant sessions; user can inspect, edit, or delete memory entries. |
| **FR-A3** | **Adaptive Interview Difficulty** | Track per-turn answer quality + engagement signals (conciseness, hedging, latency, technical depth) and dynamically adjust difficulty (`L1 Fundamental` → `L2 Applied` → `L3 Deep-Dive/Edge-Case` → `L4 Principal/System Trade-offs`) with transparent rationale in post-interview logs. |
| **FR-A4** | **GitHub Portfolio Analyzer** | Fetch public GitHub user/repo metadata (`REST/GraphQL API`): languages, commit cadence, README structure, tests/CI presence, and project complexity. Suggest verified project bullets to import into the Master Profile (requiring explicit user approval). |
| **FR-A5** | **Company Interview Preparation** | Maintain structured company prep packs (interview stages, rubric weights, engineering principles, curated/user-added question styles) and tailor mock interviews & study briefs to target companies. |
| **FR-A6** | **Job Description Decoder** | Parse raw JD text into structured intelligence: `must_have_skills`, `nice_to_have_skills`, `inferred_seniority`, `responsibilities`, `buzzword_translations`, `potential_red_flags` (e.g., conflicting seniority vs pay/expectations), and `culture_signals`. |
| **FR-A7** | **AI Application Copilot** | Generate tailored cover letters, recruiter cold emails/InMails, and custom application form answers ("Why this role?") strictly grounded in Master Profile facts + decoded JD, with tone controls and editable diff review. |
| **FR-A8** | **Multilingual Interview Preparation** | Support multi-language interview prompts, STT/TTS language selection (e.g., English, Hindi, Spanish, French, German, Japanese), translated/localized rubric feedback, and Unicode script-safe resume PDF rendering. |
| **FR-A9** | **Interview Replay** | Synchronized playback view pairing recorded audio (if user opted in) with timestamped turn-by-turn transcripts, difficulty tier tags, per-turn rubric scorecards, hesitation/latency markers, and AI-suggested **"Stronger Answer Rewrite"** grounded in user's own profile. |
| **FR-A10** | **Personalized Career Assistant** | Conversational sidebar/workspace copilot backed by tool-calling + RAG over the user's Career Twin, Interview Memory, Resumes, Roadmaps, and Applications—capable of answering career strategy questions and launching guided actions. |

---

## 4. Non-Functional Requirements (NFRs)

| Category | Target / Standard |
|---|---|
| **Performance** | REST CRUD p95 `< 250ms`; deterministic ATS analysis `< 500ms`; voice turn-to-first-audio `< 1.5s` (modular) / `< 700ms` (live API); frontend LCP `< 2.0s`. |
| **Scalability & Concurrency** | Stateless horizontal FastAPI workers; Redis-backed WebSocket pub/sub and async worker queue (`ARQ`) for heavy PDF/GitHub/AI batch jobs. |
| **Security** | JWT short-lived access + HttpOnly refresh tokens, Argon2id password hashing, strict `user_id` ownership scoping on all queries, rate limiting on AI/Judge0 endpoints, prompt-injection delimiters. |
| **Privacy & Compliance** | Voice audio recording **OFF by default** (explicit opt-in per session/preference); encryption at rest for stored keys/audio; one-click full JSON/ZIP export and cascading permanent account/artifact deletion. |
| **Observability** | End-to-end `x-trace-id` propagation (Frontend → FastAPI → AI Gateway → Worker), structured JSON logs with zero PII/resume/transcript bodies, optional OpenTelemetry OTLP export. |
| **Accessibility & UX** | WCAG 2.1 AA contrast across Dark and Light themes, keyboard-navigable sidebar/modals/editor, responsive layouts down to 375px mobile width. |
| **Maintainability** | Modular monolith boundaries, strict TypeScript + Python typing (`mypy` + `tsc`), >=80% backend core test coverage with offline mocked AI/Judge0 tests. |
