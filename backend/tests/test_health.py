"""Health check and trace-id middleware tests."""

from httpx import AsyncClient


async def test_health_returns_ok_and_echoes_trace_id(client: AsyncClient) -> None:
    response = await client.get("/api/v1/health", headers={"x-trace-id": "trace-health-123"})
    assert response.status_code == 200
    assert response.headers["x-trace-id"] == "trace-health-123"
    body = response.json()
    assert body["status"] == "ok"
    assert body["database"] == "connected"
    assert body["ai_provider"] == "gemini"
    assert body["ai_configured"] is False
