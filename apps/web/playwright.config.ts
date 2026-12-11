import { defineConfig, devices } from "@playwright/test";

const apiPort = process.env.CASCADE_TEST_API_PORT ?? "8011";
const webPort = process.env.CASCADE_TEST_WEB_PORT ?? "3011";

export default defineConfig({
  testDir: "./tests/e2e",
  use: { baseURL: `http://127.0.0.1:${webPort}`, ...devices["Desktop Chrome"] },
  webServer: [
    { command: `cd ../.. && uv run cascade serve --host 127.0.0.1 --port ${apiPort}`, url: `http://127.0.0.1:${apiPort}/health`, reuseExistingServer: !process.env.CI },
    { command: "pnpm start", url: `http://127.0.0.1:${webPort}`, env: { PORT: webPort, ANALYSIS_SERVICE_URL: `http://127.0.0.1:${apiPort}` }, reuseExistingServer: !process.env.CI },
  ],
  retries: process.env.CI ? 2 : 0,
});
