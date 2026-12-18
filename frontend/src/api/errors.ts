/** Turn an API error body into a French message that can be shown to the user. */

const NETWORK_MESSAGE = "Impossible de joindre le serveur. Vérifiez votre connexion.";
const VALIDATION_MESSAGE = "Certains champs sont invalides. Vérifiez le formulaire.";
const GENERIC_MESSAGE = "Une erreur est survenue. Réessayez.";

/** The API answers {detail: "message en français"}; a 422 gives a list instead. */
export function messageFromError(error: unknown, fallback: string = GENERIC_MESSAGE): string {
  if (typeof error === "object" && error !== null && "detail" in error) {
    const detail = (error as { detail?: unknown }).detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail)) return VALIDATION_MESSAGE;
  }
  return fallback;
}

/** Message for an exception thrown by fetch (server down, no network). */
export function messageFromException(exception: unknown): string {
  if (exception instanceof ApiError) return exception.message;
  return NETWORK_MESSAGE;
}

/** Error carrying a message that is already safe to display. */
export class ApiError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "ApiError";
  }
}
