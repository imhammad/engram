"""The Engram glyph: one continuous line that thins and fades at one end.

A trace slowly forgetting. The line is a centreline of cubic Bezier
segments, drawn as a filled outline whose width tapers from WIDTH_START to
WIDTH_END, with opacity falling to nothing along the tail. Everything is
computed here, so every size and colour comes from the same shape:

    python3 scripts/brand/glyph.py      # writes assets/brand/*.svg

Standard library only.
"""

import math
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "assets" / "brand"

# Centreline in a 100 x 100 box: a small loop, then a long tail that drifts away.
SEGMENTS = [
    ((20, 64), (17, 34), (50, 25), (53, 45)),
    ((53, 45), (55, 60), (33, 66), (35, 51)),
    ((35, 51), (37, 39), (60, 33), (86, 31)),
]
WIDTH_START, WIDTH_END = 7.0, 0.5
FADE_FROM = 0.42
FILL = 0.86       # share of the box's width the glyph spans   # share of the length after which the line starts to fade


def bezier(p, t):
    (x0, y0), (x1, y1), (x2, y2), (x3, y3) = p
    u = 1 - t
    return (u**3 * x0 + 3 * u * u * t * x1 + 3 * u * t * t * x2 + t**3 * x3,
            u**3 * y0 + 3 * u * u * t * y1 + 3 * u * t * t * y2 + t**3 * y3)


def centreline(steps=60):
    pts = []
    for i, seg in enumerate(SEGMENTS):
        for k in range(steps + (1 if i == len(SEGMENTS) - 1 else 0)):
            pts.append(bezier(seg, k / steps))
    return pts


