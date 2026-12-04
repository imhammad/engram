# Recall evaluations

Two synthetic memories with questions and expected answers. **Neither is an
independent measure.** The author of the pipeline wrote both, and fixed the
pipeline after seeing what it missed, so the current scores say "still passes
these". The three-day set was written alongside the pipeline. The workday
set's first 43 questions were written before their first run, which makes
[that run, 94%](workday-first-run.md), the only unseen result here. The scripts
re-run from scratch in a temporary encrypted store, using the real embedding
and answer models on this Mac.

| Fixture | Questions | What it covers | Results |
| --- | --- | --- | --- |
| [`workday_fixture.py`](../../ai-engine/evaluation/workday_fixture.py) | 50 | One scripted workday: Rust and Go code, a SQL migration, docs and articles, a stand-up note, a planning document, YouTube and Spotify pages whose sidebars name things never watched, a session past midnight, and traps whose subject only appears in a feed | [workday.md](workday.md) |
| [`recall_fixture.py`](../../ai-engine/evaluation/recall_fixture.py) | 35 | Three days of coding, reading, meetings, mail, chat, shopping and travel, with consolidated days and episodes | [recall.md](recall.md) |

Run them again with:

```bash
ai-engine/.venv/bin/python ai-engine/scripts/eval_recall.py --fixture workday --save
ai-engine/.venv/bin/python ai-engine/scripts/eval_recall.py --fixture recall --save
```

## Measures

- **Retrieval recall@5:** content questions whose supporting memory is among the first five sources. An episode counts for the memories it was built from. Recall can show more than five sources, so recall over all of them is reported separately. Reports before 1 December 2026 called that number recall@5.
- **Answer accuracy:** the answer contains every required keyword group and none of the question's forbidden words (things only seen in a sidebar or feed). For unanswerable questions, it means Recall declined.
- **Citation correctness:** answered questions whose citations include a supporting memory.
- **Watching and listening claims:** sentences with a watching or listening word that name nothing on the fixture's hand-written list of what was really watched ([`media_claims.py`](../../ai-engine/evaluation/media_claims.py), which shares no code with Recall's filter). Counted both after the filter and in what the model wrote before it.
- **Correct abstention:** unanswerable questions declined. **Wrong abstention:** answerable content questions declined.

## History

- **29 November 2026, first run of the workday fixture:** 94% answer accuracy (content 90%), 100% recall@5, 100% correct abstention, and no sidebar claims. There were two misses:
  - "Which ticket is the discount cap from?" The model answered `LED-482 [1]`, but the new fragment check dropped the answer for having too few words. The check now drops only text with no words at all.
  - "What default currency does migration 0007 use?" The model declined even though the migration was among its sources.

  The run also showed a day summary splitting "parser.py" into two sentences. Dots inside a word no longer end a sentence.
- **Second run, after those fixes:** 97% answer accuracy. The migration question is still missed. The fixture was not changed between the runs.
- **After the Phase 8 hands-on check:** a real answer said "You listened to YouTube audio content at 20:07", drawn from a YouTube home page whose title was only a speaker icon. One question was added before running it ("What did I listen to on YouTube tonight?", with the evening's Chrome time split into a video and that feed page), and the reports now count sentences claiming watching or listening with no title behind them. With the fix, feed titles are no longer sources and such sentences are dropped. Result: 97% (44 questions) and the same one miss. The report's count of 0 such sentences meant little, because it used the same function that deletes them.
- **1 December 2026:** a real "what was the last thing I watched" answer named an older video. Six questions were added before the fix, five "last" or "latest" ones and one unanswerable. Before the fix: 3 of 5 and 93% overall. After: 4 of 5 and 95% (50 questions). "What was the most recent note I wrote?" and the migration question are still missed. The watching and listening count is now independent of the filter. It is 0 before the filter as well as after, so these fixtures do not exercise the filter. Its unit tests do.
- **Also on 1 December 2026:** a person's profile in the three-day set was replaced with an invented one, with its question and keywords. The score is unchanged (97%, same miss), but that question is not the same one as before.
- **4 December 2026 (Phase 9), aimed at the three known misses, so these runs were not unseen:**
  - "What was the most recent note I wrote?": the model's answer was right, but the sentence splitter cut the quoted note at its inner full stop, and the fragment check then dropped both halves. Text inside quotes no longer ends a sentence.
  - "What default currency does migration 0007 use?": the model declined while an unrelated episode was the first source. Raw memories now come before episodes, and the prompt asks for specific values, "a value written in code or SQL counts".
  - Result: the workday set scores 100% of 50, and the three-day set stays at 97%.
  - "What was I coding in the engram project on Friday?" is still answered too vaguely, even with only the right source.

