import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// The API runs on port 8000 (Docker Compose or local uvicorn).
export default defineConfig({
  plugins: [react()],
  server: {
    host: "127.0.0.1",
    port: 5173,
    proxy: {
      "/health": "http://127.0.0.1:8000",
      "/openapi.json": "http://127.0.0.1:8000",
      "/docs": "http://127.0.0.1:8000",
    },
  },
});
