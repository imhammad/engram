# 0016: Proof: claims backed by tests and measurements, and media pages keep their titles

- **Status:** Accepted
- **Date:** 2026-11-29

## Context

By Phase 7, Engram's README made many claims: nothing leaves the Mac,
answers are grounded, capture is cheap. Some of them were backed by tests,
some by one-off measurements in pull requests, and some by nothing written
down. The only Recall evaluation had been written alongside the pipeline it
measured. In the Phase 7 live test, a summary of the owner's evening claimed
they had watched an album that only appeared in YouTube's recommendations,
and a sentence broke off at "U.S.A".

## Decision

**Every claim has evidence.** Each claim in the README links to a test that
runs in CI, or to a measurement script whose output is committed under
`docs/` (the "Claims and evidence" table). A claim without evidence is
removed or reworded.

**A harder evaluation.** `evaluation/workday_fixture.py` scripts
a synthetic workday with 44 questions. Each question has the words a correct
answer must contain, the words it must not contain, and the memories that
support it. All of it was written before the first run and is not tuned
afterwards; the pipeline is fixed instead, and each report keeps its misses.
`eval_recall.py --save` writes `docs/eval/<fixture>.md` and `.json`. The
first run scored 94% and exposed two pipeline bugs. After fixing them the
second run scored 97%, with one question still missed.

**Benchmarks as scripts.** `scripts/bench/engine_bench.py` (capture, OCR,
index size, search and answer latency on a synthetic week) and
`scripts/bench/idle.py` (the CPU and memory of the running app and engine)
write JSON. `report.py` turns it into `docs/benchmarks.md`.

**Media pages keep their title.** On video and music sites (YouTube,
YouTube Music, Spotify, SoundCloud, Netflix, Twitch, Vimeo, and the Spotify,
Music and TV apps), a page that shows one item is stored as a single quoted
sentence built from its window title, such as `Watched on YouTube: "..."`.
Feed, search and list pages are not stored at all. The Ledger records them
as dropped, and the activity session still counts the time. Older captures
of such pages are shown to the model by their title only.

**Answers are checked for what they claim.** On top of the citation check
(ADR 0012), Recall drops sentences with misplaced or unbalanced quotes, and
sentences that name capitalised people or works that the cited sources
never mention, and sentences saying the user watched or listened to
something on a media site that quote no title from their sources. Window
titles that name nothing ("YouTube" with a speaker icon) are not offered
as sources at all. The sentence splitter no longer splits on initials ("U.S.A"),
on punctuation inside a quoted title, or on dots inside words
("parser.py"). The prompts tell the model to name videos and songs only by
their quoted titles.

## Consequences

The README can be checked rather than believed, and a regression in quality
or speed shows up as a changed number in a committed file. The evaluations
are still small and synthetic. Read them as "passes these", not as a
measure of real-world accuracy.

Media pages lose their descriptions and comments, which sometimes held
something worth remembering. A video's title is a smaller fact, but a true
one. The name check is a heuristic: it can drop a correct sentence that
uses a name the source spells differently, and it does not catch an
invented name written in lower case.

## Correction, 1 December 2026

The evaluation described above is not independent, as its heading claimed:
the author of the pipeline wrote it and fixed the pipeline against it. Only
the first run (94%) was unseen. The three-day set was not written before its
runs. The count of untitled watching claims used the filter's own function,
so its zero proved nothing. It is now scored by `evaluation/media_claims.py`
against hand-written truth. Recall@5 had counted every source shown. "Last"
and "latest" questions now sort by time: the last watched or listened item
is found by code, and others are answered from the best matches, newest
first. Real window titles had been copied into tests. They are now invented,
and tests and fixtures must not contain real captured content.
