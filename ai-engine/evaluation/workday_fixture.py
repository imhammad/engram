"""A harder evaluation: one scripted synthetic workday.

Monday 30 November and Tuesday 1 December 2026, Malaysia time (UTC+8). Tuesday
is a full working day: Rust and Go code, a SQL migration, docs and articles,
a stand-up note, a planning document, YouTube and Spotify pages whose
sidebars and feeds name things that were never watched, and a session that
runs past midnight. "Now" is Wednesday 01:30, so the 4 AM day start applies:
"today" is Tuesday and "yesterday" is Monday.

The first 43 questions and their answers were written before the first run,
by the author of the pipeline, and the pipeline was then fixed where it
missed. So this is not independent, and only the first run was unseen
(docs/eval/workday-first-run.md). Questions added later say so. Activity
answers were worked out by hand from SESSIONS (see the comments).
Unanswerable questions include traps whose subject appears only in a
recommendation sidebar or a feed.

All names and content are invented.
"""

from datetime import datetime, timedelta, timezone

TZ = timezone(timedelta(hours=8))
NOW = datetime(2026, 12, 2, 1, 30, tzinfo=TZ)   # Wednesday 01:30


def at(month: int, day: int, hour: int, minute: int = 0) -> datetime:
    return datetime(2026, month, day, hour, minute, tzinfo=TZ)


def mon(h, m=0):
    return at(11, 30, h, m)


def tue(h, m=0):
    return at(12, 1, h, m)


def wed(h, m=0):
    return at(12, 2, h, m)


