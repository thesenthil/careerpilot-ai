"""Tests for Phase 5B 63-Problem Catalog, Hidden-Test Safety, Drafts, Judging & IDOR."""

from __future__ import annotations

from app.adapters.execution.gateway import ExecutionResult
from app.api.v1.coding import get_execution_gateway
from app.modules.coding.judge import compare_outputs
from httpx import AsyncClient
from tests.fakes_execution import FakeCodeExecutionGateway
from tests.test_github_analyzer import _register


async def test_catalog_seeding_hidden_test_confidentiality_and_drafts(
    client: AsyncClient,
) -> None:
    headers_a = await _register(client, "coding-lib-a@example.com")

    # 1. Verify all 21 topics & all 63 problems seed cleanly
    topics_res = await client.get("/api/v1/coding/topics", headers=headers_a)
    assert topics_res.status_code == 200
    topics = topics_res.json()
    assert len(topics) == 21
    assert all(t["total_problems"] == 3 for t in topics)

    probs_res = await client.get("/api/v1/coding/problems?limit=100", headers=headers_a)
    assert probs_res.status_code == 200
    probs_data = probs_res.json()
    assert probs_data["total"] == 63
    assert len(probs_data["items"]) == 63

    # Filter by difficulty & topic
    dp_hard = await client.get(
        "/api/v1/coding/problems?topic=dp&difficulty=hard", headers=headers_a
    )
    assert dp_hard.status_code == 200
    assert dp_hard.json()["total"] == 1
    target_id = dp_hard.json()["items"][0]["id"]

    # 2. Detail strictly strips hidden test inputs/outputs and reference solutions
    detail_res = await client.get(f"/api/v1/coding/problems/{target_id}", headers=headers_a)
    assert detail_res.status_code == 200
    detail = detail_res.json()
    assert len(detail["starters_by_language"]) == 6
    assert len(detail["public_test_cases"]) == 2
    assert detail["hidden_test_count"] == 3
    assert len(detail["hints_level1_to_4"]) == 4
    assert "editorial_md" not in detail
    assert "python_solution" not in detail
    detail_text = detail_res.text
    assert "kitten" not in detail_text  # Hidden test input #4 on edit-distance-strings

    # 3. Reveal endpoint enforces confirm_reveal=True then returns reference & editorial
    bad_rev = await client.post(
        f"/api/v1/coding/problems/{target_id}/reveal",
        headers=headers_a,
        json={"confirm_reveal": False},
    )
    assert bad_rev.status_code == 400
    ok_rev = await client.post(
        f"/api/v1/coding/problems/{target_id}/reveal",
        headers=headers_a,
        json={"confirm_reveal": True, "language": "python"},
    )
    assert ok_rev.status_code == 200
    assert len(ok_rev.json()["full_hints"]) == 5
    assert "Levenshtein" in ok_rev.json()["editorial_md"]

    # 4. Draft autosave, restore on GET detail, and reset
    save_res = await client.put(
        f"/api/v1/coding/problems/{target_id}/draft",
        headers=headers_a,
        json={"language": "python", "source_code": "# saved code", "custom_stdin": "ab\ncd"},
    )
    assert save_res.status_code == 200
    detail2 = await client.get(f"/api/v1/coding/problems/{target_id}", headers=headers_a)
    assert len(detail2.json()["drafts"]) == 1
    assert detail2.json()["drafts"][0]["source_code"] == "# saved code"

    del_draft = await client.delete(
        f"/api/v1/coding/problems/{target_id}/draft?language=python", headers=headers_a
    )
    assert del_draft.status_code == 204
    detail3 = await client.get(f"/api/v1/coding/problems/{target_id}", headers=headers_a)
    assert detail3.json()["drafts"] == []


