/**
 * Typed API client generated from `docs/openapi.json`.
 *
 * The types come from `./generated.ts` (openapi-typescript); the runtime comes
 * from `openapi-fetch`. Regenerate after a backend API change:
 *
 *   npm run generate:api
 *
 * Usage:
 *   const { data, error } = await api.GET("/segments", {
 *     params: { query: { layer: "score_risque", route: "RN1" } },
 *   });
 */
import createClient from "openapi-fetch";
import { clearSession, getToken } from "./client";
import type { paths } from "./generated";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

export const api = createClient<paths>({ baseUrl: API_BASE_URL });

api.use({
  onRequest({ request }) {
    const token = getToken();
    if (token) request.headers.set("Authorization", `Bearer ${token}`);
    return request;
  },
  onResponse({ response }) {
    if (response.status === 401) clearSession();
    return response;
  },
});
