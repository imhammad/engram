"""The README's diagrams, drawn by hand in code, in one style.

Fine 1.25 px lines, the warm palette, the ember accent for the thing each
diagram is about, IBM Plex (with system fallbacks, since GitHub shows SVGs
as images without web fonts). Each figure is written twice, for light and
dark, and the README picks one with <picture>:

    python3 scripts/brand/diagrams.py     # writes assets/readme/*.svg

Everything shown is invented. Standard library only.
"""

import json
import math
import random
from pathlib import Path

import glyph

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "assets" / "readme"
PALETTE = json.loads((Path(__file__).parent / "palette.json").read_text())
FONT = "'IBM Plex Sans', -apple-system, 'Helvetica Neue', Arial, sans-serif"
MONO = "'IBM Plex Mono', ui-monospace, Menlo, monospace"


class Canvas:
    def __init__(self, w, h, mode):
        self.w, self.h, self.mode = w, h, mode
        self.c = {k: v[mode] for k, v in PALETTE.items()}
        self.parts = []

    def add(self, s):
        self.parts.append(s)

    def text(self, x, y, s, size=13, colour="ink", anchor="start", weight=400, mono=False, opacity=1):
        s = s.replace("&", "&amp;").replace("<", "&lt;")
        self.add(f'<text x="{x}" y="{y}" font-family="{MONO if mono else FONT}" font-size="{size}" font-weight="{weight}" '
                 f'fill="{self.c[colour]}" text-anchor="{anchor}" opacity="{opacity}">{s}</text>')

    def box(self, x, y, w, h, colour="border", fill="surface", r=8, width=1.25, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{self.c[fill]}" '
                 f'stroke="{self.c[colour]}" stroke-width="{width}"{d}/>')

    def line(self, x1, y1, x2, y2, colour="muted", width=1.25, dash=None, opacity=1):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{self.c[colour]}" stroke-width="{width}" '
                 f'stroke-linecap="round" opacity="{opacity}"{d}/>')

    def path(self, d, colour="muted", width=1.25, fill="none", opacity=1):
        self.add(f'<path d="{d}" stroke="{self.c[colour]}" stroke-width="{width}" fill="{fill}" '
                 f'stroke-linecap="round" stroke-linejoin="round" opacity="{opacity}"/>')

    def arrow(self, x1, y1, x2, y2, colour="muted"):
        self.line(x1, y1, x2, y2, colour)
        a = math.atan2(y2 - y1, x2 - x1)
        for s in (-1, 1):
            self.line(x2, y2, x2 - 6 * math.cos(a + s * 0.45), y2 - 6 * math.sin(a + s * 0.45), colour)

    def dot(self, x, y, r=3, colour="ink", opacity=1):
        self.add(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{self.c[colour]}" opacity="{opacity}"/>')

    def glyph(self, x, y, size, colour="accent"):
        d, start, end = glyph.outline(glyph.centreline())
        gid = f"g{len(self.parts)}"
        k = size / 100
        self.add(f'<g transform="translate({x} {y}) scale({k})"><defs><linearGradient id="{gid}" gradientUnits="userSpaceOnUse" '
                 f'x1="{start[0]:.1f}" y1="0" x2="{end[0]:.1f}" y2="0"><stop offset="0" stop-color="{self.c[colour]}"/>'
                 f'<stop offset="{glyph.FADE_FROM}" stop-color="{self.c[colour]}"/><stop offset="1" stop-color="{self.c[colour]}" '
                 f'stop-opacity="0.04"/></linearGradient></defs><path d="{d}" fill="url(#{gid})"/></g>')

    def svg(self, title):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}" '
                f'role="img" aria-label="{title}"><title>{title}</title>'
                f'<rect width="{self.w}" height="{self.h}" rx="12" fill="{self.c["canvas"]}"/>' + "".join(self.parts) + "</svg>\n")


def step(c, x, y, w, title, sub, accent=False):
    c.box(x, y, w, 58, colour="accent" if accent else "border")
    c.text(x + 12, y + 24, title, 13, "accent" if accent else "ink", weight=600)
    c.text(x + 12, y + 43, sub, 11.5, "muted")


def capture(mode):
    c = Canvas(880, 250, mode)
    c.text(24, 34, "Capture", 15, weight=600)
    c.text(24, 54, "A window that stays in front for 30 seconds is read once, then looked at again every 2 minutes.", 12, "muted")
    xs = [22, 194, 366, 538, 710]
    steps = [("Window in front", "30 s, or Keep ⌥⇧K"), ("Read its text", "Accessibility or OCR"),
             ("Keep things out", "exclusions, private"), ("Clean and check", "redact, gate, dedupe"),
             ("Encrypted store", "one SQLCipher file")]
    for i, (x, (t, s)) in enumerate(zip(xs, steps)):
        step(c, x, 88, 148, t, s, accent=i == 4)
        if i:
            c.arrow(x - 22, 117, x - 3, 117)
    # What is dropped falls out below the line, faded.
    for x, label in ((366, "excluded: never read"), (538, "noise, duplicates, secrets")):
        c.line(x + 74, 146, x + 74, 182, "muted", dash="2 4")
        c.text(x + 74, 200, label, 11.5, "muted", anchor="middle", opacity=0.8)
    c.text(24, 232, "Video and music pages keep only their title. Nothing is sent anywhere.", 11.5, "muted")
    return c.svg("Capture: a window in front is read, filtered, cleaned and stored encrypted on the Mac")


