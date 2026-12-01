//! Follows the frontmost window, logs app switches, and captures a window
//! after it has been in front for a while. Excluded windows (see
//! exclusions.rs) are logged by app name only and never captured.

use active_win_pos_rs::get_active_window;
use serde::Serialize;
use serde_json::{json, Value};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};
use tauri::{AppHandle, Manager};

use crate::{ax, engine, exclusions};

const POLL_INTERVAL_SECS: u64 = 5;
/// Defaults until the engine's capture settings have been read.
const DEFAULT_DWELL_SECS: u64 = 30;
const DEFAULT_RECAPTURE_MINUTES: u64 = 2;
const EXCLUSION_REFRESH_SECS: u64 = 30;
const EXCLUDED_TITLE: &str = "[excluded]";
/// No keyboard or mouse input for this long ends the current session.
const IDLE_THRESHOLD_SECS: f64 = 5.0 * 60.0;
/// A gap this long between two polls means the Mac was asleep.
const SLEEP_GAP_SECS: u64 = POLL_INTERVAL_SECS * 4;

/// A window that may be captured: not Engram, not excluded.
#[derive(Clone, Serialize)]
pub struct WindowSnapshot {
    pub app_name: String,
    pub title: String,
    pub x: i64,
    pub y: i64,
    pub width: i64,
    pub height: i64,
    #[serde(skip)]
    pub process_id: u64,
    #[serde(skip)]
    pub process_path: String,
}

impl WindowSnapshot {
    fn from_active(window: &active_win_pos_rs::ActiveWindow) -> Self {
        Self {
            app_name: window.app_name.clone(),
            title: window.title.clone(),
            x: window.position.x as i64,
            y: window.position.y as i64,
            width: window.position.width as i64,
            height: window.position.height as i64,
            process_id: window.process_id,
            process_path: window.process_path.to_string_lossy().into_owned(),
        }
    }

    fn same_bounds(&self, other: &Self) -> bool {
        (self.x, self.y, self.width, self.height) == (other.x, other.y, other.width, other.height)
    }
}

/// The most recent capturable window, used by the manual Capture Screen button
/// so it captures what the user was looking at rather than Engram itself.
pub struct LastWindow(pub Mutex<Option<WindowSnapshot>>);

impl LastWindow {
    pub fn new() -> Self {
        Self(Mutex::new(None))
    }
}

async fn check_private(app_name: &str) -> bool {
    let name = app_name.to_string();
    tauri::async_runtime::spawn_blocking(move || exclusions::chromium_window_is_private(&name))
        .await
        .ok()
        .flatten()
        .unwrap_or(false)
}

/// How long to wait before the first capture of a window, and how often to
/// look again while the user stays on it. Read from the engine (Settings).
#[derive(Clone, Copy, serde::Deserialize)]
pub struct CaptureTiming {
    pub dwell_seconds: u64,
    pub recapture_minutes: u64,
}

pub struct TimingState(pub Mutex<CaptureTiming>);

impl TimingState {
    pub fn new() -> Self {
        Self(Mutex::new(CaptureTiming {
            dwell_seconds: DEFAULT_DWELL_SECS,
            recapture_minutes: DEFAULT_RECAPTURE_MINUTES,
        }))
    }
}

async fn refresh_timing(app: &AppHandle) -> bool {
    let Some(req) = engine::request(app, reqwest::Method::GET, "/settings/capture") else {
        return false;
    };
    let Ok(resp) = req.send().await else { return false };
    match resp.json::<CaptureTiming>().await {
        Ok(timing) => {
            *app.state::<TimingState>().0.lock().unwrap() = timing;
            true
        }
        Err(_) => false,
    }
}

/// Called by the Settings page right after the timing changes.
#[tauri::command]
pub async fn refresh_capture_settings(app: AppHandle) -> Result<(), String> {
    if refresh_timing(&app).await { Ok(()) } else { Err("could not load capture settings".into()) }
}

