<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/brand/glyph-dark.svg">
    <img src="assets/brand/glyph-light.svg" width="88" alt="">
  </picture>
</p>

<h1 align="center">Engram</h1>

<p align="center"><b>A private memory for your Mac: it remembers what you saw, condenses each day into what mattered, and lets the rest fade, without anything leaving your Mac.</b></p>

<p align="center">
  <a href="https://github.com/imhammad/engram/actions/workflows/ci.yml"><img src="https://github.com/imhammad/engram/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
</p>

https://github.com/user-attachments/assets/5f048aeb-e739-4073-ad84-f18520d07ecb

<p align="center"><sub>Engram in demo mode, with an invented workday: the dashboard, yesterday's recap, and three questions answered with their sources.</sub></p>

## How it works in 60 seconds

- **It notices.** When a window stays in front for 30 seconds, Engram reads its text, preferably from the app itself through Accessibility, otherwise with on-device OCR. Terminals, password managers and private windows are never read, and secrets are removed before anything is saved.
- **It keeps it safe.** Everything goes into one encrypted file on your Mac. The key is in your Keychain, and the engine answers only the app.
- **It condenses.** When a day is over, its traces are grouped into episodes, stretches of related work, and each one is summarised in a sentence or two that cites its sources.
- **It answers.** Press Option-Space anywhere and ask. Times come from code, words come from your own memories with numbered sources, and when nothing supports an answer it says "I couldn't find that in your memories."
- **It forgets, if you want it to.** Once a day is summarised, its raw captures can fade after 7, 14 or 30 days, except what you kept or recently used. This is off until you choose it.
- **It stays here.** The models run on your Mac. Nothing is sent anywhere, and the tests check that.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/readme/timeline-dark.svg">
  <img src="assets/readme/timeline-light.svg" alt="One invented day: captured traces condense into six episodes, and the raw traces fade">
</picture>

## Install

Engram runs on Apple Silicon Macs. It is built and tested on a recent macOS, and needs about 3 GB of disk space for its models.

