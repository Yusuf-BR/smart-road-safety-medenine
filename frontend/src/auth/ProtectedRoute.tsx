/** Route guard: needs a session, and optionally one of the given roles. */
import { Navigate } from "react-router-dom";
import type { ReactNode } from "react";
import type { Role } from "../api/types";
import { useAuth } from "./AuthContext";

interface ProtectedRouteProps {
  roles?: Role[];
  children: ReactNode;
}

export function ProtectedRoute({ roles, children }: ProtectedRouteProps) {
  const { user, loading, hasRole } = useAuth();

  if (loading) {
    return <p>Chargement…</p>;
  }
  if (user === null) {
    return <Navigate to="/login" replace />;
  }
  if (roles !== undefined && !hasRole(...roles)) {
    return (
      <p role="alert">
        Accès refusé : votre rôle ne permet pas d'ouvrir cette page.
      </p>
    );
  }
  return <>{children}</>;
}