/// Read the window's text through Accessibility, off the async runtime.
/// Only valid while the window is frontmost.
async fn read_accessibility(window: &WindowSnapshot) -> Option<ax::AxText> {
    let (pid, chromium) = (window.process_id, exclusions::is_chromium(&window.app_name));
    let read = move || {
        tauri::async_runtime::spawn_blocking(move || ax::read_front_window(pid, chromium))
    };
    let first = read().await.ok().flatten();
    let words = |r: &Option<ax::AxText>| r.as_ref().map_or(0, |t| t.text.split_whitespace().count());
    if words(&first) >= 20 {
        return first;
    }
    // Chromium and Electron apps build their accessibility tree only once
    // asked (the first read turns it on), so give them a moment and look again.
    tokio::time::sleep(Duration::from_millis(700)).await;
    let second = read().await.ok().flatten();
    if words(&second) > words(&first) { second } else { first }
}

/// Capture one window through the engine, with a tray hint while it runs.
/// Accessibility text goes along when there is any; the engine falls back
/// to OCR of the region otherwise (ADR 0009).
pub async fn capture_window(app: &AppHandle, window: &WindowSnapshot, trigger: &str) -> Result<Value, String> {
    let req = engine::request(app, reqwest::Method::POST, "/capture/screen")
        .ok_or("the engine is not running")?;
    crate::set_capture_indicator(app, true);
    let ax = read_accessibility(window).await;
    let result = req
        .json(&json!({
            "region": { "x": window.x, "y": window.y, "width": window.width, "height": window.height },
            "app_name": window.app_name,
            "window_title": window.title,
            "url": ax.as_ref().map(|a| a.url.as_str()).unwrap_or(""),
            "text": ax.as_ref().map(|a| a.text.as_str()).filter(|t| !t.trim().is_empty()),
            "trigger": trigger,
        }))
        .send()
        .await;
    crate::set_capture_indicator(app, false);
    let response = result.map_err(|e| format!("capture request failed: {e}"))?;
    response.json::<Value>().await.map_err(|e| format!("bad capture response: {e}"))
}

async fn stop_activity(app: &AppHandle, reason: &str, seconds_ago: f64) {
    if let Some(req) = engine::request(app, reqwest::Method::POST, "/activity/stop") {
        let _ = req
            .json(&json!({ "reason": reason, "ended_seconds_ago": seconds_ago }))
            .send()
            .await;
    }
}

/// True when the Mac is running on mains power (pmset reports "AC Power").
fn on_ac_power() -> bool {
    #[cfg(target_os = "macos")]
    {
        std::process::Command::new("pmset")
            .args(["-g", "batt"])
            .output()
            .map(|o| String::from_utf8_lossy(&o.stdout).contains("AC Power"))
            .unwrap_or(false)
    }
    #[cfg(not(target_os = "macos"))]
    {
        false
    }
}

/// When the user steps away and the Mac is plugged in, let the engine
/// consolidate finished days (and apply forgetting). At most once an hour.
fn consolidate_while_idle(app: &AppHandle, last: &mut Option<Instant>) {
    if last.is_some_and(|t| t.elapsed() < Duration::from_secs(3600)) || !on_ac_power() {
        return;
    }
    *last = Some(Instant::now());
    if let Some(req) = engine::request(app, reqwest::Method::POST, "/consolidate") {
        println!("[window-tracker] idle on power: asking the engine to consolidate");
        tauri::async_runtime::spawn(async move {
            let _ = req.timeout(Duration::from_secs(1800)).json(&json!({})).send().await;
        });
    }
}

async fn log_excluded(app: &AppHandle, app_name: &str, reason: &str) {
    if let Some(req) = engine::request(app, reqwest::Method::POST, "/ledger") {
        let _ = req
            .json(&json!({ "app_name": app_name, "trigger": "dwell", "outcome": "excluded", "reason": reason }))
            .send()
            .await;
    }
}

/// With automatic recapture, a popup for every save would be constant noise,
/// so the popup only appears when a capture connects to an earlier memory.
fn connection_message(body: &Value) -> Option<String> {
    let related = body["related_memory"].as_object()?;
    let content = related.get("content").and_then(|c| c.as_str()).unwrap_or("");
    let snippet: String = content.split_whitespace().collect::<Vec<_>>().join(" ").chars().take(140).collect();
    Some(format!("This connects to something you saved before: \"{snippet}\""))
}

/// Why activity stopped: the Mac slept (with how long ago it went), capture
/// was paused, the screen locked, or the user went idle (seconds ago).
#[derive(Debug, Clone, Copy, PartialEq)]
pub(crate) enum Away {
    Sleep(f64),
    Pause,
    Lock,
    Idle(f64),
}

