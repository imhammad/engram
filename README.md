# Engram

![CI](https://github.com/imhammad/engram/actions/workflows/ci.yml/badge.svg)

A privacy-first, local-first "second brain" desktop app. Engram runs
entirely on your machine — no cloud AI calls, no data leaving your
laptop — and helps you query your own working memory using local AI.

## Current status

Engram targets macOS on Apple Silicon. Under the new phased plan, Phases 0
to 8 are complete: cleanup, run on macOS, trust baseline, memory store,
smarter capture, recall, consolidation and forgetting, the presence, and
proof. See PROJECT_STATUS.md for details, docs/decisions/ for the
architecture decision records, and [the security write-up](docs/threat-model.md).
The phase sections further down describe the original build.

## Claims and evidence

Each claim this README makes is checked by a test that runs in CI, or by
a measurement script whose output is in `docs/`.

| Claim | Evidence |
| --- | --- |
| Nothing leaves your Mac | Every API test runs with outbound sockets and DNS blocked ([`test_network_guard_itself_blocks_outside_addresses`](ai-engine/tests/test_api.py)); [`scripts/verify-network-zero.sh`](scripts/verify-network-zero.sh) runs the real engine in a sandbox that denies outbound traffic; no page of the interface loads anything from another host ([`no-remote.test.tsx`](app/src/__tests__/no-remote.test.tsx)) |
| Memories are encrypted at rest, and the key never appears in argv, the environment or logs | [`test_database_file_is_encrypted`, `test_wrong_key_cannot_open_the_database`, `test_key_comes_from_stdin_and_never_reaches_env_or_logs`](ai-engine/tests/test_store.py) |
| Web pages and other programs can't use the engine | [`test_missing_token_is_rejected`, `test_preflight_from_other_origin_gets_no_cors_approval`](ai-engine/tests/test_api.py) |
| Excluded and private windows are never captured, and secrets are removed before saving | [`test_excluded_window_is_never_captured`](ai-engine/tests/test_api.py), [Rust exclusion tests](app/src-tauri/src/exclusions.rs), [`test_redact.py`](ai-engine/tests/test_redact.py) |
| Password fields are never read | [`secure_fields_are_recognised`](app/src-tauri/src/ax.rs) |
| On YouTube and Spotify only the title is kept, never the feed or recommendations | [`test_media.py`](ai-engine/tests/test_media.py); 0 sidebar claims in [the workday evaluation](docs/eval/workday.md) |
| Sentences that say you watched or listened to something on these sites without a title from the sources are dropped | Unit tests in [`test_media.py`](ai-engine/tests/test_media.py). The evaluations do not trigger this filter |
| "The last thing I watched" is the newest one, not the best match | [`test_the_last_video_is_the_newest_not_the_best_match`](ai-engine/tests/test_recall.py) |
| Windows are captured after 30 seconds in front and rechecked every 2 minutes | [Tracker tests](app/src-tauri/src/window_tracker.rs) |
| Activity answers are exact | [`test_activity_answer_comes_from_sessions`](ai-engine/tests/test_recall.py); 100% on the activity questions of [both evaluations](docs/eval/README.md) |
| Recall cites its sources and says so when it doesn't know | [Citation and abstention tests](ai-engine/tests/test_recall.py); 100% correct abstention in [the evaluations](docs/eval/README.md) |
| On a workday set of 43 questions written beforehand, the first run answered 94% correctly. After fixes made in response, and more questions, it is 95% of 50, which is no longer an unseen result | [First run](docs/eval/workday-first-run.md), [current](docs/eval/workday.md) |
| "Today" lasts until 4 AM | [`test_timeparse.py`](ai-engine/tests/test_timeparse.py), [`test_just_after_midnight_today_includes_the_evening_and_says_so`](ai-engine/tests/test_recall.py) |
| Forgetting is off until you choose it, and never removes what you kept | [`test_forgetting_is_off_by_default_and_previews_counts`, `test_forgetting_respects_pins_recall_and_keeps_episodes`](ai-engine/tests/test_consolidation.py) |
| On synthetic memories answers start in under a second (about one second on real ones) | First word 0.26 s p50 in [the workday evaluation](docs/eval/workday.md), and 0.78 s p50 over a synthetic week in [the benchmarks](docs/benchmarks.md) |
| A capture costs about 17 ms, and a synthetic week about 9 MB on disk (random text from a small word list, so expect more from real text) | [docs/benchmarks.md](docs/benchmarks.md) |
| With the Mac left untouched, Engram uses under 1% of one CPU core (its cost while you work has not been measured) | 0.4% average over 10 minutes for the app and engine together, about 1 GB of memory, mostly the models ([docs/benchmarks.md](docs/benchmarks.md)) |
| Shortcuts that clash with the system are refused | [`shortcut_conflicts_are_caught`](app/src-tauri/src/overlay.rs) |

## Original Phase 1 - Desktop Foundation

- [x] Tauri v2 + React + Vite scaffold
- [x] Tailwind CSS integration
- [x] Verified frontend ↔ Rust IPC bridge
- [x] Basic app shell (sidebar + main content layout)
- [x] Local AI engine (Phase 2)
- [x] Memory graph / RAG pipeline (Phase 3)
- [x] Manual Capture, screen OCR + audio (Phase 4)

## Phase 2 - Local AI Engine (complete)

The AI engine is a Python/FastAPI service running `llama.cpp` with a
quantized local model (currently TinyLlama, for pipeline validation,
a stronger model will replace it before release). It's bundled as a
standalone executable via PyInstaller and launched automatically as
a Tauri sidecar on app startup, so no separate Python process or
manual server start is required. Frontend communicates with it over
local HTTP (`127.0.0.1:8000`), no data ever leaves the device.

**Resolved in the macOS Phase 1:** the sidecar used to locate its
model files through an absolute path into the source tree. Data and
models now live in the app data directory and are passed to the
engine at startup (see docs/decisions/0003).

## Phase 3 - Memory Graph / RAG Pipeline (complete)

Memories are stored in two complementary local stores: SQLite holds
the canonical record (content, source, timestamp), while ChromaDB
holds a vector embedding of each memory (generated locally via
all-MiniLM-L6-v2) for semantic search. Saving a memory writes to
both; searching queries ChromaDB for the nearest matches and
resolves them back to full records via SQLite. The Memories tab in
the app lets you save notes and search them by meaning rather than
exact keywords, fully local, no cloud calls.

## Phase 4 - Manual Capture: Screen OCR + Audio (complete)

Users can manually trigger two capture modes, both saved through the
same memory pipeline as typed notes:

- **Screen capture**: `mss` grabs the current screen, `pytesseract`
  (Tesseract OCR) extracts visible text.
- **Audio capture**: `sounddevice` records an 8-second clip,
  `faster-whisper` (base.en, int8) transcribes it locally.

Both run entirely on-device, no cloud APIs, no continuous
background monitoring. This is a deliberate scope decision: always-on
passive capture (the original "second brain" vision) introduces
significant OS permission, resource-usage, and privacy-UX complexity
that deserves its own dedicated phase rather than being rushed in
alongside the core capture mechanics.

**Known limitations (tracked for future refinement):**
- ~~Screen OCR captures the full monitor rather than the active
  window~~ resolved: automatic captures now scope to the active
  window's actual bounds (see Phase 6.x fix). Manual "Capture Screen"
  still intentionally captures the full screen by design.
- OCR still picks up UI chrome *within* the scoped window (browser
  bookmarks bar, tab titles) as noise alongside real content. A
  further refinement would filter Tesseract's output by detected
  text size/region to exclude small peripheral UI text — not
  pursued yet, as it adds real complexity for a secondary quality
  improvement rather than a functional gap.
- Audio transcription accuracy varies; a larger Whisper model would
  improve this at the cost of speed/resource usage.


## Phase 5 - Passive Awareness & Automatic Capture (complete)

Engram tracks the active window/application in the background via a
5-second poll, but only *acts* on sustained attention: automatic
screen capture fires once per dwell session, after 30+ seconds on
the same window, not on every poll. Rapid window-switching produces
zero captures, this prevents both CPU waste and a memories table
flooded with near-duplicate noise.

**Automatic capture is screen-only, and audio remains manual-only
by deliberate design, not an oversight.** Screen content is always
the user's own data. Passive audio capture would risk silently
recording other people's voices during calls or in shared spaces,
a real problem both ethically and legally (many jurisdictions
require two-party consent to record conversations). For a
privacy-first app, that tradeoff isn't worth automating; the user
explicitly choosing to hit "record" *is* the consent.

Users can fully pause and resume automatic capture at any time via
a toggle in the Memories tab, since even screen capture should
never feel like silent surveillance the user can't see or control.

**Known limitations (tracked for future refinement):**
- Dwell threshold (30s) and poll interval (5s) are currently fixed
  constants; making these user-configurable is a reasonable future
  addition.
- No visual indicator currently shows *when* an automatic capture
  is actively happening (only that the feature is enabled/paused),
  a brief on-screen notification would improve transparency further.

## Phase 6 - Background Service & Tray UX (complete)

Engram now runs as a true background application rather than
requiring a visible window at all times:

- **System tray icon** with Show/Quit menu, closing the main window
  hides it instead of terminating the app; window tracking and
  automatic capture keep running.
  
- **Standalone popup window** borderless, always-on-top, anchored
  to the screen corner, dynamically positioned to account for
  display scaling. Appears automatically when a dwell-triggered
  capture succeeds, showing which window was captured, dismissible
  via a close button. Does not steal keyboard focus, so it never
  interrupts the user's current task.

This is the first phase where Engram behaves like the intended
product vision, a quiet, always-available assistant, rather than
an app the user has to actively operate.

## Phase 7 - Proactive Suggestions: Connection Surfacing (complete)

Engram now checks every new memory (typed, screen-captured, or
audio-transcribed) against everything already stored, using vector
distance from ChromaDB. If a genuinely close semantic match exists,
the UI surfaces the connection instead of a generic save
confirmation, a teal banner for manual saves, or the popup content
for automatic captures.

**The similarity threshold (0.9) was calibrated empirically, not
guessed:** related-but-differently-phrased content scored 0.61-0.88
in testing, while genuinely unrelated content scored 1.20+, giving
clear separation to threshold against.

## Phase 8 - Dashboard & Activity Visualization (complete)

Added a Dashboard tab showing memory statistics and recent activity:
total memory count, a breakdown by source (typed/screen/audio) shown
as proportional bars, and a feed of recently tracked window activity.
Backed by two new endpoints (GET /stats, GET /activity) built on the
existing SQLite tables, no new storage or capture logic needed,
just querying data Engram was already collecting. This phase was
inserted ahead of planned Phase 9 (CI/CD) specifically to give the
project a visible payoff after several infrastructure-heavy phases.

## Phase 9 - CI/CD & Testing (complete)

GitHub Actions runs on every pull request and push to main, across
three independent jobs: frontend build (Vite), Rust compile check
(cargo check, with Tauri's Linux system dependencies installed in
the runner), and Python unit tests (pytest).

**Test scope is deliberate, not exhaustive:** unit tests currently
cover `db.py` (the SQLite storage layer) with 9 tests, using a
temp-directory-isolated database per test via the same
`ENGRAM_DATA_DIR` environment variable mechanism used by the real
app. Modules that load heavy local AI models on import (TinyLlama,
the embedder, Whisper) are not unit-tested yet, doing so properly
would require mocking model loading, which is a reasonable future
addition but wasn't the highest-value use of this phase's effort.
CI is intentionally fast (seconds, not minutes) as a result.

## Phase 10 - Privacy Dashboard (complete)

A Settings tab gives users direct control over their own captured
data, consistent with the project's privacy-first premise:

- **Export** - downloads a full JSON export of every memory and
  activity log entry, timestamped.
- **Delete everything** - permanently wipes all memories and
  activity history from both SQLite and ChromaDB, behind a two-step
  confirmation (no accidental single-click data loss).
- **Per-memory delete** - individual memories can be removed
  directly from the Memories list, not just via bulk wipe.

This phase exists because a privacy-first pitch without real user
control over captured data would be a contradiction, collecting
data locally instead of in the cloud isn't privacy-respecting on
its own if the user can't see or remove what's been collected.


**Known limitations (tracked for future refinement):**
- Semantic distance is sensitive to phrasing style, a question
  about a topic scores measurably further from a statement about
  the same topic than two similarly-phrased statements would,
  a known property of sentence embeddings generally, not specific
  to this threshold choice.
- Connection surfacing only compares against the single closest
  match; a memory connected to multiple past entries only surfaces
  the nearest one.

**Engineering note:** Tauri v2 requires every window to be
explicitly granted permission in a capabilities file before it can
invoke backend commands, a deliberate security boundary that fails
silently rather than erroring, which cost some debugging time here
and is worth remembering for any future additional windows.

**Known limitations (tracked for future refinement):**
- Popup only triggers on screen-capture events; audio capture
  (manual-only, per Phase 5's privacy reasoning) does not yet
  surface a popup notification.
- No sound/animation on popup appearance, currently silent, which
  may be too subtle for some users to notice.

## Everyday use

Engram lives in the menu bar and in a small floating mark, so you rarely
need its window (ADR 0015).

| Shortcut | What it does |
| --- | --- |
| Option-Space | Opens the ask bar over any app. Return answers from your memories; Cmd-Return saves what you typed as a note; Escape closes it. |
| Option-Shift-K | Keep: captures the window in front now and keeps it, so it never fades. The mark confirms. |

- **The mark** floats above your windows, on every Space and over
  full-screen apps. Click it to ask; drag it to move it. It pulses gently
  while it captures, glows when something you just saw connects to an
  older memory, and dims when capture is paused.
- **The menu bar item** has Open Engram, Ask, Pause or Resume capture,
  Settings and Quit.
- **Settings > Everyday use** changes both shortcuts (press the new keys),
  hides the mark, brings back the Dock icon, and turns on Open at login,
  which is off until you choose it.

## What leaves your Mac

Nothing. The engine listens only on 127.0.0.1, on a random port, and
answers only requests that carry a secret generated fresh at every launch,
so web pages and other programs cannot read your memories through it. It
makes no outbound connections while it runs: model downloads happen once,
when you run `fetch_models.py` yourself, and are checked against pinned
hashes.

You can check this two ways:

- The test suite (`ai-engine/tests/test_api.py`) runs saving, searching,
  capture, export and deletion with every outbound socket and DNS lookup
  made to fail. It runs in CI on every pull request.
- `scripts/verify-network-zero.sh` starts the real engine, with the real
  models, inside a macOS sandbox that denies all outbound network access
  except loopback, then saves a memory and searches for it.

Engram also never captures some windows at all (Terminal, password
managers, System Settings, private browsing windows and anything you add in
Settings), removes emails, phone numbers, card numbers and secrets from
captured text before storing it, and lists every capture attempt on the
Ledger page. See docs/threat-model.md for the full picture, including what
is out of scope.

## Recall

Recall is the first screen. Ask a question in plain words and Engram answers
from your own memories, with numbered sources you can open, in about a
second, without anything leaving your Mac (ADR 0012):

- **Activity questions** ("How long was I in Chrome today?", "Which apps did
  I use yesterday?", "When did I last use Slack?") are answered from your
  activity sessions by code, so the numbers are exact, with a per-app
  breakdown.
- **Period summaries** ("What did I work on yesterday?") give the period's
  totals and a short summary of what you saw, each sentence citing its
  source.
- **Content questions** ("What was that EEG article about?") search your
  memories by keyword and meaning, limited to the time and app the question
  mentions, and the model answers only from what it found. Every sentence
  cites a source; sentences that don't are removed. If nothing relevant is
  in your memories, Engram says "I couldn't find that in your memories"
  instead of guessing.

Time phrases (yesterday, last night, on Tuesday, the 25th, 2 hours ago,
between 2 and 4pm) are worked out in your local time zone by code, not by
the model. The answer model is Qwen3-4B-Instruct-2507 (Apache 2.0, 2.5 GB,
ADR 0011), running on the GPU through llama.cpp.

Two synthetic memories check this ([docs/eval](docs/eval/README.md)). They
are regression tests, not independent measures: the author of the pipeline
wrote them, and fixed the pipeline after seeing the misses. The three-day
set was written alongside the pipeline. The workday set's first run, on 43
questions written beforehand, is the only unseen result:
[**94%**](docs/eval/workday-first-run.md).

| Current results | Workday (50 questions) | Three days (35 questions) |
|---|---|---|
| Answer accuracy, answerable questions | 95% | 97% |
| "Last" and "latest" questions | 4 of 5 | none asked |
| Supporting memory in the first 5 sources | 100% | 100% |
| Citations pointing at a supporting memory | 100% | 100% |
| Unanswerable questions declined | 100% | 100% |
| Answers naming something only seen in a sidebar or feed | 0 | 0 |
| First word, p50 | 0.26 s | 0.34 s |

On real memories, where captured pages are long, answers took 1.5 to 4.5
seconds, with the first words after about one second (measured in Phase 6).
Qwen3-4B was chosen over Phi-4-mini on the three-day set (ADR 0011). On its
30 questions at that time Qwen scored 100% and Phi 96% of the answerable
ones, and Phi wrongly declined 7%.

## How Engram forgets

A recorder keeps everything and remembers nothing. Engram is built the
other way round.

A day's raw captures are not the memory. They are the material
a memory is made from. When a day is over, and your Mac is idle and plugged
in, Engram consolidates it: it groups the day into episodes, stretches of
related work split by breaks and changes of topic. Each episode gets a short
title and a few sentences saying what you were doing, and each sentence
points back to the captures it came from. Then it writes the day in a few
sentences. That is what you see the next morning on the Recall page:
yesterday's episodes with their times, how long you were focused, and the
things you said you would do (ADR 0013).

Once a day has been consolidated, its raw captures can be allowed to fade,
the way the details of an ordinary afternoon do. You choose how quickly in
Settings: Never (the starting point), Gentle (30 days), Balanced (14 days)
or Brisk (7 days). Before anything fades for the first time, Engram shows
you how many captures would go. Some things never fade:

- **the episodes and day summaries**, which stay, so the shape of your past
  remains searchable;
- **anything you Keep**, from a memory or from a Recall source;
- **anything Engram has recently used to answer you**, because recalling a
  memory strengthens it, as it does in a brain.

When a capture fades it is removed completely, from the database, from the
search indexes and, after the next clean-up, from the disk. The Ledger
notes how many went (ADR 0014).

## How capture works

Capture is automatic. When a window has been in front for 30 seconds,
Engram captures it, and while you stay on it Engram looks again every 2
minutes and saves only if the content meaningfully changed, for example
after you scroll to a new section (ADR 0010). Both times are adjustable in
Settings. To save the window in front for good right now, press Keep
(Option-Shift-K). On YouTube, Spotify and similar sites Engram keeps the
video or song title, not the recommendations and feed around it.

Engram reads the window's actual text through the macOS Accessibility API
when you allow it: a web page's content and address, a document in an
editor. It never reads password fields. When Accessibility is off or an app
exposes nothing, it falls back to reading the screen with Apple's Vision
OCR (ADR 0009). Captured text is cleaned with plain rules, never rewritten
by the language model, which was found to invent content. It is redacted
and checked for noise. Near-duplicates are never stored. Notification and
permission dialogs are ignored. The Ledger shows each capture's trigger and
whether its text was read from the app or from the screen.

Measured on an M5 MacBook Air (`scripts/compare_ocr.py` and
`app/src-tauri/examples/ax_probe.rs`):

| text source | time per capture | CPU |
|---|---|---|
| Accessibility (Chrome page, VS Code window) | 35 to 136 ms | 8 to 27 ms |
| Apple Vision OCR (Retina window) | 92 to 107 ms | 67 to 92 ms |
| Tesseract (replaced) | 158 to 258 ms | 156 to 256 ms |

Accessibility returns the whole page, not just the visible part, so on the
web scrolling is not a change; recapture matters when a page's content
itself changes. VS Code exposes its file tree and only the lines around the
cursor unless its own screen reader mode is on
(`"editor.accessibilitySupport": "on"`), so Engram keeps the file path and
that partial text.

## Storage

Everything Engram keeps is in one encrypted file,
`~/Library/Application Support/dev.engram.app/data/memory.db`: SQLite with
SQLCipher (AES-256) for encryption, FTS5 for keyword search and sqlite-vec
for vector search (ADR 0007). The key is a random 256-bit value stored in
your macOS Keychain and handed to the engine over stdin (ADR 0008).

Search is hybrid: keyword (BM25) and meaning (cosine similarity) rankings are
merged with reciprocal rank fusion, and can be limited by time and app.
Identical text is stored once. Activity is kept as sessions with durations,
which pause when you are idle for five minutes, lock the screen or the Mac
sleeps; the Dashboard shows today's time per app.

`ai-engine/scripts/benchmark_store.py` on an M5 MacBook Air, 10,000
synthetic memories:

| | p50 | p95 |
|---|---|---|
| hybrid search | 29.7 ms | 36.6 ms |
| keyword only | 8.4 ms | 9.4 ms |
| vector only | 20.1 ms | 25.2 ms |

Inserting takes about 0.3 ms per memory (plus embedding), and 10,000
memories take 25.8 MB. The full capture path, idle cost and a week's index
size are in [docs/benchmarks.md](docs/benchmarks.md).

On the first start after updating from an earlier version, Engram moves the
old plain `engram.db` and `chroma/` into a `backup-before-phase3-...` folder
next to `data/` and imports everything into the encrypted store. Delete that
backup folder once you have checked your memories came across, since it is
not encrypted.

## Tech Stack

- **Frontend:** React, TypeScript, Vite, Tailwind CSS
- **Desktop shell:** Tauri v2 (Rust)
- **AI engine:** Python, FastAPI, llama.cpp (Metal) with Qwen3-4B-Instruct, sentence-transformers, faster-whisper, Apple Vision OCR
- **Storage:** one SQLite file: SQLCipher (encryption), FTS5 (keywords), sqlite-vec (vectors)

## Architecture (high level)

┌─────────────────────┐ IPC ┌──────────────────────┐
│ React Frontend │ <───────────> │ Tauri / Rust Shell │
│ (Tailwind UI) │ │ (native window, │
└─────────────────────┘ │ OS-level access) │
└──────────┬────────────┘
│ local HTTP
▼
┌──────────────────────┐
│ Python AI Sidecar │
│ (FastAPI + llama.cpp)│
└──────────┬────────────┘
│
▼
┌──────────────────────┐
│ SQLite: SQLCipher, FTS5, sqlite-vec │
│ (local storage only) │
└──────────────────────┘

## Development on macOS

### Prerequisites

- Apple Silicon Mac running a recent macOS
- Xcode Command Line Tools: `xcode-select --install`
- Homebrew packages: `brew install python@3.11 node cmake`
- Rust via rustup (make sure `~/.cargo/bin` is on your PATH)

### Python engine

Create the virtual environment and install the pinned dependencies.
llama-cpp-python is compiled from source, and the `CMAKE_ARGS` setting
builds it with Metal so the language model runs on the GPU:

```bash
cd ai-engine
python3.11 -m venv .venv
CMAKE_ARGS="-DGGML_METAL=on" .venv/bin/pip install -r requirements.txt
```

`requirements.in` lists the top-level dependencies and
`requirements-dev.txt` the development tools (pytest, PyInstaller);
`requirements.txt` is the lock generated from them on macOS.

### Models (one-time, explicit download)

The engine never downloads anything while it runs. Install the three
models once; every file is pinned to a revision and checked against a
SHA-256 hash:

```bash
ai-engine/.venv/bin/python ai-engine/scripts/fetch_models.py
```

They go to `~/Library/Application Support/dev.engram.app/models`: the
answer model Qwen3-4B-Instruct-2507 (2.5 GB), the embedding model and the
speech model. Use `--verify` to check an existing install. The old
TinyLlama file, if you have one, is no longer used and can be deleted.

If you have memories from before the macOS move in `ai-engine/data`,
copy them into the app data directory once (this never moves or
overwrites anything):

```bash
ai-engine/.venv/bin/python ai-engine/scripts/migrate_dev_data.py
```

### Build the sidecar and run the app

```bash
scripts/build-sidecar.sh
cd app
npm install
npm run tauri dev
```

`build-sidecar.sh` packages the engine with PyInstaller into
`app/src-tauri/binaries/engram-ai-engine-aarch64-apple-darwin`. The app
starts it, shows "Starting Engram" until it answers, and stops it on
quit.

### Working on the engine without rebuilding the sidecar

Run the engine from the venv, then start the app with
`ENGRAM_DEV_ENGINE=1` so it connects to that engine instead of
spawning the sidecar. The engine requires a token, so pick one and use the
same token and port in both terminals:

The engine also needs the database key on stdin; the app creates it in the
Keychain the first time it runs, and `security` reads it back. Because
`security` is not the app, macOS asks each time whether it may read the item:
choose **Allow**, not Always Allow, so that only Engram itself keeps standing
access to the key. The app never shells out to `security`; it reads the key
through the Keychain API.

```bash
export ENGRAM_TOKEN="$(openssl rand -hex 32)" ENGRAM_PORT=8765
echo "$ENGRAM_TOKEN"   # copy this into the second terminal
cd ai-engine
security find-generic-password -s dev.engram.app -a database-key -w | \
ENGRAM_DEV_ORIGIN=http://localhost:1420 \
ENGRAM_DATA_DIR="$HOME/Library/Application Support/dev.engram.app/data" \
ENGRAM_MODEL_DIR="$HOME/Library/Application Support/dev.engram.app/models" \
.venv/bin/python main.py
```

```bash
export ENGRAM_TOKEN=<the same token> ENGRAM_PORT=8765
cd app
ENGRAM_DEV_ENGINE=1 npm run tauri dev
```

For API work without the models, `ENGRAM_FAKE_MODELS=1` swaps in
lightweight stand-ins (this is what the tests use).

`ENGRAM_DATA_DIR`, `ENGRAM_MODEL_DIR` and `TESSERACT_CMD` can also be
set for the app itself to override the default locations.

### Permissions

macOS asks for two permissions. Screen Recording is needed to read
window titles and capture on-screen text; grant it in System Settings,
Privacy & Security, Screen Recording (the Settings page in Engram shows
the current status and has a button that opens the pane), then restart
Engram. The microphone is requested the first time you press Record.
During `npm run tauri dev` macOS attributes both permissions to the
terminal app you launched it from.

### Tests

```bash
cd ai-engine && .venv/bin/python -m pytest tests/ -v
cd app && npm run build && npm test
cd app/src-tauri && cargo check && cargo test --lib
scripts/verify-network-zero.sh
ai-engine/.venv/bin/python ai-engine/scripts/benchmark_store.py
```

Evaluations and benchmarks, which need the real models (results go to
`docs/eval/` and `docs/benchmarks/`):

```bash
ai-engine/.venv/bin/python ai-engine/scripts/eval_recall.py --fixture workday --save
ai-engine/.venv/bin/python ai-engine/scripts/eval_recall.py --fixture recall --save
ai-engine/.venv/bin/python scripts/bench/engine_bench.py
python3 scripts/bench/idle.py          # with Engram running
python3 scripts/bench/report.py        # writes docs/benchmarks.md
```

### Existing memories from before Phase 2

Memories saved before the trust baseline were not redacted or checked
for noise. To see what would change, run the dry run; add `--apply` to
make the changes, which backs up the database and index first:

```bash
ai-engine/.venv/bin/python ai-engine/scripts/clean_existing_memories.py
```

## Philosophy

Everything runs locally. No user data — screen content, audio,
notes, ever leaves the device. This is a deliberate constraint,
not a limitation.
