/** Types of the API contract, derived from the generated OpenAPI types. */
import type { components } from "./generated";

export type User = components["schemas"]["UserPublic"];
export type Role = User["role"];
