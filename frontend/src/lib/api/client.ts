import type { AuthResponse, ProblemDetails } from "./types";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || "http://localhost:8000";

const TOKEN_STORAGE_KEY = "careerpilot_access_token";

export class ApiError extends Error {
  status: number;
  traceId?: string;
  problem?: ProblemDetails;

  constructor(message: string, status: number, traceId?: string, problem?: ProblemDetails) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.traceId = traceId;
    this.problem = problem;
  }
}

export function getStoredAccessToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(TOKEN_STORAGE_KEY);
}

export function setStoredAccessToken(token: string | null): void {
  if (typeof window === "undefined") return;
  if (token) {
    window.localStorage.setItem(TOKEN_STORAGE_KEY, token);
  } else {
    window.localStorage.removeItem(TOKEN_STORAGE_KEY);
  }
}

function generateTraceId(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  return `cp-${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

let refreshPromise: Promise<string | null> | null = null;

async function attemptTokenRefresh(): Promise<string | null> {
  if (refreshPromise) return refreshPromise;
  refreshPromise = (async () => {
    try {
      const res = await fetch(`${API_BASE_URL}/api/v1/auth/refresh`, {
        method: "POST",
        credentials: "include",
        headers: {
          "Content-Type": "application/json",
          "x-trace-id": generateTraceId(),
        },
      });
      if (!res.ok) {
        setStoredAccessToken(null);
        return null;
      }
      const data = (await res.json()) as AuthResponse;
      setStoredAccessToken(data.access_token);
      return data.access_token;
    } catch {
      return null;
    } finally {
      refreshPromise = null;
    }
  })();
  return refreshPromise;
}

export interface RequestOptions extends Omit<RequestInit, "headers"> {
  headers?: Record<string, string>;
  skipAuth?: boolean;
  retryOn401?: boolean;
}

export async function apiRequest<T>(
  path: string,
  options: RequestOptions = {}
): Promise<T> {
  const traceId = generateTraceId();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    "x-trace-id": traceId,
    ...(options.headers || {}),
  };

  if (!options.skipAuth) {
    const token = getStoredAccessToken();
    if (token) {
      headers.Authorization = `Bearer ${token}`;
    }
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
    credentials: "include",
  });

  if (
    response.status === 401 &&
    !options.skipAuth &&
    options.retryOn401 !== false
  ) {
    const newToken = await attemptTokenRefresh();
    if (newToken) {
      return apiRequest<T>(path, { ...options, retryOn401: false });
    }
  }

  if (!response.ok) {
    let problem: ProblemDetails | undefined;
    try {
      problem = (await response.json()) as ProblemDetails;
    } catch {
      problem = undefined;
    }
    throw new ApiError(
      problem?.detail || `Request failed with status ${response.status}`,
      response.status,
      problem?.trace_id || response.headers.get("x-trace-id") || traceId,
      problem
    );
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return (await response.json()) as T;
}

export async function apiUpload<T>(
  path: string,
  formData: FormData,
  retryOn401 = true
): Promise<T> {
  const traceId = generateTraceId();
  const headers: Record<string, string> = {
    "x-trace-id": traceId,
  };
  const token = getStoredAccessToken();
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    method: "POST",
    body: formData,
    headers,
    credentials: "include",
  });

  if (response.status === 401 && retryOn401) {
    const newToken = await attemptTokenRefresh();
    if (newToken) {
      return apiUpload<T>(path, formData, false);
    }
  }

  if (!response.ok) {
    let problem: ProblemDetails | undefined;
    try {
      problem = (await response.json()) as ProblemDetails;
    } catch {
      problem = undefined;
    }
    throw new ApiError(
      problem?.detail || `Upload failed with status ${response.status}`,
      response.status,
      problem?.trace_id || response.headers.get("x-trace-id") || traceId,
      problem
    );
  }

  return (await response.json()) as T;
}

export interface BinaryDownloadResult {
  blob: Blob;
  filename: string;
  headers: Headers;
}

export async function apiDownload(
  path: string,
  fallbackFilename: string,
  method: "POST" | "GET" = "POST",
  retryOn401 = true
): Promise<BinaryDownloadResult> {
  const traceId = generateTraceId();
  const headers: Record<string, string> = {
    "x-trace-id": traceId,
  };
  const token = getStoredAccessToken();
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    method,
    headers,
    credentials: "include",
  });

  if (response.status === 401 && retryOn401) {
    const newToken = await attemptTokenRefresh();
    if (newToken) {
      return apiDownload(path, fallbackFilename, method, false);
    }
  }

  if (!response.ok) {
    let problem: ProblemDetails | undefined;
    try {
      problem = (await response.json()) as ProblemDetails;
    } catch {
      problem = undefined;
    }
    throw new ApiError(
      problem?.detail || `Download failed with status ${response.status}`,
      response.status,
      problem?.trace_id || response.headers.get("x-trace-id") || traceId,
      problem
    );
  }

  const disposition = response.headers.get("content-disposition") || "";
  const nameMatch = disposition.match(/filename="?([^"]+)"?/i);
  const filename = nameMatch?.[1] || fallbackFilename;
  const blob = await response.blob();
  return { blob, filename, headers: response.headers };
}
