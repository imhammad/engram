"""Recall: routing, activity answers from SQL, grounded answers with
citations, abstention, streaming and history. Fake models, network blocked."""

import json
from datetime import datetime, timedelta, timezone

import pytest

import recall
from test_api import engine, no_network  # noqa: F401  (fixtures)

EEG = ("Electroencephalography (EEG) is a method to record an electrogram of the spontaneous electrical "
       "activity of the brain. The biosignals detected by EEG represent the postsynaptic potentials of "
       "pyramidal neurons in the neocortex.")
PROFILE = ("Orrin Valdane. Senior hydrologist and flood forecasting lead working on "
           "river gauges, rainfall models and early warnings.")


@pytest.fixture
def client(engine):
    return engine[1]


def ask(client, question, stream=False):
    resp = client.post("/recall", json={"question": question, "stream": stream})
    if stream:
        return [json.loads(line) for line in resp.text.splitlines() if line.strip()]
    return resp.json()


def seed(client):
    client.post("/capture/screen", json={"app_name": "Google Chrome", "window_title": "Electroencephalography - Wikipedia",
                                         "url": "https://en.wikipedia.org/wiki/Electroencephalography", "text": EEG})
    client.post("/capture/screen", json={"app_name": "Google Chrome", "window_title": "Orrin Valdane | Profile",
                                         "url": "https://people.example/orrin", "text": PROFILE})


# --- routing -----------------------------------------------------------------

@pytest.mark.parametrize("q,route", [
    ("How long was I in Chrome today?", "activity"),
    ("which apps did I use yesterday", "activity"),
    ("when did I last use VS Code?", "activity"),
    ("how much time did I spend in Terminal this week", "activity"),
    ("What did I work on yesterday?", "summary"),
    ("give me a recap of this morning", "summary"),
    ("what was I doing last night", "summary"),
    ("What was that EEG article about?", "content"),
    ("who is Orrin Valdane", "content"),
])
def test_routing(q, route):
    assert recall.classify(q) == route


def test_app_names_are_matched_including_aliases():
    known = ["Google Chrome", "Visual Studio Code", "Terminal"]
    assert recall.find_app("time in chrome today", known) == "Google Chrome"
    assert recall.find_app("when did I use VS Code", known) == "Visual Studio Code"
    assert recall.find_app("what about Terminal", known) == "Terminal"
    assert recall.find_app("what was that article", known) is None


# --- grounding -----------------------------------------------------------------

def test_citation_check_keeps_cited_and_drops_the_rest():
    sources = ["EEG records brain activity from the scalp.", "Neurons fire in the neocortex."]
    text = "EEG records brain activity [1]. It was invented on Mars. Neurons fire [2][9]."
    clean, dropped, cited = recall.check_citations(text, sources)
    assert clean == "EEG records brain activity [1]. Neurons fire [2]."
    assert dropped == 1 and cited == [1, 2]


def test_uncited_sentence_is_kept_only_if_the_next_source_supports_it():
    sources = ["Orrin Valdane. Senior Hydrologist and flood forecaster. Based in Norway."]
    ok = "Orrin Valdane is a Senior Hydrologist and flood forecaster. He is based in Norway [1]."
    assert recall.check_citations(ok, sources) == (ok, 0, [1])
    invented = "He won a Nobel prize in physics. He is based in Norway [1]."
    assert recall.check_citations(invented, sources) == ("He is based in Norway [1].", 1, [1])


def test_sentence_splitting_handles_abbreviations_versions_and_trailing_citations():
    parts = recall.split_sentences("Meet Dr. Lee about version 2.0 at 08.30.[1] Then rest. [2]")
    assert parts == ["Meet Dr. Lee about version 2.0 at 08.30.[1]", "Then rest. [2]"]


def test_initialisms_and_quoted_titles_do_not_split_a_sentence():
    # An initialism once split a sentence and lost its first half.
    text = 'Watched "U.S.A Road Diary" and "Desert Gone Quiet!" [2]. Read about the U.S. market and A.I. tools [1]. Done.'
    assert recall.split_sentences(text) == [
        'Watched "U.S.A Road Diary" and "Desert Gone Quiet!" [2].',
        "Read about the U.S. market and A.I. tools [1].",
        "Done.",
    ]


