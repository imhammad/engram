"""Engine benchmarks on this Mac: capture cost, index size, search and answer latency.

    ai-engine/.venv/bin/python scripts/bench/engine_bench.py            # real models
    ai-engine/.venv/bin/python scripts/bench/engine_bench.py --days 1   # quicker

Builds a fresh encrypted store in a temporary folder (nothing touches your
own memories) and fills it with a synthetic week through the engine's real
HTTP endpoints, the same path the app uses:

- capture cost: POST /capture/screen with Accessibility text (clean-up,
  redaction, quality gate, embedding, encrypted insert, connection check),
  plus Apple Vision OCR of a full-screen image (the fallback when there is no
  Accessibility text);
- index size: the encrypted database (with its keyword and vector indexes)
  after the week, per capture and per week;
- search latency: hybrid search (embedding the query + keyword + vector)
  over the week;
- answer latency: Recall questions about facts hidden in the week, time to
  first token and to the full answer, with the answer model.

The week's volume is an assumption, stated in the results: by default 150
captures and 300 window switches per day (about an 8-hour day with the
default 30-second dwell and 2-minute recheck). Writes docs/benchmarks/engine.json.
"""

import argparse
import io
import json
import os
import random
import secrets
import statistics
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
ENGINE = REPO / "ai-engine"
sys.path.insert(0, str(ENGINE))
APP_SUPPORT = Path.home() / "Library" / "Application Support" / "dev.engram.app"

WORDS = (
    "the a of to and in for on with by from is was are be this that it as at or an we you they project meeting "
    "invoice ledger migration database index query latency release branch commit review test build deploy staging "
    "customer report budget quarter goal design draft notes article paper chapter result method dataset model "
    "training accuracy error function class module import return value config server client request response "
    "token cache memory search vector keyword session window capture recall summary episode schedule email "
    "calendar flight hotel booking price order grocery recipe video music playlist lecture assignment deadline "
    "Monday Tuesday Wednesday Thursday Friday morning afternoon evening plan idea question answer issue ticket"
).split()

APPS = ["Google Chrome", "Visual Studio Code", "Notes", "Slack", "Mail", "Microsoft Word", "Preview", "Safari"]

# Facts hidden in the week, and the questions that should find them.
NEEDLES = [
    ("The parking spot for the offsite is level B3, bay 41.", "Where is my parking spot for the offsite?", "B3"),
    ("Kestrel API rate limit is 240 requests per minute per key.", "What is the Kestrel API rate limit?", "240"),
    ("The thesis draft is due to Professor Halden on 19 January.", "When is the thesis draft due?", "19 January"),
    ("Wi-Fi network for the Lisbon office is called Tejo-5G.", "What is the Lisbon office Wi-Fi called?", "Tejo"),
    ("Order 88213 of oat milk and espresso beans ships on Friday.", "When does order 88213 ship?", "Friday"),
    ("The Q1 marketing budget was approved at 42,000 dollars.", "What was the approved Q1 marketing budget?", "42,000"),
    ("Dr. Osei moved the lab meeting to room 3.14 at 2 pm.", "Where is the lab meeting now?", "3.14"),
    ("The failing test was test_refund_rounding in payments/tests.py.", "Which test was failing in payments?", "test_refund_rounding"),
    ("Grandma's lentil soup needs two bay leaves and smoked paprika.", "What spices does the lentil soup need?", "paprika"),
    ("The Tallis concert tickets are in row K, seats 12 and 13.", "Which seats are the concert tickets?", "12"),
]

QUERIES = ["invoice migration latency", "release review deadline", "hotel flight booking", "vector search index",
           "budget quarter report", "lecture assignment notes", "customer request ticket", "grocery recipe order",
           "model training accuracy", "staging deploy branch"]


def text_of(rng: random.Random, chars: int) -> str:
    out, n = [], 0
    while n < chars:
        sentence = " ".join(rng.choice(WORDS) for _ in range(rng.randint(6, 18))).capitalize() + "."
        out.append(sentence)
        n += len(sentence) + 1
    return " ".join(out)


def pct(values, p):
    values = sorted(values)
    if not values:
        return None
    k = (len(values) - 1) * p / 100
    lo, hi = int(k), min(int(k) + 1, len(values) - 1)
    return values[lo] + (values[hi] - values[lo]) * (k - lo)


def summary(values):
    return {"p50": pct(values, 50), "p95": pct(values, 95), "mean": statistics.fmean(values), "n": len(values)}


