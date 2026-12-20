import { rmSync } from "node:fs";

export default async function globalSetup() {
  const dbPath = process.env.E2E_DB_PATH;
  if (!dbPath) return;
  for (const suffix of ["", "-wal", "-shm"]) {
    try {
      rmSync(`${dbPath}${suffix}`, { force: true });
    } catch {
      // On Windows, Playwright starts webServer before globalSetup, so uvicorn
      // may already hold the newly-created temp DB file open.
    }
  }
}
