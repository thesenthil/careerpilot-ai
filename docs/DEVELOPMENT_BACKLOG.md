# Development Backlog — CareerPilot AI

> **Last Audited:** 2026-12-02 (Transition from Phase 3 `7a0aea3` to Phase 4)

This living document tracks partially implemented features, deferred enhancements, and non-blocking backlog items identified while comparing delivered functionality against phase specifications.

---

## 1. Phase 1–2 Backlog (Deferred / Non-Blocking)

| Item | Current Status | Priority | Target Phase |
|---|---|---|---|
| **Redis ARQ Async Worker Queue** | Sync async handlers & TTL caches implemented; background ARQ worker queue not yet activated | Low | Phase 8 |
| **Email Verification / SMTP Reset** | Auth + JWT rotation + logout + privacy controls live; outbound SMTP verification optional for dev | Low | Phase 8 |
| **Multi-Locale Translated UI (`en`, `hi`, etc.)** | Language preference persisted cleanly per user; full i18n string extraction deferred | Low | Phase 6 / 8 |

---

## 2. Phase 3 Backlog Audit (vs. Delivered Functionality)

Delivered in full across `8f8aed9` → `7a0aea3`: Manual & SSRF-safe URL JD import (`url_importer.py`), deterministic + hybrid Gemini JD Decoder (`DecodedJDAI`), live public job discovery adapters (`Remotive`, `Arbeitnow`, `Greenhouse`, `Lever`), `all-MiniLM-L6-v2` + PostgreSQL `pgvector` HNSW hybrid matching + compare + recommendations, AI Application Copilot (all 6 formats + Truth Guard + version lineage + PDF/DOCX export), and Smart Application Tracker (Kanban + Table + audit history + analytics + CSV formula-safe export + linked `document_count` fix).

| Item | Delivery Status | Priority | Rationale / Plan |
|---|---|---|---|
| **Optional Paid External Aggregators (Adzuna / JSearch)** | Partial / Config-only | Low | Deferred intentionally to respect zero-paid-service policy unless user supplies credentials. |
| **Authenticated Job Board OAuth / Cookie Scraping** | Out of Scope | N/A | Intentionally excluded to respect external platform ToS and zero-CAPTCHA/bypass policy; users paste or import public URLs safely. |
| **Copilot Screening Q&A / Essay Memory Bank** | Partial | Medium | Copilot handles 6 structured documents cleanly; reusable screening-question answer pairs can enrich Phase 7 Career Twin / Assistant. |
| **Email/Calendar Reminder Notifications for Follow-ups** | Partial (Dates stored + KPI counted) | Low | Follow-up & interview dates are tracked and surfaced on Analytics strip; background reminder emails deferred to Phase 8 worker/notifications. |

---

## 3. Phase 4 Delivery Audit & Reusable Foundations

Delivered in full across `95d85d5` → `phase-4g-complete`:
- **GitHub Portfolio Intelligence & Reviewer:** Public profile & bounded repository inspector (`GitHubClient`), prompt-injection scrubbing & PAT redaction, 9-category portfolio rubric, 4-tier evidence citations, and explicit-approval Master Profile import (`0` unapproved skill/bullet claims).
- **Hybrid Skill Gap Analyzer & Taxonomy:** 9-category canonical skill taxonomy & alias resolver (`backend/app/modules/skills/taxonomy.py`) + PostgreSQL `pgvector` HNSW index, 5 evidence states, prerequisite DAG, multi-JD frequency weighting, formula transparency (`0.65 * coverage + 0.20 * verified_ratio + 0.15 * semantic`), and Recharts/Tree views.
- **Personalized Adaptive Learning Roadmap & Resource/Project Engine:** Budget-constrained prerequisite scheduler across 6 learning modes, 14 curated free learning resources (including NPTEL/SWAYAM), SSRF-safe broken-link reporting, AI original project recommendations, approval-gated adaptive schedule updates preserving completed work (`v1 -> v2`), Markdown export, and server-side activity logging.

| Item | Delivery Status | Priority | Rationale / Plan |
|---|---|---|---|
| **Private GitHub Repo OAuth Sync** | Intentionally Excluded | Low | Private repos are explicitly blocked (`403`) until/unless user grants explicit OAuth scope in a future opt-in integration. |
| **External Course Completion Webhooks (LTI)** | Out of Scope | Low | Self-paced task/resource completion is tracked internally and explicitly marked as non-mastery effort only; Phase 5 Coding & Phase 6 Mock Interviews verify actual competence. |
| **Shared Taxonomy & Progress Events** | Complete | High | Ready for direct reuse by Phase 5 Coding Interview Prep, Phase 6 Interview Memory tags, and Phase 7 Career Twin / Gamification. |
