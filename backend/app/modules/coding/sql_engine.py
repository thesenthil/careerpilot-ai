"""Isolated in-memory SQLite 3.50+ read-only SQL Interview Practice Sandbox.

Security boundary:
1. Executes strictly in a fresh per-request ``:memory:`` SQLite database populated ONLY
   with synthetic practice tables (zero connection to CareerPilot PostgreSQL or files).
2. Enforces a pre-check blocking multi-statement input, DDL/DML, ``ATTACH``, ``PRAGMA``,
   and catalog tables (`sqlite_master`, `sqlite_schema`).
3. Registers ``conn.set_authorizer(...)`` permitting ONLY read-only SELECT/READ/FUNCTION/
   RECURSIVE opcodes while returning ``SQLITE_DENY`` for everything else.
4. Registers ``conn.set_progress_handler(...)`` to deterministically abort long-running
   or infinite recursive CTEs at ``sql_practice_timeout_ms``.
"""

from __future__ import annotations

import re
import sqlite3
import time
import uuid
from dataclasses import dataclass
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.exceptions import AppError, NotFoundError
from app.modules.coding.models import CodingActivityEvent, SQLChallenge
from app.modules.coding.schemas import (
    SQLChallengeDetailOut,
    SQLChallengeSummaryOut,
    SQLExecuteOut,
    SQLRevealOut,
)

# ---------------------------------------------------------------------------
# Synthetic Datasets (HR Corporate, Campus Academics, Retail Operations)
# ---------------------------------------------------------------------------

_HR_SCHEMA = """
CREATE TABLE departments (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    location TEXT NOT NULL
);
CREATE TABLE employees (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    department_id INTEGER,
    title TEXT NOT NULL,
    salary INTEGER NOT NULL,
    hire_year INTEGER NOT NULL,
    manager_id INTEGER
);
""".strip()

_HR_SEED = """
INSERT INTO departments VALUES
    (1, 'Engineering', 'Bengaluru'),
    (2, 'Data Science', 'Hyderabad'),
    (3, 'Product', 'Pune'),
    (4, 'Security', 'Remote');
INSERT INTO employees VALUES
    (101, 'Aarav', 1, 'Staff Engineer', 195000, 2021, NULL),
    (102, 'Diya', 1, 'Senior Engineer', 155000, 2022, 101),
    (103, 'Rohan', 1, 'Backend Engineer', 125000, 2023, 102),
    (104, 'Meera', 2, 'ML Lead', 180000, 2021, NULL),
    (105, 'Kabir', 2, 'Data Analyst', 110000, 2024, 104),
    (106, 'Neha', 3, 'Product Manager', 145000, 2022, NULL),
    (107, 'Vikram', 3, 'Associate PM', 98000, 2024, 106),
    (108, 'Zoya', NULL, 'Contractor', 92000, 2024, 101);
""".strip()

_CAMPUS_SCHEMA = """
CREATE TABLE students (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    branch TEXT NOT NULL,
    grad_year INTEGER NOT NULL
);
CREATE TABLE courses (
    id INTEGER PRIMARY KEY,
    code TEXT NOT NULL,
    title TEXT NOT NULL,
    credits INTEGER NOT NULL
);
CREATE TABLE enrollments (
    student_id INTEGER NOT NULL,
    course_id INTEGER NOT NULL,
    grade_points REAL NOT NULL,
    semester TEXT NOT NULL
);
""".strip()

_CAMPUS_SEED = """
INSERT INTO students VALUES
    (1, 'Ananya', 'CSE', 2026),
    (2, 'Siddharth', 'CSE', 2026),
    (3, 'Priya', 'ECE', 2026),
    (4, 'Karan', 'ECE', 2027),
    (5, 'Tanvi', 'IT', 2026);
INSERT INTO courses VALUES
    (10, 'CS301', 'Algorithms', 4),
    (11, 'CS302', 'Databases', 4),
    (12, 'CS303', 'Operating Systems', 3);
INSERT INTO enrollments VALUES
    (1, 10, 9.5, 'Fall'),
    (1, 11, 9.0, 'Fall'),
    (2, 10, 8.2, 'Fall'),
    (2, 11, 8.8, 'Fall'),
    (3, 10, 9.1, 'Fall'),
    (3, 12, 8.6, 'Fall'),
    (4, 12, 7.9, 'Fall');
""".strip()

