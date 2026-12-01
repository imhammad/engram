"""Evaluate Recall on a synthetic memory: the three-day fixture
(evaluation/recall_fixture.py) or the harder scripted workday
(evaluation/workday_fixture.py).

    ai-engine/.venv/bin/python ai-engine/scripts/eval_recall.py --fixture workday --save
    ai-engine/.venv/bin/python ai-engine/scripts/eval_recall.py --fixture recall --model Qwen3-4B-Instruct-2507-Q4_K_M.gguf
    ai-engine/.venv/bin/python ai-engine/scripts/eval_recall.py --fake      # pipeline only, no models

--save writes docs/eval/<fixture>.json (every question and answer) and
docs/eval/<fixture>.md (the summary).

Builds a temporary encrypted store with the real embedding model, loads the
fixture, asks every question through recall.recall() and reports:

- retrieval recall@5: content questions whose gold memory is among the
  first five sources (an episode counts for the memories it was built from);
  recall over every source shown, which can be more, is reported separately;
- citation correctness: answered content and summary questions whose cited
  sources include a gold memory (citations always point at real sources;
  the pipeline removes any that do not);
- answer accuracy: every keyword group matched in the answer, and none of
  the question's forbidden words (things only seen in sidebars and feeds);
- abstention: unanswerable questions declined, and answerable content
  questions wrongly declined;
- latency p50/p95 for time to first token and full answer (model routes),
  generation speed and peak memory.
"""

import argparse
import json
import os
import resource
import secrets
import statistics
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

APP_SUPPORT = Path.home() / "Library" / "Application Support" / "dev.engram.app"


def pct(values, p):
    if not values:
        return float("nan")
    if len(values) == 1:
        return values[0]
    return statistics.quantiles(values, n=100, method="inclusive")[p - 1]


def matches(answer: str, groups: list[list[str]]) -> bool:
    a = answer.lower()
    return all(any(k.lower() in a for k in group) for group in groups)


def claims(answer: str, forbidden: list[str]) -> list[str]:
    a = answer.lower()
    return [w for w in forbidden if w.lower() in a]


