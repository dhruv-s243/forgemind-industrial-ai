import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api, clearTokens, getAccessToken, getRefreshToken, setTokens } from "../services/apiClient";
import type { TokenResponse, User } from "../types/api";

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  login: (usernameOrEmail: string, password: string) => Promise<void>;
  register: (payload: {
    email: string;
    username: string;
    full_name: string;
    password: string;
    department: string;
  }) => Promise<void>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
  hasPermission: (perm: string) => boolean;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState<boolean>(true);

  const refreshUser = useCallback(async () => {
    const token = getAccessToken();
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const res = await api.get<User>("/auth/me");
      setUser(res.data);
    } catch {
      clearTokens();
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refreshUser();
  }, [refreshUser]);

  const login = async (usernameOrEmail: string, password: string) => {
    const res = await api.post<TokenResponse>("/auth/login", {
      username_or_email: usernameOrEmail,
      password,
    });
    setTokens(res.data.access_token, res.data.refresh_token);
    setUser(res.data.user);
  };

  const register = async (payload: {
    email: string;
    username: string;
    full_name: string;
    password: string;
    department: string;
  }) => {
    await api.post("/auth/register", payload);
    await login(payload.username, payload.password);
  };

  const logout = async () => {
    const refresh = getRefreshToken();
    try {
      if (refresh) {
        await api.post("/auth/logout", { refresh_token: refresh });
      }
    } finally {
      clearTokens();
      setUser(null);
    }
  };

  const hasPermission = (perm: string): boolean => {
    if (!user) return false;
    return user.role === "admin" || user.permissions.includes(perm);
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout, refreshUser, hasPermission }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
