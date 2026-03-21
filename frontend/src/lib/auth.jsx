import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { apiRequest } from "./api";

const AuthContext = createContext(null);

const TOKEN_KEY = "s2a-bio-access-token";
const REFRESH_KEY = "s2a-bio-refresh-token";
const USER_KEY = "s2a-bio-user";

function loadStoredAuth() {
  try {
    const token = localStorage.getItem(TOKEN_KEY);
    const user = JSON.parse(localStorage.getItem(USER_KEY) || "null");
    if (token && user) return { token, user };
  } catch { /* ignore corrupt data */ }
  return null;
}

function persistAuth({ access_token, refresh_token, user }) {
  localStorage.setItem(TOKEN_KEY, access_token);
  localStorage.setItem(REFRESH_KEY, refresh_token);
  localStorage.setItem(USER_KEY, JSON.stringify(user));
}

function clearAuth() {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(REFRESH_KEY);
  localStorage.removeItem(USER_KEY);
}

export function AuthProvider({ children }) {
  const [state, setState] = useState(() => {
    const stored = loadStoredAuth();
    return stored
      ? { user: stored.user, token: stored.token, loading: false }
      : { user: null, token: null, loading: false };
  });

  const login = useCallback(async (email, password) => {
    const data = await apiRequest("/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password }),
    });
    persistAuth(data);
    setState({ user: data.user, token: data.access_token, loading: false });
    return data;
  }, []);

  const register = useCallback(async (fields) => {
    const data = await apiRequest("/auth/register", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(fields),
    });
    persistAuth(data);
    setState({ user: data.user, token: data.access_token, loading: false });
    return data;
  }, []);

  const logout = useCallback(() => {
    clearAuth();
    setState({ user: null, token: null, loading: false });
  }, []);

  const value = useMemo(
    () => ({ ...state, login, register, logout }),
    [state, login, register, logout],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
