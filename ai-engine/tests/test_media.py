"""Video and music pages keep their title, not the feed around them."""

import pytest

import media
from test_api import engine, no_network  # noqa: F401  (fixtures)


@pytest.mark.parametrize("app,title,url,expected", [
    ("Google Chrome", "(643) Bulbulay Ep 262 - ARY Digital Drama - YouTube 🔊", "https://www.youtube.com/watch?v=x",
     'Watched on YouTube: "Bulbulay Ep 262 - ARY Digital Drama"'),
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
