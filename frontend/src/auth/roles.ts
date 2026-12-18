import type { Role } from "../api/types";

export const ROLE_LABELS: Record<Role, string> = {
  admin: "Administrateur",
  responsable: "Responsable",
  citoyen: "Citoyen",
};

/**
 * Landing page after login, per role.
 * Update these as the pages are built (map for all, then for example
 * "/dashboard" for responsable and admin).
 */
export const ROLE_HOME: Record<Role, string> = {
  admin: "/",
  responsable: "/",
  citoyen: "/",
};