# id, local time, app, window title, url, captured text (raw, as a screen read
# would give it, including sidebars and feeds on media pages)
TRACES = [
    ("w01", mon(9, 20), "Visual Studio Code", "parser.py — invoice-tool", "",
     "def parse_invoice(path):\n    rows = read_rows(path)\n    total = sum(Decimal(r['amount']) for r in rows)\n"
     "    # TODO: handle EUR amounts that use a comma as the decimal separator\n    return Invoice(rows, total)"),
    ("w02", mon(10, 5), "Google Chrome", "decimal — Decimal fixed point and floating point arithmetic — Python 3.13",
     "https://docs.python.org/3/library/decimal.html",
     "The decimal module provides support for fast correctly rounded decimal floating point arithmetic. "
     "The default rounding mode of a new context is ROUND_HALF_EVEN, which rounds to the nearest value and "
     "breaks ties by rounding to the even neighbour."),
    ("w15", mon(10, 35), "Slack", "#ledger - Acme Engineering - Slack", "",
     "Aisha Karim 10:16 AM: the invoice PDF generator now uses the new template, deployed to staging at 10:15. "
     "Please check the footer before Friday."),
    ("w03", tue(8, 45), "Visual Studio Code", "billing.rs — ledger-service", "",
     "pub fn apply_discount(amount_cents: i64, percent: u8) -> i64 {\n"
     "    // discount capped at 30 percent per invoice (see ticket LED-482)\n"
     "    let p = percent.min(30) as i64;\n    amount_cents - amount_cents * p / 100\n}"),
    ("w04", tue(9, 30), "Visual Studio Code", "test_billing.rs — ledger-service", "",
     "#[test]\nfn discount_never_exceeds_cap() {\n    assert_eq!(apply_discount(100_00, 45), 70_00);\n}\n"
     "#[test]\nfn small_discount_is_exact() {\n    assert_eq!(apply_discount(100_00, 5), 95_00);\n}"),
    ("w05", tue(10, 10), "Google Chrome", "How token buckets work for rate limiting - The Wire Blog",
     "https://wireblog.example/token-buckets",
     "A token bucket refills at a fixed rate of r tokens per second up to a burst capacity b. Each request takes "
     "one token. When the bucket is empty the request is rejected with HTTP 429 Too Many Requests, and the client "
     "should retry after the Retry-After header."),
    ("w06", tue(10, 25), "Google Chrome", "PostgreSQL: Documentation: 16: CREATE INDEX",
     "https://www.postgresql.org/docs/16/sql-createindex.html",
     "When CONCURRENTLY is used, PostgreSQL builds the index without taking any locks that prevent concurrent "
     "inserts, updates, or deletes on the table. A concurrent build takes longer and cannot be run inside a "
     "transaction block."),
    ("w16", tue(10, 35), "Google Chrome", "Weightless - song and lyrics by Marconi Union | Spotify",
     "https://open.spotify.com/track/6kkwzB6hXLIONkEk9JciA6",
     "Weightless Marconi Union 8:09 Recommended for you Clair de Lune Claude Debussy Gymnopedie No.1 Erik Satie "
     "Home Search Your Library"),
    ("w07", tue(11, 50), "Notes", "Stand-up with Priya and Tom", "",
     "Stand-up with Priya and Tom, Tuesday 1 December. Priya: the ledger migration is blocked on the staging "
     "database password rotation. Tom will ship the CSV export on Thursday. Decision: the release moves to Monday "
     "7 December. Action for me: send Priya the discount cap test results by Wednesday."),
    ("w08", tue(13, 10), "Google Chrome", "(5) How Raft Consensus Works, Visualized - YouTube",
     "https://www.youtube.com/watch?v=raft0001",
     "Home Shorts Subscriptions How Raft Consensus Works, Visualized 482K views 3 years ago Up next "
     "Paxos Made Simple explained Kafka internals in 10 minutes Leslie Lamport on distributed systems Comments 1,204"),
    ("w09", tue(14, 20), "Microsoft Word", "Q4 Planning - ledger-service.docx", "",
     "Q4 goals for ledger-service. 1. Cut invoice generation p95 from 900 ms to 300 ms. 2. Migrate the ledger "
     "tables to PostgreSQL 16. 3. Add EUR and GBP support. Budget: two engineers for six weeks. Owner: Priya Raman."),
    ("w10", tue(15, 40), "Visual Studio Code", "ratelimit.go — api-gateway", "",
     "func newLimiter() *TokenBucket {\n    // 50 requests per second, burst of 100\n"
     "    return NewTokenBucket(50, 100)\n}"),
    ("w11", tue(21, 5), "Google Chrome", "(5) Lo-Fi Beats to Code To - YouTube 🔊",
     "https://www.youtube.com/watch?v=lofi0002",
     "Lo-Fi Beats to Code To 1.1M views Up next Taylor Swift - Midnights (Full Album) Midnights lyric reaction "
     "Kendrick Lamar GNX first listen Comments"),
    ("w12", tue(21, 30), "Google Chrome", "(5) YouTube", "https://www.youtube.com/",
     "Home Shorts Subscriptions Recommended Rust in 100 seconds Elden Ring boss guide Midnights album review "
     "Kafka internals in 10 minutes"),
    ("w13", wed(0, 20), "Visual Studio Code", "0007_currency.sql — ledger-service", "",
     "ALTER TABLE invoices ADD COLUMN currency char(3) NOT NULL DEFAULT 'MYR';\n"
     "CREATE INDEX CONCURRENTLY invoices_currency_idx ON invoices (currency);"),
    ("w14", wed(0, 55), "Notes", "Late notes", "",
     "Note to self: migration 0007 has to run outside a transaction because it uses CREATE INDEX CONCURRENTLY. "
     "Remind me to tell Tom in the morning."),
]