1. **Download** `Engram_0.1.0_aarch64.dmg` from [Releases](https://github.com/imhammad/engram/releases), open it and drag Engram to Applications.
2. **Install the models, once.** Engram never downloads anything itself. Download `install-models.sh` from the same release and run it in Terminal:
   ```bash
   zsh ~/Downloads/install-models.sh
   ```
   It fetches the three models (about 2.7 GB) from Hugging Face and checks every file against a pinned SHA-256 hash.
3. **Open it the first time.** The app is not signed with an Apple Developer ID yet, so macOS blocks it the first time:
   - Open Engram from Applications. macOS says it can't verify the developer. Click **Done**, not Move to Trash.
   - Open **System Settings > Privacy & Security**, scroll down to the message about Engram, and click **Open Anyway**. Confirm with your password.
   - From then on Engram opens normally.
4. **Allow what it asks for.**
   - **Keychain:** when macOS asks whether Engram may use "dev.engram.app" in your Keychain, enter your password and choose **Always Allow**. That's where the database key lives.
   - **Screen Recording and Accessibility** (System Settings > Privacy & Security): needed to read window titles and text. Engram's Settings page shows their status. Restart Engram after granting them.

If macOS instead says the app "is damaged", the download was quarantined. Run `xattr -dr com.apple.quarantine /Applications/Engram.app` and open it again. To build it yourself instead, see [Development](#development-on-macos).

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

## Capture

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/readme/capture-dark.svg">
  <img src="assets/readme/capture-light.svg" alt="Capture: a window in front is read, filtered, cleaned and stored encrypted on the Mac">
</picture>

A window that stays in front for 30 seconds is captured, and looked at again every 2 minutes while you stay on it. A new capture is saved only if the content really changed. Both times can be changed in Settings. To keep the window in front for good, press Keep (Option-Shift-K).

- **Reading:** Engram reads the window's real text through the macOS Accessibility API: a web page's content and address, or a document in an editor. Password fields are never read. When an app exposes nothing, it falls back to Apple's Vision OCR (ADR [0009](docs/decisions/0009-text-source-order.md)).
- **Cleaning:** text is cleaned with plain rules, never rewritten by the language model, which was found to invent content (ADR [0010](docs/decisions/0010-change-aware-recapture-no-llm-rewriting.md)).
- **Media pages:** on YouTube, Spotify and similar sites only the video or song title is kept, never the recommendations around it.
- **Never captured:** excluded apps, private windows and system dialogs. Every attempt, saved or not, is listed on the Ledger page with its reason (ADR [0006](docs/decisions/0006-exclusions-redaction-quality-gate.md)).

## Consolidation

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/readme/consolidation-dark.svg">
  <img src="assets/readme/consolidation-light.svg" alt="Consolidation: a day's traces grouped into four episodes, each with a short cited summary">
</picture>

When a day is over (at 4 AM, so a late evening counts as the evening it started in), and while your Mac is idle and plugged in, Engram groups the day into episodes:
- **Grouping:** breaks over 20 minutes, changes of topic and blocks over 3 hours start a new episode.
- **Summaries:** the local model writes each episode a short title and a sentence or two citing its captures. Then it writes the day.
- **Numbers:** times and totals are computed by code.
- **Open loops:** "remind me to…" in your own notes is found by rules.

The next morning, the Recall page shows yesterday. More in [Consolidation and forgetting](docs/consolidation-and-forgetting.md) and ADR [0013](docs/decisions/0013-consolidation.md).

## Recall

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/readme/recall-dark.svg">
  <img src="assets/readme/recall-light.svg" alt="Recall: a question is routed to activity, summary or content, answered with citations, and checked">
</picture>

Ask in plain words, in the app or from the ask bar (Option-Space):
- **Activity** ("How long was I in Chrome today?") is answered from your sessions by code, so the numbers are exact.
- **Summaries** ("What did I do yesterday?") come from the day's episodes.
- **Content** ("What was that article about?") searches by keyword and meaning, limited to the time and app the question mentions. The model then answers only from what it found, citing every sentence.
- **"Last" and "latest"** questions are decided by time, not by the best match.
- **Time phrases** ("last night", "on Tuesday", "2 hours ago") are worked out by code in your time zone.

A check afterwards removes uncited sentences, broken fragments, and names the sources never mention. The answer model is Qwen3-4B-Instruct-2507 (Apache 2.0), running on the GPU through llama.cpp (ADRs [0011](docs/decisions/0011-answer-model.md), [0012](docs/decisions/0012-recall-pipeline.md)).

## Forgetting

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/readme/forgetting-dark.svg">
  <img src="assets/readme/forgetting-light.svg" alt="Forgetting: raw traces fade with age after their day is summarised, except kept and recently used ones">
</picture>

A recorder keeps everything and remembers nothing. Engram works the other way round. Once a day has been consolidated, its raw captures can fade the way the details of an ordinary afternoon do. You choose how soon in Settings: Never (where it starts), Gentle (30 days), Balanced (14) or Brisk (7). Before anything fades for the first time, Engram shows how many captures would go.

These never fade:
- episodes and day summaries;
- anything you kept;
- anything Engram recently used to answer you.

A faded capture is removed completely: from the database, from the search indexes and, after the next clean-up, from the disk (ADR [0014](docs/decisions/0014-forgetting-by-design.md)).

## What leaves your Mac: nothing

- **The engine:** it listens only on 127.0.0.1, on a random port, and answers only requests carrying a secret made fresh at every launch, so web pages and other programs can't read your memories through it. It makes no outbound connections.
- **The models:** they are downloaded once, by you, and checked against pinned hashes.
- **The proof:** every API test runs with outbound sockets and DNS blocked ([`test_api.py`](ai-engine/tests/test_api.py)). [`scripts/verify-network-zero.sh`](scripts/verify-network-zero.sh) runs the real engine with the real models in a macOS sandbox that denies all outbound traffic, then saves and finds a memory. A front-end test checks that no page loads anything from another host.

What is stored, who can read it and what each permission allows is on one page: [the security write-up](docs/threat-model.md).

## Results, honestly

Measured on an M5 MacBook Air with 16 GB. [Evaluations](docs/eval/README.md), [benchmarks](docs/benchmarks.md).

| | Result | Caveat |
| --- | --- | --- |
| Workday set: first run on 43 questions written beforehand | **94%** answered correctly | The only result here that was unseen |
| Workday set now (50 questions) | 100% | Not independent: the pipeline was fixed against its misses |
| Three-day set (35 questions) | 97%; "What was I coding on Friday?" is still too vague | Written alongside the pipeline |
| Supporting memory among the first 5 sources | 100% on both sets | Small, synthetic sets |
| Unanswerable questions declined | 100% on both sets | |
| Answers naming something only seen in a sidebar or feed | 0 | |
| First word of an answer | about 0.3 s on synthetic memories | About 1 s on real memories, where pages are long; a full answer takes 1.5 to 4.5 s |
| Saving one capture | 17 ms | Plus 223 ms when OCR is needed |
| Disk use | about 9 MB per week | Synthetic text from a small word list; real text will take more |
| CPU in the background | 0.4% of one core | With the Mac left untouched; the cost while you work is not measured |

The sets are small and written by the author of the pipeline. Read them as "still passes these", not as accuracy on your memories.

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
| On a workday set of 43 questions written beforehand, the first run answered 94% correctly. After fixes aimed at its misses, and more questions, it answers all 50, which is no longer an unseen result | [First run](docs/eval/workday-first-run.md), [current](docs/eval/workday.md) |
| "Today" lasts until 4 AM | [`test_timeparse.py`](ai-engine/tests/test_timeparse.py), [`test_just_after_midnight_today_includes_the_evening_and_says_so`](ai-engine/tests/test_recall.py) |
| Forgetting is off until you choose it, and never removes what you kept | [`test_forgetting_is_off_by_default_and_previews_counts`, `test_forgetting_respects_pins_recall_and_keeps_episodes`](ai-engine/tests/test_consolidation.py) |
| On synthetic memories answers start in under a second (about one second on real ones) | First word 0.32 s p50 in [the workday evaluation](docs/eval/workday.md), and 0.78 s p50 over a synthetic week in [the benchmarks](docs/benchmarks.md) |
| A capture costs about 17 ms, and a synthetic week about 9 MB on disk (random text from a small word list, so expect more from real text) | [docs/benchmarks.md](docs/benchmarks.md) |
| With the Mac left untouched, Engram uses under 1% of one CPU core (its cost while you work has not been measured) | 0.4% average over 10 minutes for the app and engine together, about 1 GB of memory, mostly the models ([docs/benchmarks.md](docs/benchmarks.md)) |
| Shortcuts that clash with the system are refused | [`shortcut_conflicts_are_caught`](app/src-tauri/src/overlay.rs) |

## Decisions

Each significant decision is recorded with its context and its consequences, in [docs/decisions](docs/decisions/README.md):

- [0002](docs/decisions/0002-model-memory-like-a-brain.md) Model memory like a brain
- [0003](docs/decisions/0003-data-and-model-locations.md) Where data and models live, and a network-zero runtime
- [0005](docs/decisions/0005-engine-authentication-and-transport.md) Engine authentication and transport
- [0006](docs/decisions/0006-exclusions-redaction-quality-gate.md) Exclusions, redaction and the quality gate
- [0007](docs/decisions/0007-single-sqlite-store.md) One SQLite file with sqlite-vec and FTS5
- [0008](docs/decisions/0008-encryption-at-rest.md) Encryption at rest and Keychain key handling
- [0009](docs/decisions/0009-text-source-order.md) Accessibility first, Vision OCR as the fallback
- [0010](docs/decisions/0010-change-aware-recapture-no-llm-rewriting.md) Change-aware recapture, and no LLM rewriting
- [0011](docs/decisions/0011-answer-model.md) Qwen3-4B as the answer model
- [0012](docs/decisions/0012-recall-pipeline.md) The Recall pipeline: routing, grounding and abstention
- [0013](docs/decisions/0013-consolidation.md) Consolidation into episodes and days
- [0014](docs/decisions/0014-forgetting-by-design.md) Forgetting by design
- [0015](docs/decisions/0015-the-presence.md) The presence: menu bar, the mark, shortcuts
- [0016](docs/decisions/0016-proof.md) Proof: claims backed by tests and measurements
- [0017](docs/decisions/0017-identity-and-release.md) Identity and the first release

The look is described in [docs/identity.md](docs/identity.md).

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

## History

Engram began as a Windows project and was rebuilt for macOS phase by phase. The notes from the original build are in [docs/history.md](docs/history.md), and the current state is in [PROJECT_STATUS.md](PROJECT_STATUS.md).

## License

[MIT](LICENSE).