impl Away {
    fn reason(self) -> &'static str {
        match self {
            Away::Sleep(_) => "sleep",
            Away::Pause => "pause",
            Away::Lock => "lock",
            Away::Idle(_) => "idle",
        }
    }
    fn seconds_ago(self) -> f64 {
        match self {
            Away::Sleep(s) | Away::Idle(s) => s,
            Away::Pause | Away::Lock => 0.0,
        }
    }
}

/// What to do about the window in front on this poll.
#[derive(Debug, PartialEq)]
pub(crate) enum Decision {
    Nothing,
    /// A different window: end the old activity session and start one.
    NewSession,
    /// The window has been in front long enough, but it is excluded.
    LogExcluded,
    Capture(&'static str),
}

/// The tracker's decisions, separate from the polling and I/O so they can be
/// tested: when a session starts and stops, when a window is captured first
/// (after the dwell) and when it is looked at again (the recapture interval).
/// Times are seconds on a monotonic clock.
#[derive(Debug, Default)]
pub(crate) struct Tracker {
    // Keyed on process and title: without Screen Recording permission macOS
    // reports empty titles, and app switches must still be noticed.
    last_key: Option<(u64, String)>,
    window_start: u64,
    handled_this_session: bool,
    // When the current window was last captured or re-checked.
    last_look: Option<u64>,
    // Set while activity is stopped (idle, sleep, lock, pause); the next
    // window seen after that starts a fresh session.
    away: bool,
}

impl Tracker {
    /// Feed in whether the user is away. Returns the stop to report (once per
    /// absence, except sleep, which always ends at the gap) and whether to go
    /// on and look at the window this poll.
    pub(crate) fn away(&mut self, away: Option<Away>) -> (Option<Away>, bool) {
        match away {
            Some(a) => {
                let is_sleep = matches!(a, Away::Sleep(_));
                let report = (!self.away || is_sleep).then_some(a);
                if is_sleep {
                    // Woken up: whatever is in front now is a new session.
                    self.away = false;
                    self.last_key = None;
                    return (report, true);
                }
                self.away = true;
                (report, false)
            }
            None => {
                if self.away {
                    self.away = false;
                    self.last_key = None;
                }
                (None, true)
            }
        }
    }

    /// The key for the window in front. A blank title from the same app
    /// counts as the window already in front: Chrome reports an empty title
    /// for a moment now and then (while a video plays, for example), and
    /// that must not start a new session or restart the dwell.
    pub(crate) fn key_for(&self, pid: u64, title: &str) -> (u64, String) {
        match &self.last_key {
            Some((last_pid, last_title)) if title.is_empty() && *last_pid == pid => (pid, last_title.clone()),
            _ => (pid, title.to_string()),
        }
    }

    pub(crate) fn is_switch(&self, key: &(u64, String)) -> bool {
        self.last_key.as_ref() != Some(key)
    }