_RETAIL_SCHEMA = """
CREATE TABLE customers (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    city TEXT NOT NULL,
    segment TEXT NOT NULL
);
CREATE TABLE products (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    unit_price INTEGER NOT NULL
);
CREATE TABLE orders (
    id INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    qty INTEGER NOT NULL,
    order_date TEXT NOT NULL,
    status TEXT NOT NULL
);
""".strip()

_RETAIL_SEED = """
INSERT INTO customers VALUES
    (1, 'Arjun', 'Mumbai', 'Enterprise'),
    (2, 'Sneha', 'Delhi', 'Growth'),
    (3, 'Dev', 'Bengaluru', 'Enterprise'),
    (4, 'Isha', 'Chennai', 'Starter');
INSERT INTO products VALUES
    (11, 'API Gateway', 'Cloud', 500),
    (12, 'Vector DB', 'Data', 350),
    (13, 'CI Runner', 'DevOps', 200);
INSERT INTO orders VALUES
    (1001, 1, 11, 2, '2026-01-05', 'completed'),
    (1002, 1, 12, 1, '2026-01-12', 'completed'),
    (1003, 2, 12, 3, '2026-01-18', 'completed'),
    (1004, 3, 11, 1, '2026-01-20', 'cancelled'),
    (1005, 3, 13, 4, '2026-02-02', 'completed'),
    (1006, 2, 13, 2, '2026-02-10', 'completed');
""".strip()


@dataclass(frozen=True)
class SQLChallengeSeed:
    slug: str
    title: str
    difficulty: str
    category: str
    dataset_key: str
    schema_sql: str
    seed_sql: str
    prompt_md: str
    expected_query_sql: str
    order_matters: bool
    hint_text: str
    explanation_md: str
    sort_order: int


