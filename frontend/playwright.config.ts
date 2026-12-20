import { defineConfig } from "@playwright/test";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";

const e2eDbPath =
  process.env.E2E_DB_PATH ||
  join(tmpdir(), `inquisitor_e2e_${process.pid}.db`);
process.env.E2E_DB_PATH = e2eDbPath;

const venvPython = resolve("..", ".venv", "Scripts", "python.exe");

export default defineConfig({
  testDir: "./e2e",
  workers: 1,
  timeout: 45000,
  globalTeardown: "./e2e/globalTeardown.ts",
  use: {
    baseURL: "http://localhost:5273",
    channel: "msedge",
    viewport: { width: 1440, height: 1100 },
    headless: true,
    trace: "retain-on-failure",
  },
  webServer: [
    {
      command: `"${venvPython}" -m uvicorn app.main:app --app-dir backend --port 8100`,
      cwd: "..",
      port: 8100,
      reuseExistingServer: false,
      env: {
        DATABASE_PATH: e2eDbPath,
        DB_PATH: e2eDbPath,
        LLM_PROVIDER: "mock",
        FRONTEND_ORIGIN: "http://localhost:5273",
      },
    },
    {
      command: "npm run dev -- --port 5273",
      port: 5273,
      reuseExistingServer: false,
      env: {
        VITE_API_BASE: "http://127.0.0.1:8100",
      },
    },
  ],
  reporter: "list",
});
