import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { clearMocks, mockIPC } from "@tauri-apps/api/mocks";
import App from "../App";
import { prettyShortcut } from "../components/PresenceSection";

// What the engine answers, by path. Anything else gets an empty object.
const ENGINE: Record<string, unknown> = {
  "/recall/history?limit=10": [],
  "/recap": { day: "2026-11-28", consolidated: false, open_loops: [] },
  "/settings/capture": { dwell_seconds: 30, recapture_minutes: 2 },
  "/exclusions": { builtin_apps: ["Terminal"], private_title_patterns: [], rules: [] },
  "/forgetting": { days: 0, label: "Never", previews: {} },
  "/consolidation": { running: false, pending_days: [], last: null },
  "/memories": [],
};

function bridge(engineState: string) {
  mockIPC(
    (cmd) => {
      switch (cmd) {
        case "engine_status":
          return { state: engineState, detail: null };
        case "engine_connection":
          return { baseUrl: "http://engine.test", token: "t" };
        case "get_presence_settings":
          return { show_in_dock: false, mark_visible: true, ask_shortcut: "Alt+Space", keep_shortcut: "Alt+Shift+K", launch_at_login: false };
        case "screen_recording_status":
        case "accessibility_status":
          return "granted";
        case "get_capture_paused":
          return false;
        default:
          return null;
      }
    },
    { shouldMockEvents: true },
  );
  // The event mock in this @tauri-apps/api version has no unregisterListener.
  const w = window as unknown as { __TAURI_EVENT_PLUGIN_INTERNALS__?: Record<string, unknown> };
  w.__TAURI_EVENT_PLUGIN_INTERNALS__ = { unregisterListener: () => {}, ...(w.__TAURI_EVENT_PLUGIN_INTERNALS__ ?? {}) };
}

beforeEach(() => {
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url: string) => {
      const path = url.replace("http://engine.test", "");
      return new Response(JSON.stringify(ENGINE[path] ?? {}), { status: 200 });
    }),
  );
});

afterEach(async () => {
  cleanup();
  await new Promise((r) => setTimeout(r, 0)); // let listeners unregister before the mocks go
  clearMocks();
  vi.unstubAllGlobals();
});

describe("the main window", () => {
  it("says it is starting until the engine is ready", async () => {
    bridge("starting");
    render(<App />);
    expect(await screen.findByText("Starting Engram")).toBeTruthy();
    expect(screen.getByText("Recall")).toBeTruthy();
  });

  it("opens on Recall and reaches Settings > Everyday use", async () => {
    bridge("ready");
    render(<App />);
    expect(await screen.findByRole("button", { name: "Ask" })).toBeTruthy();
    fireEvent.click(screen.getByText("Settings"));
    expect(await screen.findByText("Everyday use")).toBeTruthy();
    expect(await screen.findByText("⌥Space")).toBeTruthy();
    expect(screen.getByText("⌥⇧K")).toBeTruthy();
    // Nothing reaches the network except the engine on loopback (mocked here).
    const calls = (fetch as unknown as { mock: { calls: string[][] } }).mock.calls.map((c) => c[0]);
    expect(calls.every((u) => u.startsWith("http://engine.test"))).toBe(true);
  });
});

describe("shortcut labels", () => {
  it("are written the way macOS menus write them", () => {
    expect(prettyShortcut("Cmd+Shift+K")).toBe("⌘⇧K");
    expect(prettyShortcut("Ctrl+Alt+Enter")).toBe("⌃⌥↩");
  });
});
