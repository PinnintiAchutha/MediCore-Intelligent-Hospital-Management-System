import React, { createContext, useContext, useEffect, useState } from "react";
import { api } from "../api/client";
import type { User } from "../types";

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string, mfaCode?: string) => Promise<User>;
  register: (payload: {
    email: string;
    password: string;
    first_name: string;
    last_name: string;
    phone?: string;
    hospital?: string;
  }) => Promise<User>;
  logout: () => Promise<void>;
  refreshProfile: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(() => {
    const raw = localStorage.getItem("medicore_user");
    return raw ? JSON.parse(raw) : null;
  });
  const [loading, setLoading] = useState<boolean>(true);

  const refreshProfile = async () => {
    const token = localStorage.getItem("medicore_access");
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const res = await api.get<User>("/auth/me/");
      setUser(res.data);
      localStorage.setItem("medicore_user", JSON.stringify(res.data));
    } catch {
      localStorage.removeItem("medicore_access");
      localStorage.removeItem("medicore_refresh");
      localStorage.removeItem("medicore_user");
      setUser(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refreshProfile();
  }, []);

  const login = async (email: string, password: string, mfaCode?: string): Promise<User> => {
    const res = await api.post("/auth/login/", {
      email,
      password,
      mfa_code: mfaCode || "",
    });
    localStorage.setItem("medicore_access", res.data.access);
    localStorage.setItem("medicore_refresh", res.data.refresh);
    localStorage.setItem("medicore_user", JSON.stringify(res.data.user));
    setUser(res.data.user);
    return res.data.user;
  };

  const register = async (payload: {
    email: string;
    password: string;
    first_name: string;
    last_name: string;
    phone?: string;
    hospital?: string;
  }): Promise<User> => {
    const res = await api.post("/auth/register/", payload);
    localStorage.setItem("medicore_access", res.data.access);
    localStorage.setItem("medicore_refresh", res.data.refresh);
    localStorage.setItem("medicore_user", JSON.stringify(res.data.user));
    setUser(res.data.user);
    return res.data.user;
  };

  const logout = async () => {
    const refresh = localStorage.getItem("medicore_refresh");
    try {
      await api.post("/auth/logout/", { refresh });
    } catch {
      // Ignore logout network error
    }
    localStorage.removeItem("medicore_access");
    localStorage.removeItem("medicore_refresh");
    localStorage.removeItem("medicore_user");
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout, refreshProfile }}>
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return ctx;
}