async def test_judging_comparators_honest_503_verdicts_and_idor(client: AsyncClient) -> None:
    assert compare_outputs(actual="1  2 \n 3 ", expected="1 2\n3", mode="normalized_whitespace")
    assert not compare_outputs(actual="1 2 ", expected="1 2", mode="exact")
    assert compare_outputs(actual="3.14159", expected="3.1415905", mode="float_tolerance")
    assert compare_outputs(
        actual="3.14159", expected="3.14158", mode="float_tolerance", float_tolerance=1e-4
    )
    assert compare_outputs(actual="b\na", expected="a\nb", mode="unordered_tokens")

    headers_a = await _register(client, "judge-a@example.com")
    headers_b = await _register(client, "judge-b@example.com")

    prob_res = await client.get(
        "/api/v1/coding/problems?topic=arrays&difficulty=easy", headers=headers_a
    )
    prob_id = prob_res.json()["items"][0]["id"]
    detail = (await client.get(f"/api/v1/coding/problems/{prob_id}", headers=headers_a)).json()
    pub_expected = [tc["expected_output"] for tc in detail["public_test_cases"]]

    # 1. Without verified worker, /run and /submit honestly fail with 503 (never fake output!)
    off_run = await client.post(
        f"/api/v1/coding/problems/{prob_id}/run",
        headers=headers_a,
        json={"mode": "public", "language": "python", "source_code": "print(3)"},
    )
    assert off_run.status_code == 503

    # 2. Override with FakeCodeExecutionGateway inside test suite
    app = client._transport.app  # type: ignore[attr-defined]
    rev = (
        await client.post(
            f"/api/v1/coding/problems/{prob_id}/reveal",
            headers=headers_a,
            json={"confirm_reveal": True, "language": "python"},
        )
    ).json()
    assert rev["source_code"]

    # Simulate exact matching outputs across all 5 cases -> Accepted
    canned_accept = [
        ExecutionResult(
            status="accepted",
            stdout=pub_expected[0],
            stderr="",
            compile_output="",
            exit_code=0,
            runtime_ms=11.0,
            memory_kb=8192,
            worker_provider="fake_test",
        ),
        ExecutionResult(
            status="accepted",
            stdout=pub_expected[1],
            stderr="",
            compile_output="",
            exit_code=0,
            runtime_ms=12.0,
            memory_kb=8192,
            worker_provider="fake_test",
        ),
        # 3 hidden test passes with exact outputs from equilibrium-energy-pivot ("0", "-1", "2")
        ExecutionResult(
            status="accepted",
            stdout="0\n",
            stderr="",
            compile_output="",
            exit_code=0,
            runtime_ms=10.0,
            memory_kb=8192,
            worker_provider="fake_test",
        ),
        ExecutionResult(
            status="accepted",
            stdout="-1\n",
            stderr="",
            compile_output="",
            exit_code=0,
            runtime_ms=10.0,
            memory_kb=8192,
            worker_provider="fake_test",
        ),
        ExecutionResult(
            status="accepted",
            stdout="2\n",
            stderr="",
            compile_output="",
            exit_code=0,
            runtime_ms=10.0,
            memory_kb=8192,
            worker_provider="fake_test",
        ),
    ]
    app.dependency_overrides[get_execution_gateway] = lambda: FakeCodeExecutionGateway(
        canned_results=canned_accept
    )
    sub_res = await client.post(
        f"/api/v1/coding/problems/{prob_id}/submit",
        headers=headers_a,
        json={"language": "python", "source_code": rev["source_code"]},
    )
    assert sub_res.status_code == 201, sub_res.text
    sub = sub_res.json()
    assert sub["status"] == "accepted"
    assert len(sub["public_results_json"]) == 2
    assert sub["hidden_passed_count"] == 3
    assert sub["hidden_total_count"] == 3
    # Ensure hidden inputs ("42") never appear inside public results
    assert "42" not in str(sub["public_results_json"])

    # Simulate compilation error stopping fast & TLE verdict cleanly
    app.dependency_overrides[get_execution_gateway] = lambda: FakeCodeExecutionGateway(
        canned_results=[
            ExecutionResult(
                status="compilation_error",
                stdout="",
                stderr="",
                compile_output="Main.java:5: error: ';' expected",
                exit_code=1,
                runtime_ms=None,
                memory_kb=None,
                worker_provider="fake_test",
            )
        ]
    )
    ce_res = await client.post(
        f"/api/v1/coding/problems/{prob_id}/submit",
        headers=headers_a,
        json={"language": "java", "source_code": "class Main {}"},
    )
    assert ce_res.status_code == 201
    assert ce_res.json()["status"] == "compilation_error"
    assert "';' expected" in ce_res.json()["compile_error"]

    # 3. Cross-user IDOR protection on submissions
    assert (
        await client.get(f"/api/v1/coding/submissions/{sub['id']}", headers=headers_b)
    ).status_code == 404
    assert (
        await client.delete(f"/api/v1/coding/submissions/{sub['id']}", headers=headers_b)
    ).status_code == 404
    assert (
        await client.delete(f"/api/v1/coding/submissions/{sub['id']}", headers=headers_a)
    ).status_code == 204

    app.dependency_overrides.pop(get_execution_gateway, None)
