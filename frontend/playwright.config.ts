import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "./e2e",
  workers: 1,
  timeout: 45000,
  use: {
    baseURL: process.env.PLAYWRIGHT_BASE_URL || "http://localhost:5173",
    channel: "msedge",
    viewport: { width: 1440, height: 1100 },
    headless: true,
    trace: "retain-on-failure",
  },
  reporter: "list",
});
