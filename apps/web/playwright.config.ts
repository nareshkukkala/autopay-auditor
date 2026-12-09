import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./e2e",
  workers: 1,
  use: { baseURL: "http://localhost:3000", viewport: { width: 375, height: 812 } },
  webServer: [
    {
      // real API from stories 2.1 and 2.2; CORS opened for the web origin only (AD-2)
      command: "ALLOWED_ORIGIN=http://localhost:3000 CONSENT_LOG_PATH=/tmp/autopay-e2e-consent.jsonl uv run uvicorn autopay.api.app:app --port 8765",
      cwd: "../../services/api",
      url: "http://localhost:8765/openapi.json",
      reuseExistingServer: false,
    },
    { command: "NEXT_PUBLIC_API_URL=http://localhost:8765 npm run dev", url: "http://localhost:3000", reuseExistingServer: false, timeout: 120_000 },
  ],
});
