import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { apiRequest, getAuthToken, setAuthToken } from "../api/client";
import { useTheme } from "./ThemeContext";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const { setTheme } = useTheme();

  const fetchMe = useCallback(async () => {
    const token = getAuthToken();
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const profile = await apiRequest("/api/auth/me");
      setUser(profile);
      if (profile.theme_preference) {
        setTheme(profile.theme_preference);
      }
    } catch {
      setAuthToken(null);
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, [setTheme]);

  useEffect(() => {
    fetchMe();
  }, [fetchMe]);

  const login = async (email, password) => {
    const res = await apiRequest("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
    setAuthToken(res.access_token);
    setUser(res.user);
    if (res.user?.theme_preference) {
      setTheme(res.user.theme_preference);
    }
    return res.user;
  };

  const register = async (payload) => {
    const res = await apiRequest("/api/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    setAuthToken(res.access_token);
    setUser(res.user);
    return res.user;
  };

  const logout = async () => {
    try {
      await apiRequest("/api/auth/logout", { method: "POST" });
    } catch {
      // Ignore network/token errors on logout
    } finally {
      setAuthToken(null);
      setUser(null);
    }
  };

  const updateProfile = async (payload) => {
    const updated = await apiRequest("/api/auth/profile", {
      method: "PUT",
      body: JSON.stringify(payload),
    });
    setUser(updated);
    if (updated?.theme_preference) {
      setTheme(updated.theme_preference);
    }
    return updated;
  };

  return (
    <AuthContext.Provider
      value={{ user, loading, login, register, logout, updateProfile, refreshUser: fetchMe }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}

