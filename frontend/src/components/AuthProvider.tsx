"use client";

import { createContext, useContext, useEffect, useState } from "react";
import { fetchApi, setSessionToken } from "@/lib/api";

interface AppUser {
  uid: string;
  email: string | null;
  name: string | null;
  picture: string | null;
  provider: "password" | "google";
}

interface AuthContextType {
  user: AppUser | null;
  loading: boolean;
  logout: () => Promise<void>;
  refresh: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType>({
  user: null,
  loading: true,
  logout: async () => {},
  refresh: async () => {},
});

async function fetchUser(): Promise<AppUser | null> {
  try {
    const res = await fetchApi("/auth/me");
    if (!res.ok) return null;
    const data = await res.json();
    if (!data?.uid) return null;
    return {
      uid: data.uid,
      email: data.email ?? null,
      name: data.name ?? null,
      picture: data.picture ?? null,
      provider: data.provider === "google" ? "google" : "password",
    };
  } catch (error) {
    console.error("Error fetching session:", error);
    return null;
  }
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<AppUser | null>(null);
  const [loading, setLoading] = useState(true);

  const refresh = async () => {
    const u = await fetchUser();
    setUser(u);
  };

  useEffect(() => {
    let cancelled = false;

    // Pick up a session token passed in the URL fragment from the OAuth flow.
    const hash = window.location.hash;
    if (hash.includes("session_token=")) {
      const token = hash.split("session_token=")[1].split("&")[0];
      setSessionToken(token);
      window.location.hash = "";
    }

    (async () => {
      const u = await fetchUser();
      if (!cancelled) {
        setUser(u);
        setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  const logout = async () => {
    try {
      await fetchApi("/auth/logout", { method: "POST" });
    } catch (error) {
      console.error("Logout failed:", error);
    }
    setSessionToken(null);
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, loading, logout, refresh }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);
