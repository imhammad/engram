# Consolidation and forgetting

Most tools that record your screen keep everything forever and search it
later. Engram doesn't. It treats what it captures the way memory treats a
day: brief impressions are kept for a while, the meaningful ones are
condensed into lasting memories, and the rest is allowed to fade. This page
explains how that works, why, and what it costs. The decisions behind it
are ADR [0002](decisions/0002-model-memory-like-a-brain.md),
[0013](decisions/0013-consolidation.md) and
[0014](decisions/0014-forgetting-by-design.md).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/readme/timeline-dark.svg">
  <img src="../assets/readme/timeline-light.svg" alt="One invented day: captured traces condense into six episodes, and the raw traces fade">
</picture>

## Why not keep everything

- **Privacy gets worse over time.** A store that only grows holds more
  private text every day, much of it never meant to be kept.
- **Search gets worse over time.** Hundreds of near-identical captures of
  the same page crowd out the one you need, and a small model given too
  much of them blends them together.
- **A recording is not a memory.** Asked "what did I do on Thursday?", a
  person doesn't replay Thursday. They remember three or four things that
  happened. Engram answers from the same shape.

## Consolidation: from traces to episodes

When a day is over, Engram consolidates it. A day ends at 4 AM, not
midnight, so a late session belongs to the evening it started in.
Consolidation runs in the background when the Mac is idle and plugged in,
at startup for any finished day not yet done, or from Settings.

1. **Group by time and topic.** Code, not the model, cuts the day into
   episodes. A new episode starts after a break of more than 20 minutes,
   after 3 hours in one block, or on a change of topic: ten minutes or more
   in a new app whose window titles and text share less than 8% of their
   words with the episode so far. Short detours, like a few minutes in a
   browser while coding, stay inside the episode.
2. **Summarise with citations.** For each episode the local model sees up
   to six of its captures, numbered. It writes a title of at most eight
   words and one to three sentences, and every sentence must cite its
   sources. The same check Recall uses then drops anything uncited or
   unsupported.
3. **Write the day.** A short day summary is written from the episodes, and
   cites them. Times, durations and app totals are computed by code and
   never written by the model.
4. **Find open loops.** Sentences in your own notes, messages and code that
   look like commitments ("remind me to", "I need to", "reply by Monday")
   are found by rules. The model only answers yes or no. Text from web
   pages is skipped, because a commitment in an article is the author's,
   not yours.

An episode keeps a snapshot of what it was built from (which capture, from
which app and page, at what time), and that snapshot outlives the captures
themselves.

**What it's good for.** "What did I do on Thursday?" is answered from the
day summary, with the episodes as sources, without running the model again.
Content questions get matching episodes as sources too, after the raw captures, which hold the details. The morning recap shows
yesterday's episodes and open loops.

## Forgetting: letting the rest fade

Forgetting is **off until you choose it**. In Settings you can pick Gentle
(30 days), Balanced (14) or Brisk (7). Before anything fades for the first
time, Engram shows how many captures would go, and the engine refuses to
start without that confirmation.

A raw capture fades only when all of these are true:

- it is older than the window you chose;
- its day has already been consolidated, so nothing disappears before it
  has been summarised;
- you haven't kept it (Keep, or Option-Shift-K when you see it);
- it hasn't been used in a Recall answer within the window. Recalling a
  memory strengthens it, as it does in a brain.

When a capture fades it is removed completely: from the database, from the
keyword and vector indexes and, after the next clean-up, from the disk. The
Ledger notes how many went. Episodes, day summaries, activity time and your
Recall history stay.

## What this costs

- **Exact words are lost.** Once a capture fades, Recall can still say what
  the episode was about, but not quote the page.
- **Grouping is a heuristic.** A day of rapid switching can make many small
  episodes, and a long day in one app is cut into three-hour blocks that
  aren't really separate topics.
- **Summaries are only as good as the captures,** and the model is small.
  In the evaluations, one consolidated-memory question is still answered
  too vaguely ("What was I coding on Friday?"). See [the evaluations](eval/README.md).
- **Keeping what matters depends on you** pinning it, or happening to recall
  it in time. That's why forgetting starts at Never.

## How it is tested

- Episode rules, citations, re-consolidation and the 4 AM day boundary:
  [`test_consolidation.py`](../ai-engine/tests/test_consolidation.py) and
  [`test_timeparse.py`](../ai-engine/tests/test_timeparse.py).
- Forgetting is off by default, the preview counts, pins and recall are
  respected, unconsolidated days never fade, and summaries survive:
  [`test_consolidation.py`](../ai-engine/tests/test_consolidation.py).
- Questions answered from consolidated memory are part of
  [the three-day evaluation](eval/recall.md).
