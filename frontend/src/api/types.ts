/** Types of the API contract. They mirror the FastAPI OpenAPI schema. */

export interface Health {
  status: string;
  database: string;
  app: string;
  version: string;
}
