import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";

// Front-end smoke tests: the interface renders with the Tauri bridge and the
// engine mocked (no app, no engine, no network).
export default defineConfig({
  plugins: [react()],
  test: { environment: "jsdom", include: ["src/**/*.test.tsx"] },
});