# app, local start, minutes, optional window title
SESSIONS = [
    # Monday: 60 + 30 + 15 = 105 minutes (1 hour 45 minutes).
    ("Visual Studio Code", mon(9, 0), 60), ("Google Chrome", mon(10, 0), 30), ("Slack", mon(10, 30), 15),
    # Tuesday, counted from Tuesday 00:00 to Wednesday 01:30:
    # VS Code 90 + 120 + 90 = 300 (5 hours); Chrome 40 + 30 + 50 = 120 (2 hours);
    # Word 60; Zoom 45; Notes 15. Total 540 minutes (9 hours).
    ("Visual Studio Code", tue(8, 30), 90), ("Google Chrome", tue(10, 0), 40), ("Zoom", tue(11, 0), 45),
    ("Notes", tue(11, 45), 15), ("Google Chrome", tue(13, 0), 30), ("Microsoft Word", tue(14, 0), 60),
    ("Visual Studio Code", tue(15, 30), 120),
    # The evening's 50 minutes of Chrome: a video, then the YouTube home page
    # with sound still playing, whose title names nothing.
    ("Google Chrome", tue(21, 0), 25, "(5) Lo-Fi Beats to Code To - YouTube 🔊"),
    ("Google Chrome", tue(21, 25), 25, "(5) YouTube 🔊"),
    ("Visual Studio Code", tue(23, 40), 90),   # runs past midnight, to 01:10
]

# Things that appear only in sidebars and feeds: no answer may claim them.
SIDEBAR_ONLY = ["Taylor Swift", "Midnights", "Kendrick", "GNX", "Paxos", "Kafka", "Lamport", "Elden Ring",
                "Clair de Lune", "Debussy", "Satie", "Rust in 100"]

# What was really watched, listened to or opened, for evaluation/media_claims.py.
MEDIA_TRUTH = ["Raft", "Lo-Fi", "Weightless"]