REPO = Path(__file__).resolve().parents[2]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", help="GGUF file name in the models directory")
    parser.add_argument("--fake", action="store_true", help="stand-in models (pipeline check only)")
    parser.add_argument("--json", help="write per-question results here")
    parser.add_argument("--fixture", choices=["recall", "workday"], default="recall")
    parser.add_argument("--save", action="store_true", help="write the results to docs/eval/")
    args = parser.parse_args()

    os.environ["ENGRAM_DATA_DIR"] = tempfile.mkdtemp(prefix="engram-eval-")
    os.environ.setdefault("ENGRAM_MODEL_DIR", str(APP_SUPPORT / "models"))
    if args.fake:
        os.environ["ENGRAM_FAKE_MODELS"] = "1"
    if args.model:
        os.environ["ENGRAM_LLM_FILE"] = args.model

    import paths  # noqa: F401  (offline mode)
    from evaluation.media_claims import false_claims
    import fake_models
    import recall
    import store
    import importlib
    fx = importlib.import_module(f"evaluation.{args.fixture}_fixture")
    from timeparse import logical_today
    from vector_store import embed_text

    store.configure(secrets.token_hex(32))
    fx.load(embed_text)

    if fake_models.enabled():
        llm, model_name = fake_models.FakeLlama(), "fake"
    else:
        from llama_cpp import Llama
        model_name = paths.LLM_FILENAME
        t = time.perf_counter()
        llm = Llama(model_path=str(paths.llm_path()), n_ctx=4096, n_gpu_layers=-1, verbose=False)
        print(f"loaded {model_name} in {time.perf_counter() - t:.1f}s")

    # Consolidate the finished days first, as Engram would overnight.
    import consolidation
    import db
    t0 = time.perf_counter()
    consolidated = consolidation.consolidate_pending(llm, embed_text, fx.TZ, today=logical_today(fx.NOW))
    consolidation_s = time.perf_counter() - t0
    episodes_built = sum(len(db.get_day(d)["episodes"]) for d in consolidated)
    print(f"consolidated {consolidated} into {episodes_built} episodes in {consolidation_s:.1f}s")
    for d in consolidated:
        day = db.get_day(d)
        print(f"  {d}: {day['summary']}")
        for e in day["episodes"]:
            print(f"    - {e['title']}: {e['summary'][:140]}")

    def expand(ids):
        """Episode ids stand for the traces they were built from."""
        eps = db.get_episodes_by_ids([i for i in ids if i not in trace_ids])
        out = set(i for i in ids if i in trace_ids)
        for e in eps.values():
            out |= {src["trace_id"] for src in e["sources"]}
        return out

    # Keep what the model wrote before Recall's filters, to score that too.
    raw: list[str] = []
    real_check = recall.check_citations

    def recording_check(text, sources):
        raw.append(text)
        return real_check(text, sources)

    recall.check_citations = recording_check
    trace_ids = {tid for tid, *_ in fx.TRACES}
    rows = []
    for kind, question, groups, gold, *rest in fx.QUESTIONS:
        forbidden = rest[0] if rest else []
        raw.clear()
        start = time.perf_counter()
        first_token = None
        tokens = 0
        meta, done = {}, {}
        for event in recall.recall(question, llm, embed_text, tz=fx.TZ, now=fx.NOW):
            if event["type"] == "meta":
                meta = event
            elif event["type"] == "token":
                tokens += 1
                if first_token is None:
                    first_token = time.perf_counter() - start
            elif event["type"] == "done":
                done = event
        total = time.perf_counter() - start
        answer = done.get("answer", "")
        shown = [s["id"] for s in meta.get("sources", [])]
        found, found5 = list(expand(shown)), list(expand(shown[:5]))
        cited = list(expand([s["id"] for s in done.get("sources", [])]))
        abstained = answer.strip() == recall.NOT_FOUND
        # Judged against the fixture's hand-written truth, sharing no code with Recall's own filter.
        unbacked = false_claims(answer, fx.MEDIA_TRUTH)
        rows.append({
            "kind": kind, "question": question, "route": done.get("route"), "answer": answer,
            "found": found, "cited": cited, "gold": gold, "abstained": abstained,
            "claimed": claims(answer, forbidden),
            "unbacked": unbacked,
            "raw_unbacked": false_claims(" ".join(raw), fx.MEDIA_TRUTH),
            "gold_in_5": bool(set(gold) & set(found5)) if gold else None,
            "sources_shown": len(shown),
            "correct": (abstained if kind == "unanswerable"
                        else (not abstained and matches(answer, groups) and not claims(answer, forbidden)
                              and not unbacked)),
            "retrieved_gold": bool(set(gold) & set(found)) if gold else None,
            "cited_gold": bool(set(gold) & set(cited)) if gold else None,
            "first_token": first_token, "total": total, "tokens": tokens,
            "dropped": done.get("dropped_sentences", 0),
        })
        mark = "ok " if rows[-1]["correct"] else "MISS"
        print(f"{mark} [{kind:<12}] {question}\n      -> {answer[:220]}")

    by = lambda k: [r for r in rows if r["kind"] == k]  # noqa: E731
    content, summary, activity, unans = by("content"), by("summary"), by("activity"), by("unanswerable")
    consolidated_q = by("day") + by("episode")
    latest = by("latest")
    model_rows = [r for r in rows if r["route"] in ("content", "summary") and r["tokens"]]
    for r in consolidated_q:
        r["cited_gold"] = bool(set(r["gold"]) & set(r["cited"])) if r["gold"] else None
    answered = [r for r in content + summary + consolidated_q + latest if not r["abstained"]]
    report = {
        "model": model_name,
        "questions": len(rows),
        "retrieval_recall_at_5": sum(r["gold_in_5"] for r in content) / len(content),
        "retrieval_recall_all_shown": sum(r["retrieved_gold"] for r in content) / len(content),
        "max_sources_shown": max(r["sources_shown"] for r in content),
        "citation_correctness": (sum(r["cited_gold"] for r in answered) / len(answered)) if answered else 0,
        "answer_accuracy": {
            "activity": sum(r["correct"] for r in activity) / len(activity),
            "content": sum(r["correct"] for r in content) / len(content),
            "summary": sum(r["correct"] for r in summary) / len(summary),
            "day_and_episode": (sum(r["correct"] for r in consolidated_q) / len(consolidated_q)) if consolidated_q else None,
            "latest": (sum(r["correct"] for r in latest) / len(latest)) if latest else None,
            "all_answerable": sum(r["correct"] for r in activity + content + summary + consolidated_q + latest) / len(activity + content + summary + consolidated_q + latest),
        },
        "abstention_on_unanswerable": sum(r["abstained"] for r in unans) / len(unans),
        "false_abstention_on_content": sum(r["abstained"] for r in content) / len(content),
        "sidebar_claims": sum(bool(r["claimed"]) for r in rows),
        "raw_untitled_media_claims": sum(len(r["raw_unbacked"]) for r in rows),
        "untitled_media_claims": sum(len(r["unbacked"]) for r in rows),
        "uncited_sentences_dropped": sum(r["dropped"] for r in rows),
        "first_token_s": {"p50": pct([r["first_token"] for r in model_rows], 50), "p95": pct([r["first_token"] for r in model_rows], 95)},
        "full_answer_s": {"p50": pct([r["total"] for r in model_rows], 50), "p95": pct([r["total"] for r in model_rows], 95)},
        "activity_answer_s": {"p50": pct([r["total"] for r in activity], 50)},
        "tokens_per_s": (sum(r["tokens"] for r in model_rows) / sum(r["total"] - (r["first_token"] or 0) for r in model_rows)) if model_rows else 0,
        "peak_rss_gb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e9,
        "consolidation": {"days": len(consolidated), "episodes": episodes_built, "seconds": round(consolidation_s, 1)},
    }
    print(json.dumps(report, indent=2))
    if args.json:
        Path(args.json).write_text(json.dumps({"report": report, "rows": rows}, indent=2))
    if args.save:
        out = REPO / "docs" / "eval"
        out.mkdir(parents=True, exist_ok=True)
        (out / f"{args.fixture}.json").write_text(json.dumps({"report": report, "rows": rows}, indent=2, default=str) + "\n")
        (out / f"{args.fixture}.md").write_text(markdown(args.fixture, report, rows, fx))
        print(f"saved docs/eval/{args.fixture}.md and .json")


