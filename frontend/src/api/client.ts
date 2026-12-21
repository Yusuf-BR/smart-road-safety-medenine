/**
 * Session storage for the API client.
 *
 * The Bearer token lives in localStorage. `generated-client.ts` attaches it to
 * every request and calls `clearSession()` on a 401. Requests themselves go
 * through `api` from `generated-client.ts`, never through fetch by hand.
 */
const TOKEN_KEY = "srs_token";

/** Fired when the session ends (logout or 401), so the UI can react. */
export const SESSION_ENDED_EVENT = "srs:session-ended";

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string): void {
  localStorage.setItem(TOKEN_KEY, token);
}

/** Forget the token (logout, or a 401 from the API) and tell the UI. */
export function clearSession(): void {
  localStorage.removeItem(TOKEN_KEY);
  window.dispatchEvent(new Event(SESSION_ENDED_EVENT));
}