def folder_bytes(path: Path) -> int:
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file())


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--days", type=int, default=7)
    parser.add_argument("--captures-per-day", type=int, default=150)
    parser.add_argument("--switches-per-day", type=int, default=300)
    parser.add_argument("--chars", type=int, default=2500, help="average captured text length")
    parser.add_argument("--no-llm", action="store_true", help="skip answer latency")
    args = parser.parse_args()

    data = Path(tempfile.mkdtemp(prefix="engram-bench-"))
    os.environ["ENGRAM_DATA_DIR"] = str(data)
    os.environ.setdefault("ENGRAM_MODEL_DIR", str(APP_SUPPORT / "models"))
    os.environ["ENGRAM_TOKEN"] = secrets.token_hex(32)
    sys.stdin = io.StringIO(secrets.token_hex(32) + "\n")   # the database key, as the app sends it
    os.chdir(ENGINE)

    t = time.perf_counter()
    import main as engine
    from fastapi.testclient import TestClient
    load_s = time.perf_counter() - t
    client = TestClient(engine.app)
    client.headers.update({"X-Engram-Token": os.environ["ENGRAM_TOKEN"]})
    print(f"engine loaded in {load_s:.1f}s; store in {data}")

    rng = random.Random(8)
    capture_ms, switch_ms = [], []
    total = args.days * args.captures_per_day
    needle_at = dict(zip(rng.sample(range(total), min(len(NEEDLES), total)), NEEDLES))
    for i in range(total):
        body = text_of(rng, max(300, int(rng.gauss(args.chars, args.chars / 3))))
        if i in needle_at:
            body = body[: len(body) // 2] + " " + needle_at[i][0] + " " + body[len(body) // 2:]
        page = {"app_name": rng.choice(APPS), "window_title": f"Document {i}", "url": "", "trigger": "dwell", "text": body}
        t = time.perf_counter()
        r = client.post("/capture/screen", json=page)
        capture_ms.append((time.perf_counter() - t) * 1000)
        assert r.status_code == 200 and r.json().get("saved"), r.text[:200]
        for _ in range(args.switches_per_day // args.captures_per_day):
            t = time.perf_counter()
            client.post("/activity", json={"app_name": rng.choice(APPS), "window_title": f"Window {rng.randrange(500)}"})
            switch_ms.append((time.perf_counter() - t) * 1000)
        if (i + 1) % 100 == 0:
            print(f"  {i + 1}/{total} captures, p50 {pct(capture_ms, 50):.0f} ms")

    import store
    store.connect().execute("PRAGMA wal_checkpoint(TRUNCATE)")
    db_bytes = folder_bytes(data)
    traces = total

    # OCR fallback: a full 1440x900 window of text, read by Apple Vision.
    ocr_ms = []
    try:
        from PIL import Image, ImageDraw, ImageFont
        import vision_ocr
        img = Image.new("RGB", (1440, 900), "white")
        draw = ImageDraw.Draw(img)
        font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 18)
        for row in range(38):
            draw.text((40, 20 + row * 23), text_of(rng, 120)[:120], fill="black", font=font)
        vision_ocr.recognize(img)  # warm up
        for _ in range(5):
            t = time.perf_counter()
            vision_ocr.recognize(img)
            ocr_ms.append((time.perf_counter() - t) * 1000)
    except Exception as exc:  # not on macOS
        print(f"OCR skipped: {exc}")

    # Search: embed the query, then keyword + vector ranking and fusion.
    from search import hybrid_search
    from vector_store import embed_text
    embed_ms, search_ms = [], []
    for q in QUERIES * 5:
        t = time.perf_counter()
        emb = embed_text(q)
        embed_ms.append((time.perf_counter() - t) * 1000)
        t = time.perf_counter()
        hybrid_search(q, emb, limit=5)
        search_ms.append((time.perf_counter() - t) * 1000)

    answers = None
    if not args.no_llm:
        import paths
        import recall
        llm = engine.llm   # the answer model the engine loaded at start
        first, full, right = [], [], 0
        for _, question, expected in NEEDLES:
            t = time.perf_counter()
            ft, answer = None, ""
            for ev in recall.recall(question, llm, embed_text):
                if ev["type"] == "token" and ft is None:
                    ft = time.perf_counter() - t
                if ev["type"] == "done":
                    answer = ev["answer"]
            full.append(time.perf_counter() - t)
            first.append(ft if ft is not None else full[-1])
            right += expected.lower() in answer.lower()
            print(f"  {question} -> {answer[:100]}")
        answers = {"first_token_s": summary(first), "full_answer_s": summary(full),
                   "found": right, "questions": len(NEEDLES), "model": paths.LLM_FILENAME}

    days = args.days
    result = {
        "date": time.strftime("%Y-%m-%d"),
        "machine": os.uname().machine,
        "assumptions": {"days": days, "captures_per_day": args.captures_per_day,
                        "switches_per_day": args.switches_per_day, "avg_chars": args.chars},
        "engine_load_s": load_s,
        "capture_ms": summary(capture_ms),
        "activity_switch_ms": summary(switch_ms),
        "ocr_full_window_ms": summary(ocr_ms) if ocr_ms else None,
        "index": {"traces": traces, "bytes": db_bytes, "bytes_per_trace": db_bytes / traces,
                  "mb_per_week": db_bytes / days * 7 / 1e6},
        "query_embed_ms": summary(embed_ms),
        "search_ms": summary(search_ms),
        "answers": answers,
    }
    out = REPO / "docs" / "benchmarks"
    out.mkdir(parents=True, exist_ok=True)
    (out / "engine.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
    sys.stdout.flush()
    # Skip interpreter teardown: llama.cpp's Metal backend can abort while
    # freeing at exit, which would hide a successful run.
    os._exit(0)


if __name__ == "__main__":
    main()
