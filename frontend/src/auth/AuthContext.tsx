/**
 * Authentication state shared by the app: current user, login, register,
 * profile update, logout and roles. The token lives in `api/client.ts`.
 */
import { createContext, useContext, useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";
import { api } from "../api/generated-client";
import { SESSION_ENDED_EVENT, clearSession, getToken, setToken } from "../api/client";
import { ApiError, messageFromError } from "../api/errors";
import type { Role, User } from "../api/types";

export interface ProfileChanges {
  nom?: string;
  current_password?: string;
  new_password?: string;
}

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  /** Log in and return the user, so the caller can redirect by role. */
  login: (email: string, password: string) => Promise<User>;
  /** Create a citizen account, then log in. */
  register: (nom: string, email: string, password: string) => Promise<User>;
  updateProfile: (changes: ProfileChanges) => Promise<void>;
  logout: () => void;
  hasRole: (...roles: Role[]) => boolean;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  // Restore the session when a token is already stored.
  useEffect(() => {
    let active = true;
    if (!getToken()) {
      setLoading(false);
      return;
    }
    api
      .GET("/auth/me")
      .then(({ data }) => {
        if (!active) return;
        if (data) setUser(data);
        else clearSession();
      })
      .catch(() => {
        // Server unreachable: keep the token, the user can retry later.
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  // A 401 or a logout anywhere in the app ends the session here too.
  useEffect(() => {
    const onSessionEnded = () => setUser(null);
    window.addEventListener(SESSION_ENDED_EVENT, onSessionEnded);
    return () => window.removeEventListener(SESSION_ENDED_EVENT, onSessionEnded);
  }, []);

  const value = useMemo<AuthContextValue>(() => {
    async function login(email: string, password: string): Promise<User> {
      const { data, error } = await api.POST("/auth/login", { body: { email, password } });
      if (!data) throw new ApiError(messageFromError(error, "Connexion impossible."));
      setToken(data.access_token);
      const me = await api.GET("/auth/me");
      if (!me.data) {
        clearSession();
        throw new ApiError("Impossible de charger votre compte.");
      }
      setUser(me.data);
      return me.data;
    }

    return {
      user,
      loading,
      login,
      register: async (nom, email, password) => {
        const { error, response } = await api.POST("/auth/register", {
          body: { nom, email, password },
        });
        if (!response.ok) throw new ApiError(messageFromError(error, "Inscription impossible."));
        return login(email, password);
      },
      updateProfile: async (changes) => {
        const { data, error } = await api.PATCH("/auth/me", { body: changes });
        if (!data) throw new ApiError(messageFromError(error, "Mise à jour impossible."));
        setUser(data);
      },
      logout: () => clearSession(),
      hasRole: (...roles) => user !== null && roles.includes(user.role),
    };
  }, [user, loading]);

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return context;
}
