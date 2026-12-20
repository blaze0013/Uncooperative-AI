import { defineConfig } from "@playwright/test";
import { existsSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";

const e2eDbPath =
  process.env.E2E_DB_PATH ||
  join(tmpdir(), `inquisitor_e2e_${process.pid}.db`);
process.env.E2E_DB_PATH = e2eDbPath;

const venvPython = resolve("..", ".venv", "Scripts", "python.exe");
const pythonBin = existsSync(venvPython) ? venvPython : "python";

export default defineConfig({
  testDir: "./e2e",
  workers: 1,
  timeout: 45000,
  globalSetup: "./e2e/globalSetup.ts",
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
      command: `"${pythonBin}" -m uvicorn app.main:app --app-dir backend --port 8100`,
      cwd: "..",
      url: "http://127.0.0.1:8100/api/health",
      reuseExistingServer: false,
      env: {
        DATABASE_PATH: e2eDbPath,
        DB_PATH: e2eDbPath,
        LLM_PROVIDER: "mock",
        FRONTEND_ORIGIN: "http://localhost:5273",
      },
    },
    {
      command: "npm run dev -- --port 5273 --strictPort",
      url: "http://localhost:5273",
      reuseExistingServer: false,
      env: {
        BACKEND_PORT: "8100",
      },
    },
  ],
  reporter: "list",
});
