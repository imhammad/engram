"""Write docs/benchmarks.md from the results in docs/benchmarks/*.json.

    python3 scripts/bench/report.py
"""

import json
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "docs" / "benchmarks"


def ms(d):
    return f"{d['p50']:.0f} ms / {d['p95']:.0f} ms" if d["p50"] >= 10 else f"{d['p50']:.1f} ms / {d['p95']:.1f} ms"


def s(d):
    return f"{d['p50']:.2f} s / {d['p95']:.2f} s"


def machine() -> str:
    def sysctl(name):
        return subprocess.run(["sysctl", "-n", name], capture_output=True, text=True).stdout.strip()
    chip = sysctl("machdep.cpu.brand_string") or "unknown chip"
    ram = int(sysctl("hw.memsize") or 0) / 2**30
    macos = subprocess.run(["sw_vers", "-productVersion"], capture_output=True, text=True).stdout.strip()
    return f"{chip}, {ram:.0f} GB memory, macOS {macos}"


def main() -> None:
    engine = json.loads((OUT / "engine.json").read_text())
    idle_path = OUT / "idle.json"
    idle = json.loads(idle_path.read_text()) if idle_path.exists() else None
    a = engine["assumptions"]
    lines = [
        "# Benchmarks",
        "",
        f"Measured on a MacBook Air ({machine()}). Every number below comes from a script in "
        "[`scripts/bench`](../scripts/bench) and its raw output in [`docs/benchmarks/`](benchmarks/). "
        "Re-run them and then `python3 scripts/bench/report.py` to refresh this page.",
        "",
        "## Running in the background",
        "",
    ]
    if idle:
        lines += [
            f"[`idle.py`](../scripts/bench/idle.py), {idle['minutes']} minutes with Engram in the background and the Mac left untouched, so not the cost while working "
            f"({idle['build']}), measured {idle['date']}. CPU is the share of one core, from CPU time over wall time.",
            "",
            "| Process | CPU average | CPU p95 (5 s samples) | Memory average | Memory peak |",
            "| --- | --- | --- | --- | --- |",
        ]
        for k, label in (("app", "App (window tracking, mark, panels)"), ("engine", "Engine (models loaded)")):
            p = idle[k]
            lines.append(f"| {label} | {p['cpu_avg_pct']:.1f}% | {p['cpu_p95_pct']:.1f}% | "
                         f"{p['rss_avg_mb']:.0f} MB | {p['rss_max_mb']:.0f} MB |")
        t = idle["total"]
        lines += [f"| **Total** | **{t['cpu_avg_pct']:.1f}%** | | **{t['rss_avg_mb']:.0f} MB** | |", "",
                  "The engine's memory is mostly the three models (the answer model is memory-mapped, so macOS "
                  "can page it out under pressure). Not included: the WebKit processes macOS starts to draw "
                  "Engram's windows, which are not children of the app and cannot be attributed reliably.", ""]
    else:
        lines += ["Not measured yet: run `python3 scripts/bench/idle.py` with Engram open.", ""]

    ans = engine["answers"]
    idx = engine["index"]
    lines += [
        "## Capturing, searching and answering",
        "",
        f"[`engine_bench.py`](../scripts/bench/engine_bench.py), measured {engine['date']}, on a fresh encrypted "
        f"store filled through the engine's own endpoints with a synthetic week: {a['days']} days of "
        f"{a['captures_per_day']} captures (about {a['avg_chars']:,} characters each) and "
        f"{a['switches_per_day']} window switches a day. That volume is an assumption, roughly an 8-hour day "
        "with the default 30-second dwell and 2-minute recheck.",
        "",
        "| Measure | p50 / p95 |",
        "| --- | --- |",
        f"| Saving one capture (clean-up, redaction, quality gate, embedding, encrypted insert, connection check) | {ms(engine['capture_ms'])} |",
    ]
    if engine.get("ocr_full_window_ms"):
        lines.append(f"| Reading a full 1440x900 window with Apple Vision OCR (only when an app gives no Accessibility text) | {ms(engine['ocr_full_window_ms'])} |")
    lines += [
        f"| Recording a window switch | {ms(engine['activity_switch_ms'])} |",
        f"| Search over the week: embedding the question | {ms(engine['query_embed_ms'])} |",
        f"| Search over the week: keyword + vector ranking and fusion | {ms(engine['search_ms'])} |",
    ]
    if ans:
        lines += [
            f"| Answer, first word ({ans['model']}) | {s(ans['first_token_s'])} |",
            f"| Answer, complete | {s(ans['full_answer_s'])} |",
        ]
    lines += [
        "",
        f"**Index size:** {idx['traces']:,} captures took {idx['bytes'] / 1e6:.1f} MB on disk, encrypted, with their "
        f"keyword and vector indexes: about {idx['bytes_per_trace'] / 1000:.0f} KB per capture and "
        f"**{idx['mb_per_week']:.0f} MB per week** at this volume. A year would be roughly "
        f"{idx['mb_per_week'] * 52 / 1000:.1f} GB, or less with forgetting turned on. The text is random words from a list of about 130, which makes a small "
        "keyword index, so real text will probably take more.",
        "",
    ]
    if ans:
        lines += [f"The ten answer questions ask about facts hidden among the week's captures; {ans['found']} of "
                  f"{ans['questions']} answers contained the fact.", ""]
    lines += [
        "Answer quality is measured separately, in [the Recall evaluations](eval/README.md).",
        "",
        "## Not measured here",
        "",
        "- Reading text with Accessibility happens in the app, in Rust. It is capped at 6,000 elements, "
        "20,000 characters or 600 ms per capture.",
        "- Engine start-up, about 30 seconds for the packaged sidecar (onefile unpacking plus model loading), "
        "is noted in ADR 0004.",
    ]
    (REPO / "docs" / "benchmarks.md").write_text("\n".join(lines) + "\n")
    print("wrote docs/benchmarks.md")


if __name__ == "__main__":
    main()
