/** Types of the API contract, derived from the generated OpenAPI types. */
import type { components } from "./generated";

export type User = components["schemas"]["UserPublic"];
export type Role = User["role"];

export type Layer = components["schemas"]["LayerOut"];
export type RouteItem = components["schemas"]["RouteOut"];
export type SegmentCollection = components["schemas"]["SegmentCollection"];
export type SegmentProps = components["schemas"]["SegmentProperties"];
export type SegmentDetail = components["schemas"]["SegmentDetailOut"];
export type Methodology = components["schemas"]["MethodologyOut"];