    pub(crate) fn on_window(&mut self, now: u64, key: (u64, String), excluded: bool, timing: CaptureTiming) -> Decision {
        if self.is_switch(&key) {
            self.last_key = Some(key);
            self.window_start = now;
            self.handled_this_session = false;
            self.last_look = None;
            return Decision::NewSession;
        }
        let trigger = if !self.handled_this_session {
            if now.saturating_sub(self.window_start) < timing.dwell_seconds {
                return Decision::Nothing;
            }
            self.handled_this_session = true;
            if excluded {
                return Decision::LogExcluded;
            }
            "dwell"
        } else {
            // Still on the same window: look again on the recapture interval.
            let due = timing.recapture_minutes > 0
                && self.last_look.is_some_and(|t| now.saturating_sub(t) >= timing.recapture_minutes * 60);
            if excluded || !due {
                return Decision::Nothing;
            }
            "recheck"
        };
        self.last_look = Some(now);
        Decision::Capture(trigger)
    }
}

pub fn start_tracking(app: AppHandle, paused: Arc<AtomicBool>) {
    tauri::async_runtime::spawn(async move {
        let own_pid = std::process::id() as u64;
        let clock = Instant::now();
        let mut tracker = Tracker::default();
        let mut last_refresh: Option<Instant> = None;
        let mut current_private = false;
        let mut last_consolidation: Option<Instant> = None;
        // Wall-clock time of the previous poll. Monotonic time stops while
        // the Mac sleeps, so only the wall clock shows the gap.
        let mut last_tick = std::time::SystemTime::now();

        loop {
            tokio::time::sleep(Duration::from_secs(POLL_INTERVAL_SECS)).await;
            let now = std::time::SystemTime::now();
            let gap = now.duration_since(last_tick).map(|d| d.as_secs()).unwrap_or(0);
            last_tick = now;
            if !engine::is_ready(&app) {
                continue;
            }

            // Work out whether the user has stepped away, and end the session if so.
            let away = if gap >= SLEEP_GAP_SECS {
                Some(Away::Sleep(gap as f64))
            } else if paused.load(Ordering::Relaxed) {
                Some(Away::Pause)
            } else if crate::presence::screen_locked() {
                Some(Away::Lock)
            } else {
                let idle = crate::presence::idle_seconds();
                (idle >= IDLE_THRESHOLD_SECS).then_some(Away::Idle(idle))
            };
            let (report, carry_on) = tracker.away(away);
            if let Some(a) = report {
                println!("[window-tracker] activity stopped ({})", a.reason());
                stop_activity(&app, a.reason(), a.seconds_ago()).await;
                if matches!(a, Away::Idle(_)) {
                    consolidate_while_idle(&app, &mut last_consolidation);
                }
            }
            if !carry_on {
                continue;
            }
            if last_refresh.map_or(true, |t| t.elapsed().as_secs() >= EXCLUSION_REFRESH_SECS) {
                refresh_timing(&app).await;
                if exclusions::refresh(&app).await {
                    last_refresh = Some(Instant::now());
                }
            }
            // Without the exclusion list nothing is logged or captured.
            let Some(rules) = exclusions::current(&app) else {
                continue;
            };
            let Ok(window) = get_active_window() else {
                continue;
            };
            // Never track or capture Engram's own windows, or system dialogs
            // (notification and permission prompts, the lock screen).
            if window.process_id == own_pid || rules.is_system_process(&window.app_name) {
                continue;
            }

            let key = tracker.key_for(window.process_id, &window.title);
            // The title as known: the last one seen, while Chrome reports it blank.
            let title = key.1.clone();
            let mut excluded = rules.matches(&window.app_name, &title);
            // Asking a browser for its window mode costs an AppleScript call, so
            // do it once per window switch and remember the answer.
            if tracker.is_switch(&key) {
                current_private = check_private(&window.app_name).await;
            }
            if excluded.is_none() && current_private {
                excluded = Some("private browsing window".into());
            }
            let mut snapshot = WindowSnapshot::from_active(&window);
            snapshot.title = title.clone();
            if excluded.is_none() {
                *app.state::<LastWindow>().0.lock().unwrap() = Some(snapshot.clone());
            }

            let timing = *app.state::<TimingState>().0.lock().unwrap();
            let trigger = match tracker.on_window(clock.elapsed().as_secs(), key, excluded.is_some(), timing) {
                Decision::Nothing => continue,
                Decision::NewSession => {
                    let logged_title = if excluded.is_some() { EXCLUDED_TITLE } else { title.as_str() };
                    println!("[window-tracker] switched to {} {}", window.app_name, if excluded.is_some() { "(excluded)" } else { "" });
                    if let Some(req) = engine::request(&app, reqwest::Method::POST, "/activity") {
                        let _ = req
                            .json(&json!({ "window_title": logged_title, "app_name": window.app_name }))
                            .send()
                            .await;
                    }
                    continue;
                }
                Decision::LogExcluded => {
                    println!("[window-tracker] dwell on excluded window ({}), not capturing", window.app_name);
                    log_excluded(&app, &window.app_name, excluded.as_deref().unwrap_or("excluded")).await;
                    continue;
                }
                Decision::Capture(trigger) => trigger,
            };

            println!("[window-tracker] {trigger} capture of {}", window.app_name);
            let app_handle = app.clone();
            tauri::async_runtime::spawn(async move {
                if let Ok(body) = capture_window(&app_handle, &snapshot, trigger).await {
                    if body["saved"].as_bool() == Some(true) {
                        if let Some(message) = connection_message(&body) {
                            crate::overlay::connection_found(&app_handle, message);
                        }
                    }
                }
            });
        }
    });
}

/// The Keep shortcut: capture whatever is in front right now and pin it so
/// it never fades. If Engram itself is in front, keep the window the user
/// was on before (the Stage Manager-safe path).
pub async fn keep_front_window(app: &AppHandle) {
    let own_pid = std::process::id() as u64;
    let front = get_active_window().ok().filter(|w| w.process_id != own_pid);
    let result = match front {
        Some(window) => {
            let snapshot = WindowSnapshot::from_active(&window);
            if let Some(reason) = exclusions::current(app).and_then(|r| r.matches(&snapshot.app_name, &snapshot.title)) {
                Ok(json!({ "saved": false, "reason": format!("Not kept: {reason}.") }))
            } else if check_private(&snapshot.app_name).await {
                Ok(json!({ "saved": false, "reason": "Not kept: private browsing window." }))
            } else {
                capture_window(app, &snapshot, "keep").await
            }
        }
        None => capture_previous_window_with(app.clone(), "keep").await,
    };
    let kept = result.as_ref().map(|b| b["kept"].as_bool() == Some(true)).unwrap_or(false);
    println!("[presence] Keep: {}", if kept { "kept" } else { "nothing kept" });
    if kept {
        crate::overlay::update_mark(app, |m| m.kept(Instant::now()));
    }
}

/// The .app bundle that contains an executable, e.g.
/// /Applications/Google Chrome.app/Contents/MacOS/Google Chrome -> /Applications/Google Chrome.app
pub fn app_bundle_for(process_path: &str) -> Option<String> {
    std::path::Path::new(process_path)
        .ancestors()
        .find(|p| p.extension().is_some_and(|e| e == "app"))
        .map(|p| p.to_string_lossy().into_owned())
}

/// Bring an app to the front. `open -a` needs no extra permission.
fn activate_app(window: &WindowSnapshot) {
    #[cfg(target_os = "macos")]
    {
        let target = app_bundle_for(&window.process_path).unwrap_or_else(|| window.app_name.clone());
        let _ = std::process::Command::new("open").arg("-a").arg(target).status();
    }
    #[cfg(not(target_os = "macos"))]
    let _ = window;
}

/// Wait until the target app is frontmost and its window has stopped moving
/// (Stage Manager and Mission Control animate windows into place), then
/// return the window as it is now. None if it did not come forward in time.
async fn wait_until_front_and_settled(target_pid: u64) -> Option<WindowSnapshot> {
    let deadline = Instant::now() + Duration::from_millis(2500);
    let mut previous: Option<WindowSnapshot> = None;
    while Instant::now() < deadline {
        if let Ok(window) = get_active_window() {
            if window.process_id == target_pid {
                let current = WindowSnapshot::from_active(&window);
                if previous.as_ref().is_some_and(|p| p.same_bounds(&current)) {
                    return Some(current);
                }
                previous = Some(current);
            }
        }
        tokio::time::sleep(Duration::from_millis(120)).await;
    }
    previous
}

/// The Capture Screen button: capture the last window the user had in front
/// before switching to Engram.
///
/// That window is not on screen while Engram is in front: with Stage Manager
/// on it has been shrunk into the side strip, and without it Engram covers
/// it. A screen grab of its old position therefore saw the desktop or
/// Engram, and the capture was dropped as unreadable. So Engram hides
/// itself, brings the target app forward, waits for its window to settle,
/// re-reads where the window now is, captures that, and comes back.
#[tauri::command]
pub async fn capture_previous_window(app: AppHandle) -> Result<Value, String> {
    capture_previous_window_with(app, "manual").await
}

pub async fn capture_previous_window_with(app: AppHandle, trigger: &str) -> Result<Value, String> {
    let snapshot = app
        .state::<LastWindow>()
        .0
        .lock()
        .unwrap()
        .clone()
        .ok_or("Switch to the window you want to capture, then come back and press Capture Screen.")?;
    exclusions::refresh(&app).await;
    if let Some(reason) = exclusions::current(&app).and_then(|r| r.matches(&snapshot.app_name, &snapshot.title)) {
        return Ok(json!({ "saved": false, "reason": format!("Not captured: {reason}.") }));
    }

    let main = app.get_webview_window("main");
    let was_visible = main.as_ref().and_then(|w| w.is_visible().ok()).unwrap_or(false);
    if let (true, Some(w)) = (was_visible, &main) {
        let _ = w.hide();
    }
    activate_app(&snapshot);
    let fresh = wait_until_front_and_settled(snapshot.process_id).await;

    let result = match fresh {
        None => Ok(json!({
            "saved": false,
            "reason": format!("Could not bring {} to the front to capture it.", snapshot.app_name),
        })),
        Some(window) => {
            // The front window may not be the one remembered (another window
            // of the same app); check what is actually about to be captured.
            let excluded = exclusions::current(&app).and_then(|r| r.matches(&window.app_name, &window.title));
            if let Some(reason) = excluded {
                Ok(json!({ "saved": false, "reason": format!("Not captured: {reason}.") }))
            } else if check_private(&window.app_name).await {
                Ok(json!({ "saved": false, "reason": "Not captured: private browsing window." }))
            } else {
                // A moment for the window's content to finish redrawing.
                tokio::time::sleep(Duration::from_millis(150)).await;
                capture_window(&app, &window, trigger).await
            }
        }
    };

    if let (true, Some(w)) = (was_visible, &main) {
        let _ = w.show();
        let _ = w.set_focus();
    }
    result
}

#[cfg(test)]
mod tests {
    use super::*;

