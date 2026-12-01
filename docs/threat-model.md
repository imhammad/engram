# Engram security, on one page

Engram reads your screen so that you can ask about it later. That makes it a
target worth explaining. This page covers what is stored, who can read it,
and what each macOS permission allows. Each claim links to the test or
script that checks it. It reflects the state after Phase 8.

## What is stored, and where

Everything is under `~/Library/Application Support/dev.engram.app`.

| What | Where | Protection |
| --- | --- | --- |
| Captures, notes, transcripts, activity sessions, the Ledger, Recall history, episodes, day summaries, open loops, settings | `data/memory.db`, one SQLite file | SQLCipher, AES-256. The file is unreadable without the key ([`test_database_file_is_encrypted`](../ai-engine/tests/test_store.py), [`test_wrong_key_cannot_open_the_database`](../ai-engine/tests/test_store.py)) |
| The database key, 256 random bits | Login Keychain, item `dev.engram.app` | Read by the app through the Security framework and passed to the engine on stdin; never in argv, the environment or logs ([`test_key_comes_from_stdin_and_never_reaches_env_or_logs`](../ai-engine/tests/test_store.py)) |
| Models | `models/` | Downloaded once by `fetch_models.py`, pinned to revisions and SHA-256 hashes |
| Shortcut and mark position preferences | `presence.json` | No content |

**Not stored:**
- **Screenshots:** only held in memory while OCR runs.
- **Audio:** a temporary file that is deleted right after transcription.
- **Excluded windows:** neither their text nor their titles. The Ledger records them as `[excluded]` ([`test_excluded_window_is_never_captured`](../ai-engine/tests/test_api.py)).
- **Video and music pages:** only their title is kept, not the feed or recommendations around it ([`test_capture_of_a_video_keeps_only_its_title`](../ai-engine/tests/test_media.py)).

**Removed before saving:** emails, phone numbers, card numbers, API keys and tokens, private keys, secret-looking `KEY=value` pairs and long random strings ([`test_redact.py`](../ai-engine/tests/test_redact.py), [`test_screen_capture_is_redacted_and_logged`](../ai-engine/tests/test_api.py)). These are heuristics: they reduce what is kept, but they cannot promise that nothing sensitive is ever captured from an ordinary window.

**Forgetting**, which is off until you choose it, deletes raw captures older than the chosen window from the database and its indexes once their day has been summarised (ADR 0014).

## Who can read it

| Who | Can they? | Why |
| --- | --- | --- |
| Anyone on the network | No | The engine listens on 127.0.0.1 only and makes no outbound connections. The test suite runs the whole API with outbound sockets and DNS blocked ([`test_network_guard_itself_blocks_outside_addresses`](../ai-engine/tests/test_api.py)), and [`scripts/verify-network-zero.sh`](../scripts/verify-network-zero.sh) runs the real engine in a macOS sandbox that denies every outbound connection. No page of the interface loads anything from another host ([`no-remote.test.tsx`](../app/src/__tests__/no-remote.test.tsx)) |
| A web page in your browser | No | Every request needs a per-launch 256-bit token in a custom header, and CORS approves only the app's own origins ([`test_missing_token_is_rejected`](../ai-engine/tests/test_api.py), [`test_preflight_from_other_origin_gets_no_cors_approval`](../ai-engine/tests/test_api.py)) |
| Another program on the Mac | Only with the token | The port is random at every launch and requests without the token are refused |
| Malware running as you | Partly | It can copy `memory.db` but not read it. It could ask the Keychain for the key (macOS may prompt), read the engine's token from its environment, or read the engine's memory. Engram does not defend against this |
| Someone with a copy of the file (a backup, a synced folder) | No | They get ciphertext, unless they also have your Keychain |
| Other users of this Mac | No | Normal home-folder permissions |

## What each permission allows, and what Engram does with it

| Permission | It would allow | Engram uses it to |
| --- | --- | --- |
| Screen & System Audio Recording | Seeing every window's pixels and title | Read the front window's title, and capture that window after it has been in front for 30 seconds (and again on the recapture interval), or when you press Keep |
| Accessibility | Reading, and in principle controlling, other apps' interfaces | Only read the focused window of the front app at capture time. It never reads password fields ([`secure_fields_are_recognised`](../app/src-tauri/src/ax.rs)), never presses or types, and stops after 6,000 elements, 20,000 characters or 600 ms |
| Microphone | Recording audio at any time | Record only while you press Record, for 8 seconds, and transcribe on the Mac |
| Automation (Chrome and similar) | Sending any AppleScript command to that browser | Ask only whether the front window is incognito, so it can be skipped |
| Global shortcuts | Nothing beyond the registered keys | Receive only the ask and Keep combinations. Engram never sees other keystrokes and asks for no Input Monitoring |

Engram asks for no Full Disk Access, Contacts, Calendars or Location. During
development, Screen Recording and Accessibility belong to the terminal that
runs `npm run tauri dev`, which means anything else run from that terminal
has them too.

## Out of scope

- **Someone with your unlocked Mac.** Engram's own window shows your memories, and so does screen sharing.
- **Losing the Keychain item.** The database cannot be recovered without it.
- **Supply-chain attacks.** Pinned hashes catch a changed download, but not a model that was already malicious when it was pinned.
- **Private windows:**
  - Safari private windows cannot be detected.
  - Chrome, Edge and Brave incognito windows are recognised only if you allow Automation.
  - Firefox private windows are recognised by their title.
- **Crashes.** If the app crashes, the engine notices within about two seconds and shuts itself down.
