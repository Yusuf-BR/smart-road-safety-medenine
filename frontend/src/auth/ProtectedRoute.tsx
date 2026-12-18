/** Route guard: needs a session, and optionally one of the given roles. */
import { Navigate, useLocation } from "react-router-dom";
import type { ReactNode } from "react";
import type { Role } from "../api/types";
import { useAuth } from "./AuthContext";

interface ProtectedRouteProps {
  roles?: Role[];
  children: ReactNode;
}

export function ProtectedRoute({ roles, children }: ProtectedRouteProps) {
  const { user, loading, hasRole } = useAuth();
  const location = useLocation();

  if (loading) {
    return <p>Chargement…</p>;
  }
  if (user === null) {
    // Remember where the user wanted to go, to come back after login.
    return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  }
  if (roles !== undefined && !hasRole(...roles)) {
    return (
      <p role="alert" className="form-error">
        Accès refusé : votre rôle ne permet pas d'ouvrir cette page.
      </p>
    );
  }
  return <>{children}</>;
}
