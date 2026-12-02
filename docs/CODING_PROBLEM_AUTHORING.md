# Coding Problem Authoring & Verification Standards — CareerPilot AI

---

## 1. Original Content & License Compliance
- All 63 curated problems in `backend/app/modules/coding/catalog/` use original scenario framing, I/O contracts, constraints, hints, editorials, and test suites.
- **Zero proprietary problem text or hidden tests** are copied from LeetCode, HackerRank, CodeSignal, or GeeksforGeeks.
- Copyleft JS snippets (`TheAlgorithms/JavaScript`, GPL-3.0) and VisuAlgo client code are strictly excluded.

---

## 2. Required Problem Anatomy
Every problem record requires:
1. Unique `slug`, clear `title`, `difficulty` (`easy` | `medium` | `hard`), `primary_topic_slug`, and `topic_tags`.
2. Markdown statement, explicit line-based `stdin`/`stdout` formats, numerical constraints, expected Time/Space complexities.
3. At least **2 public examples** with step-by-step explanations and at least **3 hidden edge-case tests** (`>= 5` total test cases per problem).
4. Per-language stdin/stdout scaffolds across all 6 configured runtimes (`python`, `javascript`, `typescript`, `java`, `c`, `cpp`).
5. **5-level Socratic hint ladder** (Level 1 concept -> Level 2 algorithm direction -> Level 3 pseudocode -> Level 4 detailed guide -> Level 5 reveal cue) + editorial + verified reference solution.

---

## 3. Verification Harness (`verify_problem_catalog.py`)
Running `backend/.venv/Scripts/python.exe backend/scripts/verify_problem_catalog.py` executes every curated problem's Python reference solution against all `315` (`63 × 5`) public and hidden test cases and verifies zero missing topics across all `21` canonical categories. AI-generated draft exercises enter `unverified_draft` status and must pass isolated sandbox verification before gaining `is_assessment_eligible = true`.
