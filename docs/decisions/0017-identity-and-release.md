# 0017: Identity and the first release

- **Status:** Accepted
- **Date:** 2026-12-04

## Context

By Phase 8 Engram worked, but it didn't look like one thing. The menu bar
used the default app icon, the floating mark had its own drawing, and the
README was a long log of phases. There was also no way to try Engram without
building it from source. Two evaluation misses remained that had simple
causes.

## Decision

**One glyph, generated.** The mark is one continuous line that thins and
fades at one end. `scripts/brand/glyph.py` computes it, and every use comes
from that script: the app icon, the menu bar template image, the floating
mark, the sidebar and ask panel, the README and the social preview. See
[docs/identity.md](../identity.md).

**One signature accent.** The warm palette and IBM Plex stay. Ember
(`#C2410C`, `#F08A5D` in dark) marks the trace: the glyph, a connection on
the mark, and the thing each diagram is about. Teal remains the colour of
actions.

**Diagrams drawn in code.** `scripts/brand/diagrams.py` draws the README's
diagrams in one style, light and dark, with invented content only. There is
no Mermaid.

**An unsigned release.** The first release is a `.dmg` from
`npm run tauri build`, ad-hoc signed (`signingIdentity: "-"`), because
there is no Apple Developer account yet. The README gives the first-open
steps: Open Anyway in Privacy & Security, or remove the quarantine
attribute. The models are not inside the app. `scripts/install-models.sh`
installs them with curl and pinned SHA-256 hashes, for people without Python,
and a test keeps it in step with `fetch_models.py`. Engram itself still
never touches the network.

**Raw memories before episodes.** For content questions, Recall now numbers
the raw memories before matching episodes. This refines ADR 0013, which put
episodes first. The details a question asks about live in the raw memories.
An unrelated episode in the first place made the model decline an answer
that the second source contained. Episodes are still offered, and they
still answer once their raw captures have faded.

**Quotes are kept whole.** Text inside quotation marks no longer ends a
sentence, so a quoted note of two sentences isn't cut in half and then
dropped as a fragment.

## Consequences

The project now reads as one thing, and anyone can try it without building
it. The cost of the unsigned release is friction on first open, and macOS
treats every new version as a new app for Keychain and privacy permissions.
Signing and notarising need an Apple Developer ID, and remain future work.

The two Recall changes fixed two known evaluation misses. They were aimed at
those misses, so the 100% on the workday set that followed is not an unseen
result (see docs/eval).