def consolidation(mode):
    c = Canvas(880, 300, mode)
    c.text(24, 34, "Consolidation", 15, weight=600)
    c.text(24, 54, "When a day is over, its traces are grouped into episodes, and each episode is summarised with citations.", 12, "muted")
    rng = random.Random(4)
    groups = [(40, 220), (246, 426), (452, 632), (658, 838)]
    for gx0, gx1 in groups:
        for _ in range(int((gx1 - gx0) / 16)):
            x = rng.uniform(gx0, gx1)
            c.line(x, 96, x, 112 + rng.uniform(0, 14), "ink", opacity=0.55)
    c.line(40, 130, 840, 130, "border")
    c.text(40, 150, "traces", 11, "muted", mono=True)
    for gx0, gx1 in groups:
        c.path(f"M{gx0} 166 Q{gx0} 176 {gx0 + 10} 176 L{gx1 - 10} 176 Q{gx1} 176 {gx1} 166", "accent")
        c.line((gx0 + gx1) / 2, 176, (gx0 + gx1) / 2, 196, "accent")
    titles = ["Fixing the rate limiter", "Stand-up and planning", "Reading on indexes", "Migration after dinner"]
    for (gx0, gx1), t in zip(groups, titles):
        c.box(gx0, 198, gx1 - gx0, 46, colour="accent")
        c.text(gx0 + 6, 217, t, 12, "ink", weight=600)
        c.text(gx0 + 6, 235, "two sentences, cited [1][2]", 11, "muted")
    c.text(40, 278, "breaks over 20 minutes, changes of topic and blocks over 3 hours start a new episode", 11.5, "muted")
    return c.svg("Consolidation: a day's traces grouped into four episodes, each with a short cited summary")


def recall(mode):
    c = Canvas(880, 310, mode)
    c.text(24, 34, "Recall", 15, weight=600)
    c.text(24, 54, "Code decides what kind of question it is. Numbers come from code, words from the sources.", 12, "muted")
    step(c, 24, 146, 150, "Your question", "Option-Space, anywhere")
    routes = [("Activity", "time per app, by code", 84), ("Summary", "a day, from its episodes", 152), ("Content", "hybrid search, the model", 220)]
    for t, s, y in routes:
        c.path(f"M174 175 C 212 175, 212 {y + 29}, 250 {y + 29}")
        step(c, 250, y, 210, t, s, accent=False)
        c.arrow(460, y + 29, 520, 175 + (y - 152) / 6)
    step(c, 522, 146, 156, "Cited answer", "sources [1] [2]", accent=True)
    c.arrow(678, 175, 708, 175)
    c.box(710, 136, 148, 78, colour="border", dash="3 4")
    c.text(722, 158, "Checked:", 11.5, "muted", weight=600)
    c.text(722, 176, "uncited sentences,", 11.5, "muted")
    c.text(722, 192, "unsupported names", 11.5, "muted")
    c.text(722, 208, "are dropped", 11.5, "muted")
    c.text(24, 294, "If nothing supports an answer: “I couldn't find that in your memories.”", 11.5, "muted")
    return c.svg("Recall: a question is routed to activity, summary or content, answered with citations, and checked")


def forgetting(mode):
    c = Canvas(880, 250, mode)
    c.text(24, 34, "Forgetting", 15, weight=600)
    c.text(24, 54, "Off until you choose it. Once a day is summarised, its raw traces can fade; the summary stays.", 12, "muted")
    x0, x1 = 60, 820
    c.arrow(x0, 196, x1 + 10, 196)
    c.text(x0, 216, "today", 11, "muted", mono=True)
    c.text(x1, 216, "older", 11, "muted", mono=True, anchor="end")
    rng = random.Random(9)
    for i in range(70):
        x = x0 + (x1 - x0) * i / 70 + rng.uniform(-3, 3)
        age = (x - x0) / (x1 - x0)
        op = 0.85 if age < 0.45 else max(0.08, 0.85 - (age - 0.45) * 2.4)
        c.line(x, 150, x, 168 + rng.uniform(0, 10), "ink", opacity=op)
    c.line(x0 + (x1 - x0) * 0.45, 92, x0 + (x1 - x0) * 0.45, 182, "accent", dash="3 4")
    c.text(x0 + (x1 - x0) * 0.45 - 8, 124, "after 7, 14 or 30 days", 11.5, "accent", anchor="end")
    for x, label in ((690, "kept"), (760, "just used")):
        c.line(x, 140, x, 180, "accent", width=2)
        c.text(x, 132, label, 11, "accent", anchor="middle")
    c.box(520, 72, 300, 30, colour="accent", fill="surface")
    c.text(532, 92, "episodes and day summaries stay", 12, "ink", weight=600)
    return c.svg("Forgetting: raw traces fade with age after their day is summarised, except kept and recently used ones")


