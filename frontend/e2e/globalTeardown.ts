import { rmSync } from "node:fs";

export default async function globalTeardown() {
  const dbPath = process.env.E2E_DB_PATH;
  if (!dbPath) return;
  for (const suffix of ["", "-wal", "-shm"]) {
    try {
      rmSync(`${dbPath}${suffix}`, { force: true });
    } catch {
      // On Windows, webServer may still hold the SQLite file until Playwright exits;
      // scripts/e2e.ps1 also cleans up E2E_DB_PATH after the process exits.
    }
  }
}
