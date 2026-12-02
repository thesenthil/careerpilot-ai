"""Dedicated Phase 5G Security, Sandbox Boundary & Anti-Abuse Test Suite."""

from __future__ import annotations

import uuid

from app.modules.coding.sql_engine import run_sqlite_sandbox_query
from httpx import AsyncClient
from tests.test_github_analyzer import _register


async def test_phase5g_security_auth_size_caps_idor_and_sql_isolation(
    client: AsyncClient,
) -> None:
    # 1. All coding endpoints enforce JWT auth (401 without token)
    for path in [
        "/api/v1/coding/worker-health",
        "/api/v1/coding/problems",
        "/api/v1/coding/sql/challenges",
        "/api/v1/coding/placement/tracks",
        "/api/v1/coding/assessments",
        "/api/v1/coding/analytics",
    ]:
        assert (await client.get(path)).status_code == 401

    headers_a = await _register(client, "sec5-a@example.com")
    headers_b = await _register(client, "sec5-b@example.com")

    prob_res = await client.get("/api/v1/coding/problems?limit=5", headers=headers_a)
    prob_id = prob_res.json()["items"][0]["id"]

    # 2. Oversized source code (>65,536 chars) & custom stdin (>32,768 chars) rejected cleanly
    huge_code = "a = 1\n" * 12_000  # > 72,000 bytes
    huge_stdin = "x" * 35_000
    assert (
        await client.post(
            f"/api/v1/coding/problems/{prob_id}/run",
            headers=headers_a,
            json={"mode": "custom", "language": "python", "source_code": huge_code},
        )
    ).status_code == 422
    assert (
        await client.post(
            f"/api/v1/coding/problems/{prob_id}/run",
            headers=headers_a,
            json={
                "mode": "custom",
                "language": "python",
                "source_code": "print(1)",
                "custom_stdin": huge_stdin,
            },
        )
    ).status_code == 422

    # 3. Drafts & reviews & hints strict IDOR isolation across users
    await client.put(
        f"/api/v1/coding/problems/{prob_id}/draft",
        headers=headers_a,
        json={"language": "python", "source_code": "# user A private code", "custom_stdin": "abc"},
    )
    det_b = (await client.get(f"/api/v1/coding/problems/{prob_id}", headers=headers_b)).json()
    assert det_b["drafts"] == []

    # Invalid nonexistent UUID returns clean 404 (not 500)
    missing_id = str(uuid.uuid4())
    assert (
        await client.get(f"/api/v1/coding/submissions/{missing_id}", headers=headers_a)
    ).status_code == 404

    # 4. Direct unit boundary tests on isolated :memory: SQLite authorizer
    schema = "CREATE TABLE t (id INTEGER PRIMARY KEY, secret TEXT);"
    seed = "INSERT INTO t VALUES (1, 'ok');"
    for malicious in [
        "INSERT INTO t VALUES (2, 'x')",
        "UPDATE t SET secret = 'pwn'",
        "DELETE FROM t",
        "ALTER TABLE t ADD COLUMN x INT",
        "DROP TABLE t",
        "ATTACH DATABASE ':memory:' AS pwn",
        "PRAGMA database_list",
        "SELECT load_extension('evil.so')",
        "SELECT name FROM sqlite_master",
        "SELECT name FROM sqlite_temp_schema",
        "SELECT 1; DROP TABLE t",
        "",
    ]:
        status_code, _, _, _, _, _ = run_sqlite_sandbox_query(
            schema_sql=schema, seed_sql=seed, query_sql=malicious, timeout_ms=500
        )
        assert status_code == "security_blocked", f"Malicious SQL was not blocked: {malicious}"

    # Verify legitimate recursive CTE works cleanly within timeout, infinite aggregate stops cleanly
    ok_cte, cols, rows, _, _, _ = run_sqlite_sandbox_query(
        schema_sql=schema,
        seed_sql=seed,
        query_sql=(
            "WITH RECURSIVE c(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM c WHERE n < 5) "
            "SELECT n FROM c"
        ),
        timeout_ms=500,
    )
    assert ok_cte == "ok"
    assert cols == ["n"]
    assert len(rows) == 5

    loop_status, _, _, _, _, _ = run_sqlite_sandbox_query(
        schema_sql=schema,
        seed_sql=seed,
        query_sql=(
            "WITH RECURSIVE inf(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM inf) "
            "SELECT COUNT(*) FROM inf"
        ),
        timeout_ms=250,
    )
    assert loop_status == "query_timeout"
