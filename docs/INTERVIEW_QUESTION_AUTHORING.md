# Interview Question Bank Authoring & Company Packs Guide (Phase 6A–6D)

> **Catalog Seeders:** `backend/app/modules/interviews/catalog/` & `backend/app/modules/interviews/company_packs.py`

---

## 1. Curated Clean-Room Bank Standards

- **Current Catalog Size:** `310` original quality-reviewed interview questions organized across `31` categories (`python`, `java`, `javascript`, `typescript`, `react`, `nextjs`, `nodejs`, `fastapi`, `sql`, `dbms`, `operating_systems`, `computer_networks`, `oop`, `data_structures`, `algorithms`, `rest_apis`, `git_github`, `docker`, `cloud_fundamentals`, `cybersecurity`, `ai`, `machine_learning`, `data_science`, `data_analytics`, `generative_ai`, `system_design`, `hr`, `behavioral`, `communication`, `projects`, `campus_placement`).
- **Required Fields per Question:** `slug`, `category_slug`, `topic`, `question_type`, `difficulty` (`easy`/`medium`/`hard`), `experience_level`, `relevant_roles`, `prompt_md`, `follow_up_prompts`, `expected_concepts`, `common_mistakes`, `educational_explanation`, `example_answer`, linked `EvaluationRubric` (`dimensions_json`, `hidden_answer_key_notes`, `is_hidden_during_assessment`), and version tracking (`InterviewQuestionVersion`).
- **Clean-Room Rule:** All prompts, rubrics, and sample outlines are 100% original educational authoring. Never copy proprietary question dumps from commercial platforms.

## 2. Custom User-Authored Prompts

Users can add personalized custom questions via `POST /api/v1/interviews/questions/custom` (`owner_user_id = current_user.id`), strictly scoped so one candidate's custom prep prompts remain invisible to all other users.

## 3. Company Preparation Packs (`13` Curated Profiles)

- `company_packs.py` maintains `13` role/industry-aligned preparation packs spanning product engineering, backend SaaS, campus IT placement, fintech, frontend, data/ML, cloud, and startup full-stack tracks.
- Every pack cites **verified official public careers/engineering pages** (`verified_date`) and carries an explicit **non-affiliation & no-leaked-questions disclaimer** noting that topics reflect publicly documented engineering expectations rather than confidential employer question banks.
