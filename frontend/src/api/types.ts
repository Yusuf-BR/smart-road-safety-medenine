/** Types of the API contract. They mirror the FastAPI OpenAPI schema. */

export type Role = "admin" | "responsable" | "citoyen";

export interface Health {
  status: string;
  database: string;
  app: string;
  version: string;
}

/** A user as returned by the API. Never contains password data. */
export interface User {
  id: number;
  nom: string;
  email: string;
  role: Role;
  actif: boolean;
  date_creation: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
}
