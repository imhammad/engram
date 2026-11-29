"""Idle cost of a running Engram on this Mac: CPU and memory of the app and engine.

    python3 scripts/bench/idle.py               # 10 minutes
    python3 scripts/bench/idle.py --minutes 2   # quicker

Start Engram first (the built app, or `npm run tauri dev`) and leave the Mac
alone while it runs. Engram keeps polling the front window every 5 seconds
and rechecks it on the recapture interval, so "idle" here means Engram in
the background, not the Mac switched off.

Every 5 seconds it reads each process's total CPU time and resident memory
with `ps`. CPU is computed from the change in CPU time over wall time, so it
is exact rather than ps's decaying %CPU. Standard library only. Writes
docs/benchmarks/idle.json.
"""

import argparse
import json
import subprocess
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def processes() -> dict[str, list[int]]:
    """pids of the Engram app and its engine (the sidecar is two processes)."""
    out = subprocess.run(["ps", "-axo", "pid=,comm="], capture_output=True, text=True).stdout
    found: dict[str, list[int]] = {"app": [], "engine": []}
    for line in out.splitlines():
        pid, _, comm = line.strip().partition(" ")
        if comm.endswith("/engram-ai-engine") or "engram-ai-engine-" in comm:
            found["engine"].append(int(pid))
        elif comm.endswith("Engram.app/Contents/MacOS/Engram") or comm.endswith("target/debug/app") \
                or comm.endswith("target/release/app"):
            found["app"].append(int(pid))
    return found


def cpu_seconds(time_field: str) -> float:
    """ps cputime: [[dd-]hh:]mm:ss.cc"""
    days, _, rest = time_field.rpartition("-")
    parts = [float(p) for p in rest.split(":")]
    while len(parts) < 3:
        parts.insert(0, 0.0)
    h, m, s = parts
    return (int(days) if days else 0) * 86400 + h * 3600 + m * 60 + s


def sample(pids: list[int]) -> tuple[float, int]:
    """(total CPU seconds, total RSS bytes) for these pids."""
    if not pids:
        return 0.0, 0
    out = subprocess.run(["ps", "-o", "time=,rss=", "-p", ",".join(map(str, pids))],
                         capture_output=True, text=True).stdout
    cpu, rss = 0.0, 0
    for line in out.splitlines():
        t, r = line.split()
        cpu += cpu_seconds(t)
        rss += int(r) * 1024
    return cpu, rss


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--minutes", type=float, default=10)
    parser.add_argument("--interval", type=float, default=5)
    args = parser.parse_args()

    procs = processes()
    if not procs["app"] or not procs["engine"]:
        raise SystemExit(f"Start Engram first (found app {procs['app']}, engine {procs['engine']}).")
    kind = "debug build (npm run tauri dev)" if any(
        "debug" in subprocess.run(["ps", "-o", "comm=", "-p", str(p)], capture_output=True, text=True).stdout
        for p in procs["app"]) else "built app"
    print(f"measuring {kind}: app {procs['app']}, engine {procs['engine']} for {args.minutes} min")

    start = time.monotonic()
    first = {k: sample(v) for k, v in procs.items()}
    prev, prev_t = first, start
    cpu_pct: dict[str, list[float]] = {"app": [], "engine": []}
    rss: dict[str, list[int]] = {"app": [], "engine": []}
    while time.monotonic() - start < args.minutes * 60:
        time.sleep(args.interval)
        now = time.monotonic()
        cur = {k: sample(v) for k, v in procs.items()}
        for k in procs:
            cpu_pct[k].append(100 * (cur[k][0] - prev[k][0]) / (now - prev_t))
            rss[k].append(cur[k][1])
        prev, prev_t = cur, now
    wall = prev_t - start

    def stats(k):
        p = sorted(cpu_pct[k])
        return {"cpu_avg_pct": 100 * (prev[k][0] - first[k][0]) / wall,
                "cpu_p95_pct": p[int(0.95 * (len(p) - 1))],
                "rss_avg_mb": sum(rss[k]) / len(rss[k]) / 1e6, "rss_max_mb": max(rss[k]) / 1e6}

    result = {"date": time.strftime("%Y-%m-%d"), "build": kind, "minutes": round(wall / 60, 1),
              "app": stats("app"), "engine": stats("engine")}
    result["total"] = {"cpu_avg_pct": result["app"]["cpu_avg_pct"] + result["engine"]["cpu_avg_pct"],
                       "rss_avg_mb": result["app"]["rss_avg_mb"] + result["engine"]["rss_avg_mb"]}
    out = REPO / "docs" / "benchmarks"
    out.mkdir(parents=True, exist_ok=True)
    (out / "idle.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