def timeline(mode):
    """The centrepiece: one invented day, traces condensing into episodes, the rest fading."""
    c = Canvas(880, 450, mode)
    c.text(24, 34, "One invented day", 15, weight=600)
    c.text(24, 54, "Tuesday 1 December. Top: what was captured. Middle: the episodes it condenses into. Bottom: the raw traces fading.", 12, "muted")
    x0, x1, h0, h1 = 96, 850, 8, 25.5

    def x(h):
        return x0 + (x1 - x0) * (h - h0) / (h1 - h0)

    def hhmm(h):
        return f"{int(h) % 24:02d}:{int(round((h % 1) * 60)):02d}"

    for h in range(8, 26, 2):
        c.line(x(h), 92, x(h), 296, "border", opacity=0.6)
        c.text(x(h), 316, f"{h % 24:02d}:00", 10.5, "muted", anchor="middle", mono=True)
    episodes = [(8.5, 10.0, "Discount cap in billing.rs"), (10.0, 10.7, "Token buckets and Postgres indexes"),
                (11.0, 12.0, "Stand-up: the release moves to Monday"), (14.0, 15.0, "Q4 plan for the ledger"),
                (15.5, 17.5, "Rate limiter in the gateway"), (23.6, 25.1, "Migration 0007, after midnight")]
    rng = random.Random(1)
    ticks = []
    for a, b, _ in episodes:
        ticks += [(rng.uniform(a, b), rng.uniform(0, 14), 0.75) for _ in range(int((b - a) * 14))]
    ticks += [(rng.uniform(8, 25), rng.uniform(0, 4), 0.35) for _ in range(26)]
    for t, extra, op in ticks:
        c.line(x(t), 100, x(t), 112 + extra, "ink", opacity=op)
    c.text(x0 - 12, 118, "traces", 10.5, "muted", anchor="end", mono=True)
    c.text(x0 - 12, 202, "episodes", 10.5, "muted", anchor="end", mono=True)
    for i, (a, b, _) in enumerate(episodes, 1):
        m = (x(a) + x(b)) / 2
        c.path(f"M{x(a)} 132 C {x(a)} 166, {m - 4} 160, {m} 186", "accent", opacity=0.7)
        c.path(f"M{x(b)} 132 C {x(b)} 166, {m + 4} 160, {m} 186", "accent", opacity=0.7)
        c.add(f'<circle cx="{m}" cy="198" r="9" fill="{c.c["accent"]}"/>')
        c.text(m, 202, str(i), 10.5, "canvas", anchor="middle", weight=600)
    # The raw traces, later: the same ticks, fading.
    c.text(x0 - 12, 270, "raw, later", 10.5, "muted", anchor="end", mono=True)
    for t, extra, op in ticks:
        c.line(x(t), 258, x(t), 266 + extra / 3, "muted", opacity=op * 0.28)
    # The episodes, as Engram keeps them.
    for i, (a, b, title) in enumerate(episodes, 1):
        col, row = (i - 1) // 3, (i - 1) % 3
        lx, ly = 96 + col * 390, 356 + row * 24
        c.add(f'<circle cx="{lx}" cy="{ly - 4}" r="8" fill="{c.c["accent"]}"/>')
        c.text(lx, ly, str(i), 10, "canvas", anchor="middle", weight=600)
        c.text(lx + 16, ly, f"{hhmm(a)}\u2013{hhmm(b)}", 11, "muted", mono=True)
        c.text(lx + 112, ly, title, 12, "ink")
    c.glyph(22, 410, 30)
    c.text(x1, 432, "Forgetting is off until you choose it. Episodes and the day's summary stay either way.", 11, "muted", anchor="end")
    return c.svg("One invented day: captured traces condense into six episodes, and the raw traces fade")


def social():
    """1280 x 640 preview image for the repository (light)."""
    c = Canvas(1280, 640, "light")
    c.add(f'<rect width="1280" height="640" fill="{c.c["canvas"]}"/>')
    c.glyph(120, 170, 300)
    c.text(470, 300, "Engram", 96, "ink", weight=600)
    c.text(474, 360, "A private memory for your Mac.", 34, "muted")
    c.text(474, 410, "It remembers what you saw, condenses it, and lets the rest fade.", 24, "muted")
    c.text(474, 520, "On-device · encrypted · nothing leaves your Mac", 22, "accent", mono=True)
    return c.svg("Engram: a private memory for your Mac")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in (("capture", capture), ("consolidation", consolidation), ("recall", recall),
                     ("forgetting", forgetting), ("timeline", timeline)):
        for mode in ("light", "dark"):
            (OUT / f"{name}-{mode}.svg").write_text(fn(mode))
    (OUT / "social-preview.svg").write_text(social())
    print("wrote", len(list(OUT.glob("*.svg"))), "files to", OUT.relative_to(REPO))