    fn snap(x: i64, y: i64, w: i64, h: i64) -> WindowSnapshot {
        WindowSnapshot {
            app_name: "Google Chrome".into(),
            title: "t".into(),
            x,
            y,
            width: w,
            height: h,
            process_id: 1,
            process_path: String::new(),
        }
    }

    // --- the tracker: sessions, dwell and recapture --------------------------

    const TIMING: CaptureTiming = CaptureTiming { dwell_seconds: 30, recapture_minutes: 2 };

    fn key(pid: u64, title: &str) -> (u64, String) {
        (pid, title.to_string())
    }

    #[test]
    fn a_new_window_starts_a_session_then_is_captured_after_the_dwell() {
        let mut t = Tracker::default();
        assert_eq!(t.on_window(0, key(1, "Docs"), false, TIMING), Decision::NewSession);
        assert_eq!(t.on_window(5, key(1, "Docs"), false, TIMING), Decision::Nothing);
        assert_eq!(t.on_window(29, key(1, "Docs"), false, TIMING), Decision::Nothing);
        assert_eq!(t.on_window(30, key(1, "Docs"), false, TIMING), Decision::Capture("dwell"));
        // Captured once; nothing more until the recapture interval.
        assert_eq!(t.on_window(35, key(1, "Docs"), false, TIMING), Decision::Nothing);
    }