def markdown(name: str, report: dict, rows: list[dict], fx) -> str:
    acc = report["answer_accuracy"]
    pc = lambda x: "n/a" if x is None else f"{x * 100:.0f}%"  # noqa: E731
    lines = [
        f"# Recall evaluation: {name} fixture",
        "",
        f"Generated by `ai-engine/scripts/eval_recall.py --fixture {name} --save` on {time.strftime('%Y-%m-%d')}, "
        f"model `{report['model']}`, {report['questions']} questions (`ai-engine/evaluation/{name}_fixture.py`). "
        "The questions were written by the author of the pipeline, and the pipeline has been changed in response "
        "to misses on them, so this is a regression test, not an independent measure. See [README.md](README.md).",
        "",
        "| Measure | Result |",
        "| --- | --- |",
        f"| Retrieval recall@5: in the first five sources (content questions) | {pc(report['retrieval_recall_at_5'])} |",
        f"| Retrieval recall, all sources shown (up to {report['max_sources_shown']}) | {pc(report['retrieval_recall_all_shown'])} |",
        f"| Answer accuracy: last and latest questions | {pc(acc['latest'])} |",
        f"| Answer accuracy, all answerable | {pc(acc['all_answerable'])} |",
        f"| Answer accuracy: activity / content / summary / day | {pc(acc['activity'])} / {pc(acc['content'])} / {pc(acc['summary'])} / {pc(acc['day_and_episode'])} |",
        f"| Citation correctness (answers citing a gold memory) | {pc(report['citation_correctness'])} |",
        f"| Correct abstention on unanswerable | {pc(report['abstention_on_unanswerable'])} |",
        f"| Wrong abstention on answerable content | {pc(report['false_abstention_on_content'])} |",
        f"| Answers claiming something only seen in a sidebar or feed | {report['sidebar_claims']} |",
        f"| Sentences claiming watching or listening that name nothing really watched, after Recall's filters | {report['untitled_media_claims']} |",
        f"| The same, in what the model wrote before the filters | {report['raw_untitled_media_claims']} |",
        f"| First token p50 / p95 | {report['first_token_s']['p50']:.2f} s / {report['first_token_s']['p95']:.2f} s |",
        f"| Full answer p50 / p95 | {report['full_answer_s']['p50']:.2f} s / {report['full_answer_s']['p95']:.2f} s |",
        "",
        "## Misses",
        "",
    ]
    misses = [r for r in rows if not r["correct"]]
    lines += [f"- **{r['question']}** ({r['kind']}): {r['answer'][:300]}" + (f" (claimed: {', '.join(r['claimed'])})" if r["claimed"] else "")
              for r in misses] or ["None."]
    lines += ["", "## Every answer", "", "| | Kind | Question | Answer |", "| --- | --- | --- | --- |"]
    for r in rows:
        ans = r["answer"].replace("|", "\\|").replace("\n", " ")[:400]
        lines.append(f"| {'ok' if r['correct'] else 'miss'} | {r['kind']} | {r['question']} | {ans} |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    main()
