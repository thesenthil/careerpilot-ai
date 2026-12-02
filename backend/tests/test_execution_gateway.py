"""Tests for Phase 5A CodeExecutionGateway safety bounds, honesty, rate limits & runtimes."""

from __future__ import annotations

import uuid

import pytest
from app.adapters.execution.gateway import (
    ExecutionRequest,
    Judge0ExecutionGateway,
)
from app.api.v1.coding import get_execution_gateway
from app.core.config import Settings
from app.core.exceptions import AppError, RateLimitError, ServiceUnavailableError
from httpx import AsyncClient
from tests.fakes_execution import FakeCodeExecutionGateway
from tests.test_github_analyzer import _register


async def test_execution_gateway_disabled_honesty_and_endpoints(
    client: AsyncClient, test_settings: Settings
) -> None:
    headers = await _register(client, "exec5a@example.com")

    # 1. Default test settings keep code_execution_enabled=False -> truthful unavailable state
    rt_res = await client.get("/api/v1/coding/runtimes", headers=headers)
    assert rt_res.status_code == 200
    runtimes = rt_res.json()
    assert len(runtimes) == 6
    assert all(r["is_verified"] is False and r["is_available"] is False for r in runtimes)

    h_res = await client.get("/api/v1/coding/worker-health", headers=headers)
    assert h_res.status_code == 200
    health = h_res.json()
    assert health["execution_enabled"] is False
    assert health["worker_reachable"] is False
    assert "cgroup" in health["blocker_reason"].lower()

    # 2. Direct gateway execution raises 503 instead of mocking success or host eval
    gw = Judge0ExecutionGateway(test_settings)
    with pytest.raises(ServiceUnavailableError):
        await gw.execute(
            ExecutionRequest(
                user_id=uuid.uuid4(),
                language="python",
                source_code="print(1 + 1)",
            )
        )


async def test_execution_gateway_bounds_rate_limit_and_test_fake_override(
    client: AsyncClient, test_settings: Settings
) -> None:
    uid = uuid.uuid4()
    limited_settings = Settings(
        **{
            **test_settings.model_dump(),
            "code_execution_enabled": True,
            "judge0_base_url": "http://localhost:2358",
            "execution_max_source_bytes": 40,
            "execution_max_stdin_bytes": 20,
            "execution_rate_limit_per_minute": 2,
        }
    )
    gw = Judge0ExecutionGateway(limited_settings)

    # Reject empty, oversized source, and oversized stdin cleanly
    with pytest.raises(AppError) as empty_exc:
        await gw.execute(ExecutionRequest(user_id=uid, language="python", source_code="   "))
    assert empty_exc.value.status_code == 400

    with pytest.raises(AppError) as big_src:
        await gw.execute(
            ExecutionRequest(user_id=uid, language="python", source_code="x = 1\n" * 20)
        )
    assert big_src.value.status_code == 400

    with pytest.raises(AppError) as big_in:
        await gw.execute(
            ExecutionRequest(
                user_id=uid,
                language="python",
                source_code="print(1)",
                stdin="A" * 50,
            )
        )
    assert big_in.value.status_code == 400

    # Rate limit triggers after configured 2 attempts within window
    for _ in range(2):
        await gw._rate_limiter.check_and_consume(uid)
    with pytest.raises(RateLimitError):
        await gw._rate_limiter.check_and_consume(uid)

    # FastAPI dependency override cleanly swaps in FakeCodeExecutionGateway inside tests
    app = client._transport.app  # type: ignore[attr-defined]
    app.dependency_overrides[get_execution_gateway] = lambda: FakeCodeExecutionGateway(
        available_languages={"python", "cpp"}
    )
    headers = await _register(client, "exec5a-fake@example.com")
    fake_rt = await client.get("/api/v1/coding/runtimes", headers=headers)
    assert fake_rt.status_code == 200
    by_lang = {r["language"]: r["is_verified"] for r in fake_rt.json()}
    assert by_lang["python"] is True
    assert by_lang["java"] is False
    app.dependency_overrides.pop(get_execution_gateway, None)