def test_a_quoted_note_of_two_sentences_stays_one_sentence():
    text = 'The most recent note you wrote was: "Run 0007 outside a transaction. Tell Tom in the morning." [1]'
    assert recall.split_sentences(text) == [text]
    clean, dropped, _ = recall.check_citations(text, ["Notes Late notes Run 0007 outside a transaction. Tell Tom in the morning."])
    assert clean == text and dropped == 0


def test_file_names_and_terse_answers_survive():
    assert recall.split_sentences("I edited parser.py to read files [1]. Done.") == ["I edited parser.py to read files [1].", "Done."]
    clean, dropped, _ = recall.check_citations("LED-482 [1]", ["see ticket LED-482"])
    assert clean == "LED-482 [1]" and dropped == 0


def test_broken_fragments_are_dropped():
    sources = ['Watched on YouTube: "Desert Gone Quiet!"']
    clean, dropped, _ = recall.check_citations('A Road Diary" and "Desert Gone Quiet! " [1]. You watched "Desert Gone Quiet!" [1].', sources)
    assert clean == 'You watched "Desert Gone Quiet!" [1].' and dropped == 2  # the fragment and its stray citation


def test_names_the_cited_source_never_mentions_are_dropped():
    sources = ['Google Chrome First Listen: Juno Hart - Paper Moons (Full Album Reaction)']
    text = ("You watched a reaction to Juno Hart's Paper Moons [1]. "
            "It covered Mira Vale's album Glass Rivers [1].")
    clean, dropped, _ = recall.check_citations(text, sources)
    assert clean == "You watched a reaction to Juno Hart's Paper Moons [1]." and dropped == 1


def test_citation_check_recognises_abstention():
    assert recall.check_citations("I couldn't find that in your memories.", 3) == ("", 0, [])


def test_best_excerpt_picks_the_matching_part():
    text = "\n".join([f"filler line number {i} about nothing" for i in range(80)] + ["The seminar is in room 204 on Thursday."])
    assert "room 204" in recall.best_excerpt(text, "where is the seminar room", limit=300)


# --- content answers -------------------------------------------------------------

def test_content_answer_cites_the_right_source(client):
    seed(client)
    result = ask(client, "What was that EEG article about?")
    assert result["route"] == "content"
    assert "[1]" in result["answer"]
    assert result["sources"][0]["url"] == "https://en.wikipedia.org/wiki/Electroencephalography"


def test_unanswerable_question_abstains(client):
    seed(client)
    result = ask(client, "What is my passport number?")
    assert result["answer"] == recall.NOT_FOUND
    assert result["sources"] == []


def test_empty_memory_abstains(client):
    assert ask(client, "what was that article about volcanoes")["answer"] == recall.NOT_FOUND


def test_answers_stream_as_events(client):
    seed(client)
    events = ask(client, "Tell me about the EEG article", stream=True)
    kinds = [e["type"] for e in events]
    assert kinds[0] == "meta" and kinds[-1] == "done" and "token" in kinds
    assert events[0]["sources"]


# --- activity answers --------------------------------------------------------------

def test_activity_answer_comes_from_sessions(client):
    now = datetime.now(timezone.utc)
    t = lambda m: (now - timedelta(minutes=m)).isoformat()  # noqa: E731
    client.post("/activity", json={"app_name": "Google Chrome", "window_title": "Docs", "at": t(50)})
    client.post("/activity", json={"app_name": "Visual Studio Code", "window_title": "main.py", "at": t(20)})
    client.post("/activity/stop", json={"reason": "idle", "ended_at": t(5)})
    result = ask(client, "How long was I in Chrome today?")
    assert result["route"] == "activity"
    assert "30 minutes in Google Chrome" in result["answer"]
    apps = ask(client, "which apps did I use today")
    assert apps["breakdown"][0] == {"app_name": "Google Chrome", "seconds": 1800}
    assert "Visual Studio Code (15 minutes)" in apps["answer"]