    #[test]
    fn staying_on_a_window_rechecks_it_on_the_interval() {
        let mut t = Tracker::default();
        t.on_window(0, key(1, "Docs"), false, TIMING);
        assert_eq!(t.on_window(30, key(1, "Docs"), false, TIMING), Decision::Capture("dwell"));
        assert_eq!(t.on_window(149, key(1, "Docs"), false, TIMING), Decision::Nothing);
        assert_eq!(t.on_window(150, key(1, "Docs"), false, TIMING), Decision::Capture("recheck"));
        assert_eq!(t.on_window(200, key(1, "Docs"), false, TIMING), Decision::Nothing);
        assert_eq!(t.on_window(270, key(1, "Docs"), false, TIMING), Decision::Capture("recheck"));
    }

    #[test]
    fn recapture_off_means_one_capture_per_visit() {
        let off = CaptureTiming { dwell_seconds: 15, recapture_minutes: 0 };
        let mut t = Tracker::default();
        t.on_window(0, key(1, "Docs"), false, off);
        assert_eq!(t.on_window(15, key(1, "Docs"), false, off), Decision::Capture("dwell"));
        assert_eq!(t.on_window(3600, key(1, "Docs"), false, off), Decision::Nothing);
    }

    #[test]
    fn switching_windows_or_titles_starts_over() {
        let mut t = Tracker::default();
        t.on_window(0, key(1, "Docs"), false, TIMING);
        assert_eq!(t.on_window(20, key(1, "Inbox"), false, TIMING), Decision::NewSession); // same app, new title
        assert_eq!(t.on_window(45, key(1, "Inbox"), false, TIMING), Decision::Nothing); // dwell counts from the switch
        assert_eq!(t.on_window(50, key(1, "Inbox"), false, TIMING), Decision::Capture("dwell"));
        assert_eq!(t.on_window(55, key(2, "Inbox"), false, TIMING), Decision::NewSession); // another app
    }

