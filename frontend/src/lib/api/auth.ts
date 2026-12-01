import { apiRequest, setStoredAccessToken } from "./client";
import type {
  AuthResponse,
  ConsentRecord,
  HealthStatus,
  PersonaType,
  ThemeType,
  User,
} from "./types";

export const authApi = {
  async health(): Promise<HealthStatus> {
    return apiRequest<HealthStatus>("/api/v1/health", { skipAuth: true });
  },

  async register(payload: {
    email: string;
    password: string;
    full_name: string;
    persona: PersonaType;
    preferred_language?: string;
  }): Promise<AuthResponse> {
    const res = await apiRequest<AuthResponse>("/api/v1/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
      skipAuth: true,
    });
    setStoredAccessToken(res.access_token);
    return res;
  },

  async login(payload: { email: string; password: string }): Promise<AuthResponse> {
    const res = await apiRequest<AuthResponse>("/api/v1/auth/login", {
      method: "POST",
      body: JSON.stringify(payload),
      skipAuth: true,
    });
    setStoredAccessToken(res.access_token);
    return res;
  },

  async logout(): Promise<void> {
    try {
      await apiRequest<void>("/api/v1/auth/logout", {
        method: "POST",
        keepalive: true,
        retryOn401: false,
      });
    } finally {
      setStoredAccessToken(null);
    }
  },

  async getMe(): Promise<User> {
    return apiRequest<User>("/api/v1/users/me");
  },

  async updateMe(payload: {
    full_name?: string;
    persona?: PersonaType;
    preferred_language?: string;
    theme_preference?: ThemeType;
  }): Promise<User> {
    return apiRequest<User>("/api/v1/users/me", {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },

  async listConsents(): Promise<ConsentRecord[]> {
    return apiRequest<ConsentRecord[]>("/api/v1/privacy/consents");
  },

  async updateConsent(payload: {
    consent_type: "voice_audio_recording" | "github_analysis" | "ai_processing";
    granted: boolean;
  }): Promise<ConsentRecord> {
    return apiRequest<ConsentRecord>("/api/v1/privacy/consents", {
      method: "PUT",
      body: JSON.stringify(payload),
    });
  },

  async aiStatus(): Promise<{
    provider: string;
    configured: boolean;
    fast_model: string;
    reasoning_model: string;
    ai_consent_granted: boolean;
  }> {
    return apiRequest("/api/v1/ai/status");
  },
};