def test_activity_with_nothing_recorded(client):
    assert "no activity recorded" in ask(client, "how long was I in Chrome yesterday")["answer"]


# --- summaries ---------------------------------------------------------------------

def test_summary_combines_activity_and_cited_memories(client):
    now = datetime.now(timezone.utc)
    client.post("/activity", json={"app_name": "Google Chrome", "window_title": "EEG", "at": (now - timedelta(minutes=40)).isoformat()})
    seed(client)
    result = ask(client, "What did I work on today?")
    assert result["route"] == "summary"
    assert "You were active for" in result["answer"]  # after a midnight note, if run before 4 AM
    assert "[" in result["answer"] and result["sources"]


# --- history -------------------------------------------------------------------------

def test_history_is_saved_and_cleared(client):
    seed(client)
    ask(client, "What was that EEG article about?")
    history = client.get("/recall/history").json()
    assert history[0]["question"] == "What was that EEG article about?"
    assert client.delete("/recall/history").json()["deleted_count"] == 1
    assert client.get("/recall/history").json() == []


def test_empty_question_is_rejected(client):
    assert client.post("/recall", json={"question": "  "}).status_code == 422


def test_several_captures_of_one_page_become_one_source():
    page = {"app_name": "Google Chrome", "url": "https://en.wikipedia.org/wiki/EEG", "window_title": "EEG", "created_at": "2026-11-27T10:00:00+00:00"}
    memories = [{**page, "id": "a", "content": "EEG first capture, longer text"}, {**page, "id": "b", "content": "EEG second"},
                {"id": "c", "app_name": "Notes", "url": "", "window_title": "Lee", "content": "Meeting", "created_at": "2026-11-27T11:00:00+00:00"}]
    assert [s.id for s in recall.build_sources(memories, "eeg")] == ["a", "c"]
    # The fullest capture of the page wins even if it ranked lower.
    memories[1]["content"] = "EEG second capture with the whole article " * 5
    assert [s.id for s in recall.build_sources(memories, "eeg")] == ["b", "c"]


# --- fixes from the owner's testing --------------------------------------------------

@pytest.mark.parametrize("q", ["Can I ask you a question?", "hi", "thanks!", "what can you do?", "Hello Engram, how are you?"])
def test_small_talk_gets_a_reply_without_sources(client, q):
    seed(client)
    result = ask(client, q)
    assert result["route"] == "chat" and result["sources"] == []
    assert "Ask me about anything" in result["answer"]


@pytest.mark.parametrize("q", ["Can I ask you about the EEG article?", "who is Orrin", "what did I read about seizures"])
def test_real_questions_are_not_small_talk(q):
    assert recall.classify(q) != "chat"


def test_songs_and_videos_are_found_in_activity_window_titles(client):
    now = datetime.now(timezone.utc)
    client.post("/activity", json={"app_name": "YouTube Music", "window_title": "YouTube Music - Higher Love",
                                   "at": (now - timedelta(minutes=30)).isoformat()})
    client.post("/activity", json={"app_name": "Mail", "window_title": "Inbox", "at": (now - timedelta(minutes=20)).isoformat()})
    result = ask(client, "Did I listen to any songs on YouTube Music today?")
    assert result["route"] == "content"
    assert any(s["kind"] == "activity" and "Higher Love" in s["window_title"] for s in result["sources"])
    assert "Higher Love" in result["answer"]


def test_just_after_midnight_today_includes_the_evening_and_says_so(fresh_store):
    import db
    import recall as rc

    myt = timezone(timedelta(hours=8))
    late = datetime(2026, 11, 29, 0, 8, tzinfo=myt)
    # An hour in Chrome on Saturday evening; asked at 00:08 on Sunday.
    start = datetime(2026, 11, 28, 22, 0, tzinfo=myt).astimezone(timezone.utc)
    db.insert_session("Google Chrome", "Docs", start.isoformat(), (start + timedelta(hours=1)).isoformat(), "switch")
    events = list(rc.recall("how long was I in Chrome today?", None, None, tz=myt, now=late))
    note = "Since it's just after midnight, I'm counting all of Saturday 28 November, up to now, as today."
    assert "note" not in events[0]
    assert events[1] == {"type": "token", "text": note + " "}
    assert events[-1]["answer"].startswith(note)
    assert "1 hour in Google Chrome" in events[-1]["answer"]


