"""Tests for Phase 5E Isolated SQL Practice Sandbox & Campus Placement Tracks."""

from __future__ import annotations

from httpx import AsyncClient
from tests.test_github_analyzer import _register


async def test_sql_practice_sandbox_isolation_timeout_and_judging(client: AsyncClient) -> None:
    headers = await _register(client, "sql-learner@example.com")

    ch_res = await client.get("/api/v1/coding/sql/challenges", headers=headers)
    assert ch_res.status_code == 200
    challenges = ch_res.json()
    assert len(challenges) == 12
    assert "expected_query_sql" not in ch_res.text

    easy = next(c for c in challenges if c["slug"] == "high-salary-engineers")
    window = next(c for c in challenges if c["slug"] == "salary-rank-per-department")

    detail = await client.get(f"/api/v1/coding/sql/challenges/{easy['id']}", headers=headers)
    assert detail.status_code == 200
    assert "CREATE TABLE employees" in detail.json()["schema_sql"]
    assert "expected_query_sql" not in detail.text

    # 1. Passing SQL query
    ok = await client.post(
        f"/api/v1/coding/sql/challenges/{easy['id']}/execute",
        headers=headers,
        json={
            "query_sql": (
                "SELECT name, salary FROM employees "
                "WHERE department_id = 1 AND salary >= 150000 ORDER BY salary DESC;"
            )
        },
    )
    assert ok.status_code == 200
    assert ok.json()["passed"] is True
    assert ok.json()["status"] == "passed"
    assert ok.json()["columns"] == ["name", "salary"]
    assert ok.json()["rows"][0] == ["Aarav", 195000]

    # 2. Window function challenge execution (SQLite 3.50 supports DENSE_RANK cleanly)
    win_ok = await client.post(
        f"/api/v1/coding/sql/challenges/{window['id']}/execute",
        headers=headers,
        json={
            "query_sql": (
                "SELECT department_id, name, salary, "
                "DENSE_RANK() OVER (PARTITION BY department_id ORDER BY salary DESC) AS dept_rank "
                "FROM employees WHERE department_id IS NOT NULL "
                "ORDER BY department_id ASC, dept_rank ASC, name ASC"
            )
        },
    )
    assert win_ok.status_code == 200
    assert win_ok.json()["passed"] is True

    # 3. Wrong output comparison gives actionable feedback
    wrong = await client.post(
        f"/api/v1/coding/sql/challenges/{easy['id']}/execute",
        headers=headers,
        json={"query_sql": "SELECT name FROM employees LIMIT 1"},
    )
    assert wrong.status_code == 200
    assert wrong.json()["passed"] is False
    assert wrong.json()["status"] == "wrong_result"

    # 4. Security blocks: DDL, DML, ATTACH, PRAGMA, catalog metadata, multi-statement
    for bad_sql in [
        "DROP TABLE employees",
        "DELETE FROM employees",
        "ATTACH DATABASE 'evil.db' AS evil",
        "PRAGMA table_info(employees)",
        "SELECT * FROM sqlite_master",
        "SELECT name FROM employees; DROP TABLE departments;",
    ]:
        blocked = await client.post(
            f"/api/v1/coding/sql/challenges/{easy['id']}/execute",
            headers=headers,
            json={"query_sql": bad_sql},
        )
        assert blocked.status_code == 200
        assert blocked.json()["passed"] is False
        assert blocked.json()["status"] == "security_blocked"

    # 5. Infinite CTE timeout guard (non-yielding aggregate triggers progress handler interrupt)
    cte_loop = await client.post(
        f"/api/v1/coding/sql/challenges/{easy['id']}/execute",
        headers=headers,
        json={
            "query_sql": (
                "WITH RECURSIVE inf(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM inf) "
                "SELECT COUNT(*) FROM inf"
            )
        },
    )
    assert cte_loop.status_code == 200
    assert cte_loop.json()["passed"] is False
    assert cte_loop.json()["status"] in {"query_timeout", "sql_error"}

    # 6. Explicit learning reveal
    rev = await client.post(
        f"/api/v1/coding/sql/challenges/{easy['id']}/reveal?confirm_reveal=true",
        headers=headers,
    )
    assert rev.status_code == 200
    assert "SELECT name, salary FROM employees" in rev.json()["expected_query_sql"]


async def test_campus_placement_tracks_and_evaluation(client: AsyncClient) -> None:
    headers = await _register(client, "placement-learner@example.com")
    tr_res = await client.get("/api/v1/coding/placement/tracks", headers=headers)
    assert tr_res.status_code == 200
    tracks = tr_res.json()
    assert len(tracks) == 13
    assert all("no affiliation" in t["disclaimer"].lower() for t in tracks)

    detail_res = await client.get("/api/v1/coding/placement/tracks/tcs-nqt-prep", headers=headers)
    assert detail_res.status_code == 200
    detail = detail_res.json()
    assert len(detail["questions"]) == 4
    assert "correct_index" not in detail_res.text

    # Answer questions cleanly (two correct indices for verification + one wrong)
    q_list = detail["questions"]
    answers = [{"question_id": q["id"], "selected_index": 2} for q in q_list]
    ev_res = await client.post(
        "/api/v1/coding/placement/tracks/tcs-nqt-prep/evaluate",
        headers=headers,
        json={"answers": answers},
    )
    assert ev_res.status_code == 200
    ev = ev_res.json()
    assert ev["total_answered"] == 4
    assert ev["correct_count"] == 2
    assert ev["score_pct"] == 50.0
    assert all(r["explanation_md"] for r in ev["results"])
