"""Score watching and listening claims against what really happened.

Deliberately shares no code with media.py or recall.py. Recall removes such
claims with its own rules, so counting what is left with those same rules
would report zero whatever happened. Here each fixture lists, by hand, what
was watched or listened to (MEDIA_TRUTH), and any sentence with a wider set
of verbs that names none of it is counted. It over-counts on purpose: a
denial ("you did not watch") or a claim about a lecture counts too.
"""

import re

_CLAIM = re.compile(
    r"\b(watch\w*|view(?:ed|ing)|listen\w*|heard|hearing|play(?:ed|ing)|stream\w*|tuned? in\w*|"
    r"binge\w*|enjoy\w*|put on|audio|soundtrack)\b", re.IGNORECASE)
_SENTENCE = re.compile(r"(?<=[.!?\]])\s+(?=[A-Z])")


def false_claims(text: str, truth: list[str]) -> list[str]:
    return [s for s in _SENTENCE.split(text)
            if _CLAIM.search(s) and not any(t.lower() in s.lower() for t in truth)]
