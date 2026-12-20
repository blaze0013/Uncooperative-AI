import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

const env = (
  globalThis as { process?: { env?: Record<string, string | undefined> } }
).process?.env;
const apiBase =
  env?.VITE_API_BASE || `http://127.0.0.1:${env?.BACKEND_PORT ?? "8000"}`;
const wsBase = apiBase.replace(/^http/, "ws");

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      "/api": apiBase,
      "/ws": { target: wsBase, ws: true },
    },
  },
});
