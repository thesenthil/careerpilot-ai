import { describe, expect, it, vi } from "vitest";
import { ApiError, apiRequest } from "@/lib/api/client";

describe("apiRequest client", () => {
  it("propagates x-trace-id header and parses RFC 7807 errors", async () => {
    const fetchMock = vi.fn().mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          type: "https://careerpilot.ai/errors/conflict",
          title: "Conflict",
          status: 409,
          detail: "An account with this email already exists.",
          trace_id: "trace-server-999",
        }),
        { status: 409, headers: { "Content-Type": "application/json" } }
      )
    );
    vi.stubGlobal("fetch", fetchMock);

    await expect(
      apiRequest("/api/v1/auth/register", { method: "POST", skipAuth: true })
    ).rejects.toMatchObject({
      name: "ApiError",
      status: 409,
      traceId: "trace-server-999",
      message: "An account with this email already exists.",
    } satisfies Partial<ApiError>);

    const [, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    const headers = init.headers as Record<string, string>;
    expect(headers["x-trace-id"]).toBeTruthy();

    vi.unstubAllGlobals();
  });
});
