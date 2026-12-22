import { defineConfig } from "@playwright/test";
import { resolve } from "node:path";

const root = process.env.ALPHASCOPE_BACKEND_ROOT ?? resolve("..");
const python = process.env.ALPHASCOPE_PYTHON ?? resolve(root, process.platform === "win32" ? ".venv/Scripts/python.exe" : ".venv/bin/python");
const controls = process.env.ALPHASCOPE_FIXTURE_CONTROLS;
if (!controls) throw new Error("Use npm run test:browser to create isolated fixtures.");

export default defineConfig({
  testDir: "e2e",
  timeout: 100_000,
  expect: { timeout: 12_000 },
  workers: 1,
  fullyParallel: false,
  reporter: "list",
  use: {
    baseURL: "http://127.0.0.1:3000",
    channel: process.env.ALPHASCOPE_BROWSER_CHANNEL || (process.platform === "win32" ? "msedge" : "chromium"),
    viewport: { width: 1440, height: 960 },
    trace: "retain-on-failure",
    serviceWorkers: "block",
    acceptDownloads: true,
    reducedMotion: "reduce",
  },
  webServer: [
    {
      command: '"' + python + '" -B -m examples.local_frontend_fixture --controls "' + controls + '"',
      cwd: root, url: "http://127.0.0.1:8000/api/health", timeout: 30_000, reuseExistingServer: false,
    },
    { command: "npm run start", url: "http://127.0.0.1:3000/", timeout: 45_000, reuseExistingServer: false },
  ],
});