def outline(pts, width_start=None):
    global WIDTH_START
    if width_start:
        saved, WIDTH_START = WIDTH_START, width_start
    lengths = [0.0]
    for a, b in zip(pts, pts[1:]):
        lengths.append(lengths[-1] + math.dist(a, b))
    total = lengths[-1]
    left, right = [], []
    for i, (x, y) in enumerate(pts):
        a, b = pts[max(i - 1, 0)], pts[min(i + 1, len(pts) - 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = math.hypot(dx, dy) or 1
        nx, ny = -dy / n, dx / n
        s = lengths[i] / total
        w = (WIDTH_START + (WIDTH_END - WIDTH_START) * s ** 0.8) / 2
        left.append((x + nx * w, y + ny * w))
        right.append((x - nx * w, y - ny * w))
    # A round cap at the start, sweeping round the back of the line; a point at the end.
    x0, y0 = pts[0]
    r = WIDTH_START / 2
    tx, ty = pts[1][0] - x0, pts[1][1] - y0
    back = math.atan2(-ty, -tx)
    a_right = math.atan2(right[0][1] - y0, right[0][0] - x0)
    sweep = (back - a_right + math.pi) % (2 * math.pi) - math.pi   # signed angle to the back
    sweep = math.copysign(math.pi, sweep)
    cap = [(x0 + r * math.cos(a_right + sweep * k / 12), y0 + r * math.sin(a_right + sweep * k / 12)) for k in range(1, 12)]
    ring = left + list(reversed(right)) + cap
    # Centre the drawing in the 100 x 100 box, filling FILL of its width.
    xs, ys = [p[0] for p in ring], [p[1] for p in ring]
    k = FILL * 100 / (max(xs) - min(xs))
    mx, my = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    ring = [(50 + (x - mx) * k, 50 + (y - my) * k) for x, y in ring]
    pts = [(50 + (x - mx) * k, 50 + (y - my) * k) for x, y in pts]
    d = "M" + " L".join(f"{x:.2f} {y:.2f}" for x, y in ring) + "Z"
    if width_start:
        WIDTH_START = saved
    return d, pts[0], pts[-1]


def svg(colour, size=100, bg=None, pad=0, gid="fade", weight=None):
    """weight: a heavier start for small sizes (menu bar, the mark)."""
    d, start, end = outline(centreline(), weight)
    fade = f"""<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="{start[0]:.1f}" y1="0" x2="{end[0]:.1f}" y2="0">
      <stop offset="0" stop-color="{colour}"/><stop offset="{FADE_FROM}" stop-color="{colour}"/>
      <stop offset="1" stop-color="{colour}" stop-opacity="0.04"/></linearGradient>"""
    box = f"{-pad} {-pad} {100 + 2 * pad} {100 + 2 * pad}"
    back = f'<rect x="{-pad}" y="{-pad}" width="{100 + 2 * pad}" height="{100 + 2 * pad}" rx="{(100 + 2 * pad) * 0.225:.1f}" fill="{bg}"/>' if bg else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{box}" width="{size}" height="{size}" role="img" aria-label="Engram">'
            f"<defs>{fade}</defs>{back}<path d=\"{d}\" fill=\"url(#{gid})\"/></svg>\n")


def path_data():
    return outline(centreline())


if __name__ == "__main__":
    import json
    OUT.mkdir(parents=True, exist_ok=True)
    palette = json.loads((Path(__file__).parent / "palette.json").read_text())
    (OUT / "glyph-light.svg").write_text(svg(palette["ink"]["light"]))
    (OUT / "glyph-dark.svg").write_text(svg(palette["ink"]["dark"]))
    (OUT / "glyph-accent.svg").write_text(svg(palette["accent"]["light"]))
    # The app icon: the glyph on a warm tile, macOS rounded square.
    (OUT / "app-icon.svg").write_text(svg(palette["accent"]["light"], size=1024, bg=palette["canvas"]["light"], pad=14))
    # Menu bar template: black, macOS tints it for light and dark menu bars.
    (OUT / "menubar-template.svg").write_text(svg("#000000", size=44, weight=11))
    (OUT / "glyph-small-light.svg").write_text(svg(palette["ink"]["light"], weight=11))
    (OUT / "glyph-small-dark.svg").write_text(svg(palette["ink"]["dark"], weight=11))
    # The same shape inside the app: a module for React, and the floating mark.
    d, start, end = outline(centreline())
    ds, s_start, s_end = outline(centreline(), 11)
    (REPO / "app" / "src" / "glyph.ts").write_text(
        "// Generated by scripts/brand/glyph.py. Do not edit by hand.\n"
        f"export const GLYPH = {{ path: \"{d}\", fadeFrom: {start[0]:.1f}, fadeTo: {end[0]:.1f}, fadeAt: {FADE_FROM} }};\n"
        f"export const GLYPH_SMALL = {{ path: \"{ds}\", fadeFrom: {s_start[0]:.1f}, fadeTo: {s_end[0]:.1f}, fadeAt: {FADE_FROM} }};\n")
    mark = REPO / "app" / "public" / "mark.html"
    html = mark.read_text()
    a, b = html.index("<!-- glyph:start -->"), html.index("<!-- glyph:end -->")
    block = (f'<!-- glyph:start -->\n      <svg viewBox="0 0 100 100" aria-hidden="true"><defs>'
             f'<linearGradient id="fade" gradientUnits="userSpaceOnUse" x1="{s_start[0]:.1f}" y1="0" x2="{s_end[0]:.1f}" y2="0">'
             f'<stop offset="0" stop-color="#fff"/><stop offset="{FADE_FROM}" stop-color="#fff"/>'
             f'<stop offset="1" stop-color="#fff" stop-opacity="0.04"/></linearGradient>'
             f'<mask id="m"><rect width="100" height="100" fill="url(#fade)"/></mask></defs>'
             f'<path class="stroke" mask="url(#m)" d="{ds}"/></svg>\n      ')
    mark.write_text(html[:a] + block + html[b:])
    print("wrote", ", ".join(sorted(p.name for p in OUT.glob("*.svg"))), "+ app/src/glyph.ts, app/public/mark.html")