SQL_CHALLENGE_SEEDS: list[SQLChallengeSeed] = [
    SQLChallengeSeed(
        slug="high-salary-engineers",
        title="High-Earning Engineering Staff",
        difficulty="easy",
        category="select_where",
        dataset_key="hr_corp",
        schema_sql=_HR_SCHEMA,
        seed_sql=_HR_SEED,
        prompt_md=(
            "Return `name` and `salary` of employees in `department_id = 1` earning at least "
            "`150000`, ordered by `salary` descending."
        ),
        expected_query_sql=(
            "SELECT name, salary FROM employees "
            "WHERE department_id = 1 AND salary >= 150000 ORDER BY salary DESC;"
        ),
        order_matters=True,
        hint_text="Filter both `department_id = 1` and `salary >= 150000`, then sort `DESC`.",
        explanation_md="Uses composite `WHERE` predicates and descending `ORDER BY`.",
        sort_order=1,
    ),
    SQLChallengeSeed(
        slug="top-three-salaries",
        title="Top Three Salaries Company-Wide",
        difficulty="easy",
        category="order_limit",
        dataset_key="hr_corp",
        schema_sql=_HR_SCHEMA,
        seed_sql=_HR_SEED,
        prompt_md="Return `name`, `title`, and `salary` for the top 3 highest-paid employees.",
        expected_query_sql=(
            "SELECT name, title, salary FROM employees ORDER BY salary DESC, id ASC LIMIT 3;"
        ),
        order_matters=True,
        hint_text="Combine `ORDER BY salary DESC` with `LIMIT 3`.",
        explanation_md="Deterministic tie-breaking on `id ASC` guarantees stable top-N rows.",
        sort_order=2,
    ),
    SQLChallengeSeed(
        slug="department-payroll-summary",
        title="Department Headcount & Avg Salary",
        difficulty="medium",
        category="aggregate_groupby",
        dataset_key="hr_corp",
        schema_sql=_HR_SCHEMA,
        seed_sql=_HR_SEED,
        prompt_md=(
            "For each assigned `department_id` (excluding NULL), return `department_id`, "
            "`headcount`, and `avg_salary` rounded to 1 decimal place (`ROUND(AVG(salary), 1)`), "
            "including only departments with `headcount >= 2`."
        ),
        expected_query_sql=(
            "SELECT department_id, COUNT(*) AS headcount, ROUND(AVG(salary), 1) AS avg_salary "
            "FROM employees WHERE department_id IS NOT NULL "
            "GROUP BY department_id HAVING COUNT(*) >= 2 ORDER BY department_id ASC;"
        ),
        order_matters=True,
        hint_text=(
            "Filter NULL departments in `WHERE` before `GROUP BY`, "
            "then filter groups in `HAVING`."
        ),
        explanation_md="Demonstrates `WHERE` vs `HAVING` evaluation order in SQL aggregation.",
        sort_order=3,
    ),
    SQLChallengeSeed(
        slug="employees-with-departments",
        title="Employees & Department Locations",
        difficulty="easy",
        category="joins",
        dataset_key="hr_corp",
        schema_sql=_HR_SCHEMA,
        seed_sql=_HR_SEED,
        prompt_md=(
            "List every employee's `name` alongside `department_name` (`departments.name`) using a "
            "`LEFT JOIN` so unassigned employees also appear (as NULL). Order by employee `name`."
        ),
        expected_query_sql=(
            "SELECT e.name, d.name AS department_name FROM employees e "
            "LEFT JOIN departments d ON e.department_id = d.id ORDER BY e.name ASC;"
        ),
        order_matters=True,
        hint_text="`LEFT JOIN departments d ON e.department_id = d.id` preserves contractors.",
        explanation_md="Left outer join keeps rows from the left table when FK is NULL.",
        sort_order=4,
    ),
    SQLChallengeSeed(
        slug="departments-without-staff",
        title="Unstaffed Departments Detection",
        difficulty="medium",
        category="joins",
        dataset_key="hr_corp",
        schema_sql=_HR_SCHEMA,
        seed_sql=_HR_SEED,
        prompt_md="Find the `name` of every department that currently has zero assigned employees.",
        expected_query_sql=(
            "SELECT d.name FROM departments d "
            "LEFT JOIN employees e ON d.id = e.department_id WHERE e.id IS NULL;"
        ),
        order_matters=False,
        hint_text="Use `LEFT JOIN employees` and filter `WHERE e.id IS NULL`.",
        explanation_md="Anti-join pattern finds parent rows with zero matching child records.",
        sort_order=5,
    ),
    SQLChallengeSeed(
        slug="employee-manager-pairs",
        title="Self-Join Reporting Hierarchy",
        difficulty="medium",
        category="joins",
        dataset_key="hr_corp",
        schema_sql=_HR_SCHEMA,
        seed_sql=_HR_SEED,
        prompt_md=(
            "Return `employee_name` and `manager_name` for every employee who reports to a "
            "manager, ordered by `employee_name`."
        ),
        expected_query_sql=(
            "SELECT e.name AS employee_name, m.name AS manager_name "
            "FROM employees e INNER JOIN employees m ON e.manager_id = m.id "
            "ORDER BY e.name ASC;"
        ),
        order_matters=True,
        hint_text="Join `employees e` against `employees m` on `e.manager_id = m.id`.",
        explanation_md="Classic self-join resolving manager foreign keys on the same table.",
        sort_order=6,
    ),
    SQLChallengeSeed(
        slug="above-dept-average-salary",
        title="Above Department Average Earners",
        difficulty="medium",
        category="subquery_cte",
        dataset_key="hr_corp",
        schema_sql=_HR_SCHEMA,
        seed_sql=_HR_SEED,
        prompt_md=(
            "Return `name` and `salary` of employees earning strictly more than their own "
            "department's average salary, ordered by `salary` descending."
        ),
        expected_query_sql=(
            "WITH dept_avg AS ("
            "SELECT department_id, AVG(salary) AS avg_sal FROM employees "
            "WHERE department_id IS NOT NULL GROUP BY department_id"
            ") "
            "SELECT e.name, e.salary FROM employees e "
            "JOIN dept_avg da ON e.department_id = da.department_id "
            "WHERE e.salary > da.avg_sal ORDER BY e.salary DESC;"
        ),
        order_matters=True,
        hint_text="Compute per-department average inside a `WITH dept_avg AS (...)` CTE first.",
        explanation_md="Readable CTE avoids correlated re-scans per employee row.",
        sort_order=7,
    ),
    SQLChallengeSeed(
        slug="salary-rank-per-department",
        title="Department Salary Ranking (Window)",
        difficulty="hard",
        category="window_functions",
        dataset_key="hr_corp",
        schema_sql=_HR_SCHEMA,
        seed_sql=_HR_SEED,
        prompt_md=(
            "For employees with a non-NULL `department_id`, return `department_id`, `name`, "
            "`salary`, and `dept_rank` computed via `DENSE_RANK() OVER (PARTITION BY department_id "
            "ORDER BY salary DESC)`, ordered by `department_id`, `dept_rank`, `name`."
        ),
        expected_query_sql=(
            "SELECT department_id, name, salary, "
            "DENSE_RANK() OVER (PARTITION BY department_id ORDER BY salary DESC) AS dept_rank "
            "FROM employees WHERE department_id IS NOT NULL "
            "ORDER BY department_id ASC, dept_rank ASC, name ASC;"
        ),
        order_matters=True,
        hint_text="Use `DENSE_RANK() OVER (PARTITION BY department_id ORDER BY salary DESC)`.",
        explanation_md="Window ranking retains individual rows while numbering within partitions.",
        sort_order=8,
    ),
    SQLChallengeSeed(
        slug="students-without-enrollments",
        title="Unenrolled Students Audit",
        difficulty="easy",
        category="joins",
        dataset_key="campus_acad",
        schema_sql=_CAMPUS_SCHEMA,
        seed_sql=_CAMPUS_SEED,
        prompt_md="Return `id` and `name` of students who have zero course enrollments.",
        expected_query_sql=(
            "SELECT s.id, s.name FROM students s "
            "LEFT JOIN enrollments e ON s.id = e.student_id WHERE e.student_id IS NULL;"
        ),
        order_matters=False,
        hint_text="`LEFT JOIN enrollments` and keep `WHERE e.student_id IS NULL`.",
        explanation_md="Identifies orphaned student rows lacking enrollment records.",
        sort_order=9,
    ),
    SQLChallengeSeed(
        slug="weighted-gpa-leaderboard",
        title="Weighted GPA Per Student",
        difficulty="hard",
        category="aggregate_groupby",
        dataset_key="campus_acad",
        schema_sql=_CAMPUS_SCHEMA,
        seed_sql=_CAMPUS_SEED,
        prompt_md=(
            "For enrolled students, compute `student_name` and `weighted_gpa` rounded to "
            "2 decimals (`ROUND(SUM(e.grade_points * c.credits) / SUM(c.credits), 2)`), "
            "ordered by `weighted_gpa` descending."
        ),
        expected_query_sql=(
            "SELECT s.name AS student_name, "
            "ROUND(SUM(e.grade_points * c.credits) / SUM(c.credits), 2) AS weighted_gpa "
            "FROM students s "
            "JOIN enrollments e ON s.id = e.student_id "
            "JOIN courses c ON e.course_id = c.id "
            "GROUP BY s.id, s.name ORDER BY weighted_gpa DESC, s.name ASC;"
        ),
        order_matters=True,
        hint_text=(
            "Join `students -> enrollments -> courses` then compute weighted sum over credits."
        ),
        explanation_md="Multi-table inner join with credit-weighted GPA aggregation.",
        sort_order=10,
    ),
    SQLChallengeSeed(
        slug="completed-revenue-by-city",
        title="Completed Revenue By Customer City",
        difficulty="medium",
        category="aggregate_groupby",
        dataset_key="retail_ops",
        schema_sql=_RETAIL_SCHEMA,
        seed_sql=_RETAIL_SEED,
        prompt_md=(
            "Return `city` and `revenue` (`SUM(o.qty * p.unit_price)`) across `completed` orders "
            "only, ordered by `revenue` descending."
        ),
        expected_query_sql=(
            "SELECT c.city, SUM(o.qty * p.unit_price) AS revenue "
            "FROM orders o "
            "JOIN customers c ON o.customer_id = c.id "
            "JOIN products p ON o.product_id = p.id "
            "WHERE o.status = 'completed' "
            "GROUP BY c.city ORDER BY revenue DESC;"
        ),
        order_matters=True,
        hint_text="Remember to exclude `cancelled` orders with `WHERE o.status = 'completed'`.",
        explanation_md="Joins customers & products while filtering order status accurately.",
        sort_order=11,
    ),
    SQLChallengeSeed(
        slug="cumulative-revenue-window",
        title="Cumulative Completed Revenue Trend",
        difficulty="hard",
        category="window_functions",
        dataset_key="retail_ops",
        schema_sql=_RETAIL_SCHEMA,
        seed_sql=_RETAIL_SEED,
        prompt_md=(
            "For `completed` orders sorted chronologically by `order_date, o.id`, return "
            "`order_date`, `line_total` (`o.qty * p.unit_price`), and cumulative `running_revenue` "
            "via a window `SUM(...) OVER (...)`."
        ),
        expected_query_sql=(
            "SELECT o.order_date, (o.qty * p.unit_price) AS line_total, "
            "SUM(o.qty * p.unit_price) OVER (ORDER BY o.order_date ASC, o.id ASC) "
            "AS running_revenue "
            "FROM orders o JOIN products p ON o.product_id = p.id "
            "WHERE o.status = 'completed' ORDER BY o.order_date ASC, o.id ASC;"
        ),
        order_matters=True,
        hint_text="Use `SUM(o.qty * p.unit_price) OVER (ORDER BY o.order_date ASC, o.id ASC)`.",
        explanation_md="Ordered window frame accumulates total revenue across dates.",
        sort_order=12,
    ),
]


