"""Video and music pages: the title is the fact, the page around it is noise.

A YouTube or Spotify page is mostly other things: recommendations, the home
feed, comments, "up next". Captured whole, that text lets a small model
blend another artist's album into the video the user actually watched (seen
in the Phase 7 live test). So for these sites Engram keeps what the window
title says, quoted as written, and treats feed pages (home, search,
subscriptions) as having nothing to remember. Activity sessions still record
the time spent there.
"""

from __future__ import annotations

import re
from urllib.parse import urlparse

# host -> (site name, verb). Only pages whose title names one video, song or
# episode get the verb; everything else on these hosts is a feed.
SITES = {
    "youtube.com": ("YouTube", "Watched"),
    "m.youtube.com": ("YouTube", "Watched"),
    "music.youtube.com": ("YouTube Music", "Listened to"),
    "open.spotify.com": ("Spotify", "Opened"),
    "soundcloud.com": ("SoundCloud", "Listened to"),
    "netflix.com": ("Netflix", "Watched"),
    "twitch.tv": ("Twitch", "Watched"),
    "vimeo.com": ("Vimeo", "Watched"),
}

# Desktop apps whose window title is the playing item.
APPS = {"Spotify": ("Spotify", "Listened to"), "Music": ("Apple Music", "Listened to"), "TV": ("Apple TV", "Watched")}

# Paths that show one item; anything else on a media host is a feed or a list.
_ITEM_PATHS = {
    "YouTube": re.compile(r"^/(watch|shorts/[\w-]+|live/[\w-]+)"),
    "YouTube Music": re.compile(r"^/watch"),
    "Spotify": re.compile(r"^/(track|episode|album|playlist|show)/"),
    "SoundCloud": re.compile(r"^/[^/]+/[^/]+"),   # /artist/track
    "Netflix": re.compile(r"^/watch/"),
    "Twitch": re.compile(r"^/(?!directory)[^/]+/?$"),  # a channel is a stream
    "Vimeo": re.compile(r"^/\d+"),
}

_SUFFIXES = re.compile(
    r"\s*(?:[-–—|•·]\s*)?(?:YouTube Music|YouTube|Spotify(?: – Web Player)?|SoundCloud|Netflix|Twitch|Vimeo)\s*$",
    re.IGNORECASE,
)
_NOISE = re.compile(r"^\s*\(\d+\+?\)\s*|[\U0001F507-\U0001F50A]")  # "(643) " unread count, speaker icons
_LYRICS = re.compile(r"\s*-\s*song and lyrics by\s*", re.IGNORECASE)


def site_for(app_name: str, url: str) -> tuple[str, str] | None:
    """(site, verb) when this window is a video or music service, else None."""
    if app_name in APPS:
        return APPS[app_name]
    host = (urlparse(url).hostname or "").lower() if url else ""
    host = host[4:] if host.startswith("www.") else host
    return SITES.get(host)


def clean_title(title: str) -> str:
    """'(643) Song Title - YouTube 🔊' -> 'Song Title'."""
    t = _NOISE.sub(" ", title or "")
    t = _LYRICS.sub(" by ", t)
    t = _SUFFIXES.sub("", t)
    return " ".join(t.split()).strip(" -–—|•·")


_SITE_NAMES = {name.lower() for name, _ in list(SITES.values()) + list(APPS.values())}


def bare_title(title: str) -> bool:
    """A window title that names no video, song or page: empty, or just a
    site ("(643) YouTube 🔊" while a feed plays in the background)."""
    name = clean_title(title).lower()
    return not name or name in _SITE_NAMES or name in ("spotify premium", "spotify free")


MEDIA_VERBS = re.compile(r"\b(watch(?:ed|ing)?|listen(?:ed|ing)?|play(?:ed|ing)?|stream(?:ed|ing)?)\b", re.IGNORECASE)
_QUOTED = re.compile(r'["“]([^"”]{3,})["”]')


def unbacked_claim(sentence: str, evidence: str) -> bool:
    """A sentence that says the user watched or listened to something on a
    media site but quotes no title found in its sources ("You listened to
    YouTube audio content at 20:07")."""
    if not MEDIA_VERBS.search(sentence):
        return False
    known = evidence.lower()
    if not any(site in known for site in _SITE_NAMES):
        return False   # not about a media site: "I watched the lecture" in a note
    return not any(t.lower().strip() in known for t in _QUOTED.findall(sentence))


def is_item_page(site: str, url: str) -> bool:
    if not url:  # a desktop app: its title is the playing item
        return True
    pattern = _ITEM_PATHS.get(site)
    return bool(pattern and pattern.match(urlparse(url).path or "/"))


# Returned for a video or song page whose window title is missing for the
# moment (Chrome reports an empty title now and then, for example while a
# video plays): wait for the title rather than keep the page's text.
UNTITLED = "untitled"


def fact(app_name: str, title: str, url: str) -> str | None:
    """The one sentence worth keeping about a media window, or None when
    it is not a media window. Returns "" for a feed page (nothing to keep)
    and UNTITLED for an item page whose title is not known yet."""
    found = site_for(app_name, url)
    if not found:
        return None
    site, verb = found
    if not is_item_page(site, url):
        return ""
    name = clean_title(title)
    if not name:
        return UNTITLED
    if name.lower().startswith(site.lower()):
        return ""
    return f'{verb} on {site}: "{name}"'
