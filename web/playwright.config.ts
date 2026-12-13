import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./e2e",
  timeout: 50000,
  workers: 1,
  use: {
    baseURL: process.env.FORGE_TEST_URL || "http://127.0.0.1:8000",
    channel: process.env.FORGE_BROWSER,
    viewport: { width: 1536, height: 1024 },
    reducedMotion: process.env.FORGE_VIDEO ? "no-preference" : "reduce",
    video: process.env.FORGE_VIDEO ? {mode: "on", size: {width: 1536, height: 1024}} : "off",
  },
});
