"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { useTheme } from "@/components/providers/theme-provider";
import { authApi } from "@/lib/api/auth";
import { getStoredAccessToken, setStoredAccessToken } from "@/lib/api/client";
import type { PersonaType, User } from "@/lib/api/types";

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<User>;
  register: (payload: {
    email: string;
    password: string;
    full_name: string;
    persona: PersonaType;
  }) => Promise<User>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const { setTheme } = useTheme();
  const setThemeRef = useRef(setTheme);
  setThemeRef.current = setTheme;

  const loadUser = useCallback(async () => {
    const token = getStoredAccessToken();
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const me = await authApi.getMe();
      setUser(me);
      let explicitSaved: string | null = null;
      try {
        explicitSaved = window.localStorage.getItem("careerpilot_theme");
      } catch {
        explicitSaved = null;
      }
      if (!explicitSaved && (me.theme_preference === "dark" || me.theme_preference === "light")) {
        setThemeRef.current(me.theme_preference);
      }
    } catch {
      setStoredAccessToken(null);
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadUser();
  }, [loadUser]);

  const login = useCallback(
    async (email: string, password: string) => {
      const res = await authApi.login({ email, password });
      setUser(res.user);
      if (
        res.user.theme_preference === "dark" ||
        res.user.theme_preference === "light"
      ) {
        setTheme(res.user.theme_preference);
      }
      return res.user;
    },
    [setTheme]
  );

  const register = useCallback(
    async (payload: {
      email: string;
      password: string;
      full_name: string;
      persona: PersonaType;
    }) => {
      const res = await authApi.register(payload);
      setUser(res.user);
      return res.user;
    },
    []
  );

  const logout = useCallback(async () => {
    await authApi.logout();
    setUser(null);
  }, []);

  return (
    <AuthContext.Provider
      value={{ user, loading, login, register, logout, refreshUser: loadUser }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return ctx;
}
