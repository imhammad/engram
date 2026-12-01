# Recall evaluations

Two synthetic memories, each with questions and expected answers written
before Recall is run on them. Everything in them is invented. The scripts
re-run from scratch in a temporary encrypted store, using the real embedding
and answer models on this Mac.

| Fixture | Questions | What it covers | Results |
| --- | --- | --- | --- |
| [`workday_fixture.py`](../../ai-engine/evaluation/workday_fixture.py) | 44 | One scripted workday: Rust and Go code, a SQL migration, docs and articles, a stand-up note, a planning document, YouTube and Spotify pages whose sidebars name things never watched, a session past midnight, and traps whose subject only appears in a feed | [workday.md](workday.md) |
| [`recall_fixture.py`](../../ai-engine/evaluation/recall_fixture.py) | 35 | Three days of coding, reading, meetings, mail, chat, shopping and travel, with consolidated days and episodes | [recall.md](recall.md) |

Run them again with:

```bash
ai-engine/.venv/bin/python ai-engine/scripts/eval_recall.py --fixture workday --save
ai-engine/.venv/bin/python ai-engine/scripts/eval_recall.py --fixture recall --save
```

## Measures

- **Retrieval recall@5:** content questions whose supporting memory is among the sources Recall found.
- **Answer accuracy:** the answer contains every required keyword group and none of the question's forbidden words (things only seen in a sidebar or feed). For unanswerable questions, it means Recall declined.
- **Citation correctness:** answered questions whose citations include a supporting memory.
- **Correct abstention:** unanswerable questions declined. **Wrong abstention:** answerable content questions declined.

## History

- **29 November 2026, first run of the workday fixture:** 94% answer accuracy (content 90%), 100% recall@5, 100% correct abstention, and no sidebar claims. There were two misses:
  - "Which ticket is the discount cap from?" The model answered `LED-482 [1]`, but the new fragment check dropped the answer for having too few words. The check now drops only text with no words at all.
  - "What default currency does migration 0007 use?" The model declined even though the migration was among its sources.

  The run also showed a day summary splitting "parser.py" into two sentences. Dots inside a word no longer end a sentence.
- **Second run, after those fixes:** 97% answer accuracy. The migration question is still missed. The fixture was not changed between the runs.
- **After the Phase 8 hands-on check:** a real answer said "You listened to YouTube audio content at 20:07", drawn from a YouTube home page whose title was only a speaker icon. One question was added before running it ("What did I listen to on YouTube tonight?", with the evening's Chrome time split into a video and that feed page), and the reports now count sentences claiming watching or listening with no title behind them. With the fix, feed titles are no longer sources and such sentences are dropped. Result: 97% (44 questions), 0 such sentences, and the same one miss.