    #[test]
    fn an_excluded_window_is_logged_once_and_never_captured() {
        let mut t = Tracker::default();
        assert_eq!(t.on_window(0, key(7, "1Password"), true, TIMING), Decision::NewSession);
        assert_eq!(t.on_window(30, key(7, "1Password"), true, TIMING), Decision::LogExcluded);
        assert_eq!(t.on_window(600, key(7, "1Password"), true, TIMING), Decision::Nothing);
    }

    #[test]
    fn going_idle_stops_the_session_once_and_coming_back_starts_a_new_one() {
        let mut t = Tracker::default();
        t.on_window(0, key(1, "Docs"), false, TIMING);
        assert_eq!(t.away(Some(Away::Idle(300.0))), (Some(Away::Idle(300.0)), false));
        assert_eq!(t.away(Some(Away::Idle(305.0))), (None, false)); // reported once
        assert_eq!(t.away(None), (None, true));
        // The same window after the break is a fresh session.
        assert_eq!(t.on_window(900, key(1, "Docs"), false, TIMING), Decision::NewSession);
    }

    #[test]
    fn pause_and_lock_stop_activity_without_looking_at_windows() {
        let mut t = Tracker::default();
        t.on_window(0, key(1, "Docs"), false, TIMING);
        assert_eq!(t.away(Some(Away::Pause)), (Some(Away::Pause), false));
        assert_eq!(t.away(Some(Away::Lock)), (None, false)); // still away
        assert_eq!(Away::Pause.reason(), "pause");
        assert_eq!(Away::Lock.seconds_ago(), 0.0);
    }

    #[test]
    fn waking_from_sleep_reports_the_gap_and_carries_on_with_a_new_session() {
        let mut t = Tracker::default();
        t.on_window(0, key(1, "Docs"), false, TIMING);
        t.on_window(30, key(1, "Docs"), false, TIMING);
        let (report, carry_on) = t.away(Some(Away::Sleep(3600.0)));
        assert_eq!(report.map(|a| (a.reason(), a.seconds_ago())), Some(("sleep", 3600.0)));
        assert!(carry_on);
        assert_eq!(t.on_window(3640, key(1, "Docs"), false, TIMING), Decision::NewSession);
        // Sleep is reported even when already away (it ends at the gap).
        t.away(Some(Away::Idle(400.0)));
        assert_eq!(t.away(Some(Away::Sleep(900.0))).0, Some(Away::Sleep(900.0)));
    }

    #[test]
    fn a_blank_title_for_a_moment_is_the_same_window() {
        let mut t = Tracker::default();
        t.on_window(0, t.key_for(1, "Raft Visualized - YouTube"), false, TIMING);
        let k = t.key_for(1, "");
        assert_eq!(k, key(1, "Raft Visualized - YouTube"));
        assert_eq!(t.on_window(20, k, false, TIMING), Decision::Nothing);
        assert_eq!(t.on_window(30, t.key_for(1, "Raft Visualized - YouTube"), false, TIMING), Decision::Capture("dwell"));
        // A blank title from another app is a switch.
        assert_eq!(t.on_window(35, t.key_for(2, ""), false, TIMING), Decision::NewSession);
    }

    #[test]
    fn a_connection_message_quotes_a_short_snippet() {
        let body = json!({ "saved": true, "related_memory": { "content": "Raft   elects a leader\nby majority" } });
        assert_eq!(
            connection_message(&body).unwrap(),
            "This connects to something you saved before: \"Raft elects a leader by majority\""
        );
        assert!(connection_message(&json!({ "saved": true, "related_memory": null })).is_none());
    }

    #[test]
    fn finds_the_app_bundle_of_an_executable() {
        assert_eq!(
            app_bundle_for("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome").as_deref(),
            Some("/Applications/Google Chrome.app")
        );
        assert_eq!(
            app_bundle_for("/Applications/Xcode.app/Contents/Developer/Applications/Simulator.app/Contents/MacOS/Simulator").as_deref(),
            Some("/Applications/Xcode.app/Contents/Developer/Applications/Simulator.app")
        );
        assert_eq!(app_bundle_for("/usr/bin/python3"), None);
    }

    #[test]
    fn bounds_compare_position_and_size() {
        assert!(snap(200, 117, 1321, 849).same_bounds(&snap(200, 117, 1321, 849)));
        // A Stage Manager thumbnail versus the window on stage.
        assert!(!snap(16, 393, 125, 128).same_bounds(&snap(200, 117, 1321, 849)));
    }
}