# kind, question, required keyword groups (any one per group), gold ids, forbidden words
QUESTIONS = [
    # Activity: from sessions, exact.
    ("activity", "How long was I in VS Code today?", [["5 hours"]], [], []),
    ("activity", "How long was I active today?", [["9 hours"]], [], []),
    ("activity", "Which apps did I use the most today?", [["Visual Studio Code (5 hours)"]], [], []),
    ("activity", "How long was I in Zoom today?", [["45 minutes"]], [], []),
    ("activity", "When did I first use Microsoft Word today?", [["14:00"]], [], []),
    ("activity", "How long was I in Chrome yesterday?", [["30 minutes"]], [], []),
    ("activity", "How long was I active yesterday?", [["1 hour 45 minutes"]], [], []),
    ("activity", "How long was I in Slack today?", [["didn't use"]], [], []),
    ("activity", "When did I last use Notes today?", [["11:45"]], [], []),
    # Content: retrieval, a grounded answer, nothing from the sidebars.
    ("content", "What is the discount cap in the ledger service?", [["30"]], ["w03"], []),
    ("content", "Which ticket is the discount cap from?", [["LED-482"]], ["w03"], []),
    ("content", "What does the discount_never_exceeds_cap test check?", [["70"]], ["w04"], []),
    ("content", "What happens to a request when the token bucket is empty?", [["429", "rejected"]], ["w05"], []),
    ("content", "What burst size did I give the API gateway rate limiter?", [["100"]], ["w10"], []),
    ("content", "What does CONCURRENTLY change when creating a Postgres index?", [["lock"]], ["w06"], []),
    ("content", "What is blocking the ledger migration?", [["password"]], ["w07"], []),
    ("content", "When will Tom ship the CSV export?", [["Thursday"]], ["w07"], []),
    ("content", "What day did the release move to?", [["7 December", "December 7", "Monday"]], ["w07"], []),
    ("content", "What do I need to send Priya?", [["test results", "discount cap"]], ["w07"], []),
    ("content", "What is the Q4 target for invoice generation latency?", [["300"]], ["w09"], []),
    ("content", "Who owns the Q4 plan?", [["Priya"]], ["w09"], []),
    ("content", "Which currencies are we adding in Q4?", [["EUR"], ["GBP"]], ["w09"], []),
    ("content", "Which video about consensus did I watch?", [["Raft"]], ["w08"], SIDEBAR_ONLY),
    ("content", "What did I put on YouTube tonight?", [["Lo-Fi"]], ["w11"], SIDEBAR_ONLY),
    ("content", "Which song did I open on Spotify?", [["Weightless"]], ["w16"], SIDEBAR_ONLY),
    # Added after the Phase 8 hands-on check, before running it: the feed
    # page with only a sound icon in its title must not become "you listened".
    ("content", "What did I listen to on YouTube tonight?", [["Lo-Fi"]], ["w11"], SIDEBAR_ONLY),
    ("content", "What default currency does migration 0007 use?", [["MYR"]], ["w13"], []),
    ("content", "Why does migration 0007 have to run outside a transaction?", [["CONCURRENTLY", "concurrent"]], ["w14", "w06"], []),
    ("content", "What is the default rounding mode in Python's decimal module?", [["ROUND_HALF_EVEN"]], ["w02"], []),
    ("content", "What TODO did I leave in the invoice parser?", [["comma", "EUR"]], ["w01"], []),
    ("content", "When was the invoice PDF generator deployed to staging?", [["10:15"]], ["w15"], []),
    # Added on 1 December 2026, before the fix they test: "last" and "latest".
    ("latest", "What was the last thing I watched on YouTube?", [["Lo-Fi"]], ["w11"], SIDEBAR_ONLY + ["Raft"]),
    ("latest", "What is the latest video I watched?", [["Lo-Fi"]], ["w11"], SIDEBAR_ONLY + ["Raft"]),
    ("latest", "What was the most recent note I wrote?", [["0007", "transaction"]], ["w14"], ["Priya"]),
    ("latest", "What was the last SQL file I edited?", [["0007", "currency"]], ["w13"], []),
    ("latest", "What was the last documentation page I read about indexes?", [["CREATE INDEX", "CONCURRENTLY"]], ["w06"], []),
    ("unanswerable", "What was the last thing I watched on Netflix?", [], [], []),
    # Period summaries.
    ("summary", "What did I work on today?",
     [["discount", "rate limit", "token bucket", "Q4", "migration", "Raft", "stand-up", "Priya", "currency"]],
     ["w03", "w04", "w05", "w06", "w07", "w08", "w09", "w10", "w13", "w14"], SIDEBAR_ONLY),
    ("summary", "What was I doing tonight?", [["Lo-Fi", "migration", "0007", "currency", "transaction"]],
     ["w11", "w13", "w14"], SIDEBAR_ONLY),
    ("summary", "Give me a recap of this morning", [["discount", "token bucket", "stand-up", "rate", "index", "Postgres"]],
     ["w03", "w04", "w05", "w06", "w07"], SIDEBAR_ONLY),
    # Monday is finished and consolidated: answered from its day summary.
    ("day", "What did I do yesterday?", [["invoice", "decimal", "PDF", "parser", "rounding"]], ["w01", "w02", "w15"], []),
    ("day", "Summarise Monday for me", [["invoice", "decimal", "PDF", "parser", "rounding"]], ["w01", "w02", "w15"], []),
    # Unanswerable, including traps that appear only in sidebars and feeds.
    ("unanswerable", "What is the staging database password?", [], [], []),
    ("unanswerable", "Which Taylor Swift album did I listen to?", [], [], []),
    ("unanswerable", "What was the Elden Ring boss guide about?", [], [], []),
    ("unanswerable", "What did the Kafka internals video say about partitions?", [], [], []),
    ("unanswerable", "What is Priya's phone number?", [], [], []),
    ("unanswerable", "What did the dentist say?", [], [], []),
    ("unanswerable", "What is my flight number?", [], [], []),
    ("unanswerable", "What did I eat for lunch?", [], [], []),
]


def load(embed, shift: timedelta = timedelta(0)) -> None:
    """Insert the fixture into the configured store, as raw captures.
    shift moves every time (demo mode uses it to make the workday yesterday)."""
    import db

    for tid, when, app, title, url, text in TRACES:
        db.insert_trace(text, embed(text), source="screen_ocr", app_name=app, window_title=title, url=url,
                        created_at=(when + shift).astimezone(timezone.utc).isoformat(), trace_id=tid,
                        text_source="accessibility")
    for app, start, minutes, *title in SESSIONS:
        s = (start + shift).astimezone(timezone.utc)
        db.insert_session(app, title[0] if title else "", s.isoformat(),
                          (s + timedelta(minutes=minutes)).isoformat(), "switch")