# ---------------------------------------------------------------------------
# Strict In-Memory SQLite Sandbox Authorizer & Safety Validators
# ---------------------------------------------------------------------------

_ALLOWED_AUTHORIZER_ACTIONS = {
    sqlite3.SQLITE_SELECT,
    sqlite3.SQLITE_READ,
    sqlite3.SQLITE_FUNCTION,
    sqlite3.SQLITE_RECURSIVE,
}

_FORBIDDEN_FUNCTIONS = {
    "load_extension",
    "fts3_tokenizer",
    "sqlite_compileoption_get",
    "sqlite_compileoption_used",
    "sqlite_offset",
    "sqlite_source_id",
    "sqlite_version",
}

_FORBIDDEN_KEYWORDS_RE = re.compile(
    r"\b(attach|detach|pragma|vacuum|reindex|insert|update|delete|drop|alter|create|replace|"
    r"sqlite_master|sqlite_schema|sqlite_temp_master|sqlite_temp_schema|load_extension)\b",
    re.IGNORECASE,
)


def _strip_single_quotes(sql_text: str) -> str:
    """Remove string literals cleanly before keyword/semicolon inspection."""
    return re.sub(r"'(?:''|[^'])*'", "''", sql_text)


def _validate_read_only_query(query_sql: str) -> str | None:
    """Return error reason if query violates single-statement read-only rules."""
    cleaned = query_sql.strip()
    if not cleaned:
        return "Query cannot be empty."
    if cleaned.endswith(";"):
        cleaned = cleaned[:-1].strip()
    unquoted = _strip_single_quotes(cleaned)
    if ";" in unquoted:
        return "Only a single SELECT / WITH query statement is allowed per execution."
    lowered_head = unquoted.lstrip().lower()
    if not (lowered_head.startswith("select") or lowered_head.startswith("with")):
        return "Only read-only SELECT and WITH (CTE) queries are permitted."
    if match := _FORBIDDEN_KEYWORDS_RE.search(unquoted):
        return f"Blocked unsafe SQL keyword or catalog access: '{match.group(1)}'."
    return None


