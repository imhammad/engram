"""Video and music pages keep their title, not the feed around them."""

import pytest

import media
from test_api import engine, no_network  # noqa: F401  (fixtures)


@pytest.mark.parametrize("app,title,url,expected", [
    ("Google Chrome", "(643) Harbour Lane Ep 12 - Northlight Drama - YouTube 🔊", "https://www.youtube.com/watch?v=x",
     'Watched on YouTube: "Harbour Lane Ep 12 - Northlight Drama"'),
    ("Google Chrome", "Night Drive - song and lyrics by Juno Hart | Spotify", "https://open.spotify.com/track/1",
     'Opened on Spotify: "Night Drive by Juno Hart"'),
    ("Google Chrome", "Paper Moons - YouTube Music", "https://music.youtube.com/watch?v=y",
     'Listened to on YouTube Music: "Paper Moons"'),
    ("Spotify", "Juno Hart - Night Drive", "", 'Listened to on Spotify: "Juno Hart - Night Drive"'),
    ("Google Chrome", "(643) YouTube", "https://www.youtube.com/", ""),              # the home feed
    ("Google Chrome", "lofi beats - YouTube", "https://www.youtube.com/results?search_query=lofi", ""),  # search
    ("Google Chrome", "Subscriptions - YouTube", "https://www.youtube.com/feed/subscriptions", ""),
    ("Spotify", "Spotify Premium", "", ""),                                         # nothing playing
    ("Google Chrome", "", "https://www.youtube.com/watch?v=x", media.UNTITLED),     # title missing for a moment
    ("Google Chrome", "Electroencephalography - Wikipedia", "https://en.wikipedia.org/wiki/EEG", None),
    ("Notes", "Meeting with Dr. Lee", "", None),
])
def test_fact(app, title, url, expected):
    assert media.fact(app, title, url) == expected


def test_capture_of_a_video_keeps_only_its_title(engine):
    main, client = engine
    page = {"app_name": "Google Chrome", "window_title": "(3) Paper Moons Reaction - YouTube",
            "url": "https://www.youtube.com/watch?v=abc", "trigger": "dwell",
            "text": "Paper Moons Reaction Up next Mira Vale Glass Rivers official album stream and many more words here"}
    saved = client.post("/capture/screen", json=page).json()
    assert saved["saved"] and saved["memory"]["content"] == 'Watched on YouTube: "Paper Moons Reaction"'
    feed = client.post("/capture/screen", json={**page, "window_title": "(3) YouTube", "url": "https://www.youtube.com/"}).json()
    assert not feed["saved"] and "feed" in feed["reason"]
    ledger = client.get("/ledger?limit=2").json()
    entries = ledger if isinstance(ledger, list) else ledger["entries"]
    assert entries[0]["outcome"] == "skipped-feed" and entries[1]["text_source"] == "title"
    # A video page whose title is missing for the moment: nothing kept, nothing logged.
    waiting = client.post("/capture/screen", json={**page, "window_title": ""}).json()
    assert not waiting["saved"] and "title" in waiting["reason"]
    assert client.get("/ledger?limit=1").json()[0]["outcome"] == "skipped-feed"


def test_old_video_captures_are_shown_by_title(fresh_store):
    import recall

    old = {"id": "m1", "content": "Home Shorts Mira Vale Glass Rivers recommended", "app_name": "Google Chrome",
           "window_title": "Paper Moons Reaction - YouTube", "url": "https://www.youtube.com/watch?v=abc",
           "created_at": "2026-11-28T10:00:00+00:00"}
    feed = {**old, "id": "m2", "window_title": "YouTube", "url": "https://www.youtube.com/"}
    untitled = {**old, "id": "m3", "window_title": "", "url": "https://www.youtube.com/watch?v=def"}
    sources = recall.build_sources([old, feed, untitled], "what did I watch")
    assert [s.snippet for s in sources] == ['Watched on YouTube: "Paper Moons Reaction"']


@pytest.mark.parametrize("title,bare", [
    ("(643) YouTube 🔊", True), ("", True), ("YouTube Music", True), ("Spotify Premium", True),
    ("(643) Harbour Lane Ep 7 - Northlight Drama - YouTube 🔊", False), ("Lo-Fi Beats - YouTube", False),
])
def test_bare_titles_name_nothing(title, bare):
    assert media.bare_title(title) is bare


def test_watching_or_listening_needs_a_title_from_the_sources():
    import recall

    feed = ["Google Chrome (643) YouTube 🔊 for 5 minutes"]
    video = ['Google Chrome Watched on YouTube: "Harbour Lane Ep 7 - Northlight Drama"']
    clean, dropped, _ = recall.check_citations("You listened to YouTube audio content at 20:07 [1].", feed)
    assert clean == "" and dropped == 1
    ok = 'You watched "Harbour Lane Ep 7 - Northlight Drama" on YouTube today [1].'
    assert recall.check_citations(ok, video)[0] == ok
    # Not about a media site: left alone.
    assert recall.check_citations("You watched the Raft lecture [1].", ["Notes Raft lecture"])[0] == "You watched the Raft lecture [1]."


def test_feed_sessions_are_not_offered_as_sources(fresh_store):
    from datetime import datetime, timedelta, timezone

    import db
    import recall

    start = datetime(2026, 11, 29, 12, 0, tzinfo=timezone.utc)
    for i, title in enumerate(["(643) YouTube 🔊", "(643) Harbour Lane Ep 7 - Northlight Drama - YouTube 🔊"]):
        s = start + timedelta(minutes=10 * i)
        db.insert_session("Google Chrome", title, s.isoformat(), (s + timedelta(minutes=5)).isoformat(), "switch")
    found = recall.activity_matches("what did I watch on YouTube today?", None, timezone.utc)
    assert [m["window_title"] for m in found] == ["(643) Harbour Lane Ep 7 - Northlight Drama - YouTube 🔊"]
