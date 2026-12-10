import { defineConfig } from "@playwright/test";
import { fileURLToPath } from "node:url";
const root = fileURLToPath(new URL("../", import.meta.url));
export default defineConfig({
  testDir: "./tests",
  workers: 1,
  retries: 0,
  timeout: 30000,
  reporter: "list",
  use: {
    baseURL: "http://127.0.0.1:8899",
    viewport: { width: 1440, height: 1100 },
    reducedMotion: "reduce",
    launchOptions: { chromiumSandbox: true },
  },
  webServer: {
    command:
      ".venv/bin/python -m auditpilot --port 8899 --data-dir .artifacts/e2e-" +
      Date.now(),
    cwd: root,
    url: "http://127.0.0.1:8899/api/health",
    reuseExistingServer: false,
    timeout: 15000,
  },
});