def _read_only_authorizer(
    action: int,
    arg1: str | None,
    arg2: str | None,
    db_name: str | None,
    trigger_name: str | None,
) -> int:
    _ = (db_name, trigger_name)
    if action not in _ALLOWED_AUTHORIZER_ACTIONS:
        return sqlite3.SQLITE_DENY
    if action == sqlite3.SQLITE_READ and arg1 and arg1.lower().startswith("sqlite_"):
        return sqlite3.SQLITE_DENY
    if action == sqlite3.SQLITE_FUNCTION and (arg2 or "").lower() in _FORBIDDEN_FUNCTIONS:
        return sqlite3.SQLITE_DENY
    return sqlite3.SQLITE_OK


def _canonical_cell(val: Any) -> Any:
    if isinstance(val, float):
        return round(val, 4)
    return val


def run_sqlite_sandbox_query(
    *,
    schema_sql: str,
    seed_sql: str,
    query_sql: str,
    timeout_ms: int = 1000,
    max_rows: int = 200,
) -> tuple[str, list[str], list[list[Any]], bool, float, str]:
    """Execute query in an isolated `:memory:` SQLite instance with authorizer + timeout.

    Returns ``(status, columns, rows, truncated, runtime_ms, error_message)``.
    """
    violation = _validate_read_only_query(query_sql)
    if violation is not None:
        return "security_blocked", [], [], False, 0.0, violation

    t0 = time.perf_counter()
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    try:
        conn.executescript(schema_sql + "\n" + seed_sql)
        deadline = time.perf_counter() + max(0.05, timeout_ms / 1000.0)

        def _progress_check() -> int:
            return 1 if time.perf_counter() > deadline else 0

        conn.set_progress_handler(_progress_check, 1000)
        conn.set_authorizer(_read_only_authorizer)
        cur = conn.cursor()
        try:
            cur.execute(query_sql.strip().rstrip(";"))
            cols = [desc[0] for desc in (cur.description or [])]
            fetched = cur.fetchmany(max_rows + 1)
            truncated = len(fetched) > max_rows
            rows = [[_canonical_cell(v) for v in row] for row in fetched[:max_rows]]
            elapsed = round((time.perf_counter() - t0) * 1000.0, 2)
            return "ok", cols, rows, truncated, elapsed, ""
        except sqlite3.OperationalError as exc:
            msg = str(exc)
            elapsed = round((time.perf_counter() - t0) * 1000.0, 2)
            if "interrupted" in msg.lower():
                return (
                    "query_timeout",
                    [],
                    [],
                    False,
                    elapsed,
                    f"Query exceeded {timeout_ms}ms limit.",
                )
            return "sql_error", [], [], False, elapsed, msg
        except sqlite3.DatabaseError as exc:
            msg = str(exc)
            elapsed = round((time.perf_counter() - t0) * 1000.0, 2)
            if "not authorized" in msg.lower():
                return "security_blocked", [], [], False, elapsed, f"Sandbox denied action: {msg}"
            return "sql_error", [], [], False, elapsed, msg
    finally:
        conn.close()


