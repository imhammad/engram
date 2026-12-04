# Engram's identity

Engram should look like a quiet, careful tool. It is warm rather than
techy, written rather than decorated, and it has one mark that means
something.

## The glyph

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/brand/glyph-dark.svg">
  <img src="../assets/brand/glyph-light.svg" width="96" alt="The Engram glyph">
</picture>

One continuous line. It makes a small loop and then runs out into a long
tail that thins and fades. It is a trace slowly forgetting, which is what
Engram is about: what you saw is kept for a while, condensed into what
mattered, and the rest is allowed to fade.

- **One source.** [`scripts/brand/glyph.py`](../scripts/brand/glyph.py)
  computes the shape (a Bezier centreline, a tapering width and a fade along
  the tail). Every use is generated from it: the light, dark and ember SVGs
  in `assets/brand/`, the app icon, the menu bar template, the floating mark
  (`app/public/mark.html`) and the React `Glyph` component
  (`app/src/glyph.ts`). Change the shape there, run the script, and every
  place follows.
- **Two weights.** The regular cut is for 32 px and up. The `small` cut
  starts heavier, so the loop stays open at 16 to 24 px (the menu bar, the
  mark and the sidebar).
- **Where it appears:**
  - the app icon: ember on the warm canvas, in a rounded square;
  - the menu bar: a black template image that macOS tints for light and dark menu bars;
  - the floating mark;
  - the sidebar and the ask panel;
  - the README header;
  - the social preview.
- **Don't** outline it, add a second line, rotate it, or put text inside the
  loop.

## Colour

The palette stays warm and quiet. It has one signature accent, ember, used
only for the trace: the glyph, a connection glowing on the mark, and the
thing each diagram is about.

| Role | Light | Dark | Used for |
| --- | --- | --- | --- |
| Canvas | `#F7F5F2` | `#1E1C19` | backgrounds |
| Surface | `#FFFFFF` | `#26231F` | cards, panels |
| Border | `#E5E2DC` | `#3A3530` | hairlines |
| Ink | `#22201C` | `#EDE9E3` | text |
| Muted | `#6B6B65` | `#A8A29A` | secondary text |
| Teal | `#0F6B5C` | `#7CC4AD` | actions: buttons, links, the capturing pulse |
| **Ember (signature)** | `#C2410C` | `#F08A5D` | the glyph, connections, diagram highlights |

Teal does things; ember marks a memory. Neither is used as a background
fill, and ember never appears more than once or twice on a screen. The
values live in [`scripts/brand/palette.json`](../scripts/brand/palette.json)
and, for the app, in `app/tailwind.config.js` (`accent` is teal, `trace` is
ember).

## Type

IBM Plex Sans for text and IBM Plex Mono for times, shortcuts and numbers.
Both are bundled with the app, so nothing is fetched from the network. Two
weights only: 400 and 600.

## Diagrams

The diagrams are drawn by hand in code
([`scripts/brand/diagrams.py`](../scripts/brand/diagrams.py)), one style for
all of them:

- fine 1.25 px lines, rounded ends, 8 px corner radius;
- ink for structure, muted for labels, ember for the one thing that matters;
- written twice, light and dark, and shown with `<picture>`;
- no Mermaid, no icons, no gradients except the glyph's fade;
- invented content only.

## Voice

Plain, specific and honest. Say what Engram does and does not do, give
numbers with their caveats, and don't promise more than the tests show. No
emoji in the interface.
