# Benchmarks

Measured on a MacBook Air (Apple M5, 16 GB memory, macOS 27.0.1). Every number below comes from a script in [`scripts/bench`](../scripts/bench) and its raw output in [`docs/benchmarks/`](benchmarks/). Re-run them and then `python3 scripts/bench/report.py` to refresh this page.

## Running in the background

[`idle.py`](../scripts/bench/idle.py), 10.1 minutes with Engram in the background and the Mac left untouched, so not the cost while working (debug build (npm run tauri dev)), measured 2026-11-29. CPU is the share of one core, from CPU time over wall time.

| Process | CPU average | CPU p95 (5 s samples) | Memory average | Memory peak |
| --- | --- | --- | --- | --- |
| App (window tracking, mark, panels) | 0.1% | 0.2% | 53 MB | 66 MB |
| Engine (models loaded) | 0.3% | 0.4% | 912 MB | 1290 MB |
| **Total** | **0.4%** | | **965 MB** | |

The engine's memory is mostly the three models (the answer model is memory-mapped, so macOS can page it out under pressure). Not included: the WebKit processes macOS starts to draw Engram's windows, which are not children of the app and cannot be attributed reliably.

## Capturing, searching and answering

[`engine_bench.py`](../scripts/bench/engine_bench.py), measured 2026-11-29, on a fresh encrypted store filled through the engine's own endpoints with a synthetic week: 7 days of 150 captures (about 2,500 characters each) and 300 window switches a day. That volume is an assumption, roughly an 8-hour day with the default 30-second dwell and 2-minute recheck.

| Measure | p50 / p95 |
| --- | --- |
| Saving one capture (clean-up, redaction, quality gate, embedding, encrypted insert, connection check) | 17 ms / 20 ms |
| Reading a full 1440x900 window with Apple Vision OCR (only when an app gives no Accessibility text) | 223 ms / 229 ms |
| Recording a window switch | 2.4 ms / 2.9 ms |
| Search over the week: embedding the question | 2.4 ms / 3.2 ms |
| Search over the week: keyword + vector ranking and fusion | 1.2 ms / 1.6 ms |
| Answer, first word (Qwen3-4B-Instruct-2507-Q4_K_M.gguf) | 0.78 s / 1.00 s |
| Answer, complete | 1.25 s / 1.40 s |

**Index size:** 1,050 captures took 9.5 MB on disk, encrypted, with their keyword and vector indexes: about 9 KB per capture and **9 MB per week** at this volume. A year would be roughly 0.5 GB, or less with forgetting turned on. The text is random words from a list of about 130, which makes a small keyword index, so real text will probably take more.

The ten answer questions ask about facts hidden among the week's captures; 10 of 10 answers contained the fact.

Answer quality is measured separately, in [the Recall evaluations](eval/README.md).

## Not measured here

- Reading text with Accessibility happens in the app, in Rust. It is capped at 6,000 elements, 20,000 characters or 600 ms per capture.
- Engine start-up, about 30 seconds for the packaged sidecar (onefile unpacking plus model loading), is noted in ADR 0004.
