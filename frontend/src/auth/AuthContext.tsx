/**
 * Authentication state shared by the app: current user, login, logout, roles.
 * The token itself lives in the API client (localStorage).
 */
import { createContext, useContext, useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";
import {
  clearSession,
  getMe,
  getToken,
  login as loginRequest,
  setToken,
} from "../api/client";
import type { Role, User } from "../api/types";

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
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
    getMe()
      .then((current) => {
        if (active) setUser(current);
      })
      .catch(() => clearSession())
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      loading,
      login: async (email: string, password: string) => {
        const token = await loginRequest(email, password);
        setToken(token.access_token);
        setUser(await getMe());
      },
      logout: () => {
        clearSession();
        setUser(null);
      },
      hasRole: (...roles: Role[]) => user !== null && roles.includes(user.role),
    }),
    [user, loading],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return context;
}
