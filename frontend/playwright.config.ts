import { defineConfig, devices } from "@playwright/test";
import process from "node:process";
import { fileURLToPath } from "node:url";
import path from "node:path";

const frontendDir = path.dirname(fileURLToPath(import.meta.url));
const rootDir = path.resolve(frontendDir, "..");
const backendDir = path.join(rootDir, "backend");
const e2eDatabaseUrl = "sqlite:///runtime/e2e/fabric_assistant_e2e.db";

const backendEnv = {
  ...process.env,
  APP_ENV: "e2e",
  DATABASE_URL: e2eDatabaseUrl,
  LLM_PROVIDER: "fake",
  LLM_MODEL: "fake-model",
};

export default defineConfig({
  testDir: "../tests/e2e",
  outputDir: "../runtime/e2e/playwright-results",
  fullyParallel: false,
  workers: 1,
  timeout: 60_000,
  expect: {
    timeout: 15_000,
  },
  use: {
    baseURL: "http://127.0.0.1:5173",
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
    video: "retain-on-failure",
  },
  projects: [
    {
      name: "chromium",
      use: { ...devices["Desktop Chrome"] },
    },
  ],
  webServer: [
    {
      command: ".venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000",
      cwd: backendDir,
      env: backendEnv,
      url: "http://127.0.0.1:8000/api/v1/health",
      reuseExistingServer: false,
      timeout: 30_000,
    },
    {
      command: "npm run dev -- --host 127.0.0.1 --port 5173",
      cwd: frontendDir,
      env: {
        ...process.env,
        VITE_API_BASE_URL: "/api/v1",
      },
      url: "http://127.0.0.1:5173",
      reuseExistingServer: false,
      timeout: 30_000,
    },
  ],
});
