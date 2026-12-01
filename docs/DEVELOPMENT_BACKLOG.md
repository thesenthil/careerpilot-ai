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

## 3. Phase 4 Planned Foundations (Preparing Phase 5 & Phase 7 Reuse)

- Reusable Normalized Skill Taxonomy & Alias Engine (`core` / `learning` module) prepared for Phase 5 Coding Assessment & Phase 6 Interview Memory tags.
- Reusable Study / Progress Event Interfaces prepared cleanly without premature Phase 7 full XP/badge gamification.
