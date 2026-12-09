import { defineConfig } from "@playwright/test";

const API_PORT = process.env.E2E_API_PORT ?? "8765"; // set both for CI where these ports are taken
const WEB_PORT = process.env.E2E_WEB_PORT ?? "3000";

export default defineConfig({
  testDir: "./e2e",
  workers: 1,
  use: { baseURL: `http://localhost:${WEB_PORT}`, viewport: { width: 375, height: 812 } },
  webServer: [
    {
      // real API from stories 2.1 and 2.2; CORS opened for the web origin only (AD-2)
      command: `ALLOWED_ORIGIN=http://localhost:${WEB_PORT} CONSENT_LOG_PATH=/tmp/autopay-e2e-consent.jsonl uv run uvicorn autopay.api.app:app --port ${API_PORT}`,
      cwd: "../../services/api",
      url: `http://localhost:${API_PORT}/openapi.json`,
      reuseExistingServer: false,
    },
    { command: `NEXT_PUBLIC_API_URL=http://localhost:${API_PORT} npm run dev -- --port ${WEB_PORT}`, url: `http://localhost:${WEB_PORT}`, reuseExistingServer: false, timeout: 120_000 },
  ],
});
