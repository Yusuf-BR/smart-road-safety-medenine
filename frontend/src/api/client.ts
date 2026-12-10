/**
 * Typed API client.
 *
 * Endpoints mirror the FastAPI OpenAPI schema (http://localhost:8000/openapi.json).
 * Only /health exists in the foundation; regenerate the types from the schema
 * as soon as the other routes land.
 */
import type { Health } from "./types";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

async function request<T>(path: string): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`);
  if (!response.ok) {
    throw new ApiError(`API ${path} failed (${response.status})`, response.status);
  }
  return (await response.json()) as T;
}

export function getHealth(): Promise<Health> {
  return request<Health>("/health");
}