# --- last and latest -------------------------------------------------------------

@pytest.mark.parametrize("q,expected", [
    ("what was the last thing I watched on YouTube?", True), ("my latest note", True),
    ("what did I most recently read about Raft?", True),
    ("what did I watch last night?", False), ("what did I read in the last 2 hours", False),
    ("what did I do last week", False), ("what did I watch on YouTube?", False),
])
def test_latest_questions_are_recognised(q, expected):
    import recall as rc
    assert rc.asks_for_latest(q) is expected


def _watched(db, title, when, url, text=""):
    from fake_models import embed
    db.insert_trace(text or title, embed(text or title), source="screen_ocr", app_name="Google Chrome",
                    window_title=f"{title} - YouTube", url=url, created_at=when.isoformat())


def test_the_last_video_is_the_newest_not_the_best_match(fresh_store):
    import db
    import recall as rc

    start = datetime(2026, 11, 20, 9, 0, tzinfo=timezone.utc)
    for i in range(30):   # more older videos than search would ever return, rich in matching words
        _watched(db, f"Old Video {i}", start + timedelta(hours=i), f"https://www.youtube.com/watch?v=old{i}",
                 f"last thing watched on YouTube video number {i}")
    _watched(db, "Harbour Lane Ep 7", datetime(2026, 11, 29, 12, 13, tzinfo=timezone.utc), "https://www.youtube.com/watch?v=new")
    q = "what was the last thing I watched on YouTube?"
    done = list(rc.recall(q, None, None, tz=timezone.utc))[-1]
    assert '"Harbour Lane Ep 7"' in done["answer"] and "Sunday 29 November at 12:13" in done["answer"]
    # Watching an older video again makes it the last one, though it is not captured twice.
    again = datetime(2026, 11, 30, 8, 0, tzinfo=timezone.utc)
    db.insert_session("Google Chrome", "(3) Old Video 4 - YouTube", again.isoformat(),
                      (again + timedelta(minutes=5)).isoformat(), "switch")
    assert '"Old Video 4"' in list(rc.recall(q, None, None, tz=timezone.utc))[-1]["answer"]


def test_newest_matches_come_first_and_must_fit_the_subject(fresh_store):
    import db
    import recall as rc
    from fake_models import embed

    for tid, day, text in (("old", 1, "invoice parser notes"), ("new", 5, "invoice parser notes, revised"),
                           ("other", 9, "parser for calendars")):
        db.insert_trace(text, embed(text), source="screen_ocr", app_name="Notes", window_title=text, url="",
                        created_at=datetime(2026, 11, day, tzinfo=timezone.utc).isoformat(), trace_id=tid)
    q = "what was the last invoice parser note I wrote?"
    assert [m["id"] for m in rc.newest_matches(q, embed(q), None, None, None)] == ["new", "old"]


def test_last_watched_on_a_site_never_used_abstains(fresh_store):
    import recall as rc
    assert rc.latest_media("what was the last thing I watched on Netflix?", None, None) is None


def test_a_last_video_question_with_a_subject_goes_to_search(fresh_store):
    import db
    import recall as rc

    _watched(db, "Raft Explained", datetime(2026, 11, 1, tzinfo=timezone.utc), "https://www.youtube.com/watch?v=r")
    _watched(db, "Lentil Soup", datetime(2026, 11, 9, tzinfo=timezone.utc), "https://www.youtube.com/watch?v=s")
    for q in ("what was the last video I watched about Raft?", "when did I last watch Raft Explained?"):
        assert rc.latest_media(q, None, None) is None