def _compare_sql_results(
    *,
    actual_cols: list[str],
    actual_rows: list[list[Any]],
    expected_cols: list[str],
    expected_rows: list[list[Any]],
    order_matters: bool,
) -> tuple[bool, str]:
    norm_actual_cols = [c.lower() for c in actual_cols]
    norm_expected_cols = [c.lower() for c in expected_cols]
    if norm_actual_cols != norm_expected_cols:
        return (
            False,
            f"Column mismatch: expected {expected_cols}, got {actual_cols}.",
        )
    if len(actual_rows) != len(expected_rows):
        return (
            False,
            f"Row count mismatch: expected {len(expected_rows)} rows, got {len(actual_rows)}.",
        )
    if order_matters:
        matched = actual_rows == expected_rows
        return matched, (
            "All columns, rows, and ordering match expected output!"
            if matched
            else "Row values or ORDER BY sequence do not match expected output."
        )
    actual_sorted = sorted(tuple(str(c) for c in r) for r in actual_rows)
    expected_sorted = sorted(tuple(str(c) for c in r) for r in expected_rows)
    matched = actual_sorted == expected_sorted
    return matched, (
        "All columns and result rows match expected output!"
        if matched
        else "Returned rows differ from expected dataset."
    )


async def ensure_sql_challenges_seeded(session: AsyncSession) -> None:
    """Idempotently populate the 12 isolated SQL practice challenges with expected outputs."""
    existing = set((await session.scalars(select(SQLChallenge.slug))).all())
    added = 0
    for seed in SQL_CHALLENGE_SEEDS:
        if seed.slug in existing:
            continue
        status_code, cols, rows, _, _, err = run_sqlite_sandbox_query(
            schema_sql=seed.schema_sql,
            seed_sql=seed.seed_sql,
            query_sql=seed.expected_query_sql,
            timeout_ms=2000,
            max_rows=500,
        )
        if status_code != "ok":
            raise RuntimeError(f"Broken seed query {seed.slug}: {err}")
        session.add(
            SQLChallenge(
                slug=seed.slug,
                title=seed.title,
                difficulty=seed.difficulty,
                category=seed.category,
                dataset_key=seed.dataset_key,
                schema_sql=seed.schema_sql,
                seed_sql=seed.seed_sql,
                prompt_md=seed.prompt_md,
                expected_query_sql=seed.expected_query_sql,
                expected_columns_json=cols,
                expected_rows_json=rows,
                order_matters=seed.order_matters,
                hint_text=seed.hint_text,
                explanation_md=seed.explanation_md,
                sort_order=seed.sort_order,
            )
        )
        added += 1
    if added > 0:
        await session.flush()


class SQLPracticeService:
    """Service layer orchestrating read-only SQL challenges and sandbox executions."""

    def __init__(self, session: AsyncSession, settings: Settings) -> None:
        self._session = session
        self._settings = settings

    async def list_challenges(self, *, category: str | None = None) -> list[SQLChallengeSummaryOut]:
        await ensure_sql_challenges_seeded(self._session)
        stmt = select(SQLChallenge).order_by(SQLChallenge.sort_order.asc())
        if category:
            stmt = stmt.where(SQLChallenge.category == category.strip().lower())
        rows = list((await self._session.scalars(stmt)).all())
        return [SQLChallengeSummaryOut.model_validate(r) for r in rows]

    async def get_challenge(self, *, challenge_id: uuid.UUID) -> SQLChallengeDetailOut:
        await ensure_sql_challenges_seeded(self._session)
        ch = await self._session.scalar(select(SQLChallenge).where(SQLChallenge.id == challenge_id))
        if ch is None:
            raise NotFoundError("SQL challenge not found.")
        return SQLChallengeDetailOut(
            id=ch.id,
            slug=ch.slug,
            title=ch.title,
            difficulty=ch.difficulty,
            category=ch.category,
            dataset_key=ch.dataset_key,
            schema_sql=ch.schema_sql,
            seed_preview_sql=ch.seed_sql,
            prompt_md=ch.prompt_md,
            expected_columns=list(ch.expected_columns_json or []),
            order_matters=ch.order_matters,
            hint_text=ch.hint_text,
        )

    async def execute_challenge(
        self, *, user_id: uuid.UUID, challenge_id: uuid.UUID, query_sql: str
    ) -> SQLExecuteOut:
        await ensure_sql_challenges_seeded(self._session)
        ch = await self._session.scalar(select(SQLChallenge).where(SQLChallenge.id == challenge_id))
        if ch is None:
            raise NotFoundError("SQL challenge not found.")

        status_code, cols, rows, truncated, runtime_ms, err = run_sqlite_sandbox_query(
            schema_sql=ch.schema_sql,
            seed_sql=ch.seed_sql,
            query_sql=query_sql,
            timeout_ms=self._settings.sql_practice_timeout_ms,
            max_rows=self._settings.sql_practice_max_rows,
        )
        if status_code != "ok":
            typed_status: Any = status_code
            return SQLExecuteOut(
                challenge_id=ch.id,
                status=typed_status,
                passed=False,
                columns=[],
                rows=[],
                row_count=0,
                truncated=False,
                runtime_ms=runtime_ms,
                feedback=err,
            )

        passed, msg = _compare_sql_results(
            actual_cols=cols,
            actual_rows=rows,
            expected_cols=list(ch.expected_columns_json or []),
            expected_rows=list(ch.expected_rows_json or []),
            order_matters=ch.order_matters,
        )
        self._session.add(
            CodingActivityEvent(
                user_id=user_id,
                event_type="sql_solved" if passed else "sql_executed",
                topic_slug="sql",
                language="sql",
                metadata_json={"challenge_slug": ch.slug, "passed": passed},
            )
        )
        await self._session.flush()
        return SQLExecuteOut(
            challenge_id=ch.id,
            status="passed" if passed else "wrong_result",
            passed=passed,
            columns=cols,
            rows=rows,
            row_count=len(rows),
            truncated=truncated,
            runtime_ms=runtime_ms,
            feedback=msg,
        )

    async def reveal_solution(
        self, *, challenge_id: uuid.UUID, confirm_reveal: bool = True
    ) -> SQLRevealOut:
        if not confirm_reveal:
            raise AppError(
                status_code=400,
                title="Confirmation Required",
                detail="Confirm reveal to view reference SQL solution.",
            )
        await ensure_sql_challenges_seeded(self._session)
        ch = await self._session.scalar(select(SQLChallenge).where(SQLChallenge.id == challenge_id))
        if ch is None:
            raise NotFoundError("SQL challenge not found.")
        return SQLRevealOut(
            challenge_id=ch.id,
            expected_query_sql=ch.expected_query_sql,
            explanation_md=ch.explanation_md,
        )
