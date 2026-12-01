"""The evaluation's media check must not depend on the filter it measures."""

import ast
from pathlib import Path

from evaluation import media_claims
from evaluation.media_claims import false_claims

TRUTH = ["Harbour Lane"]


def test_counts_claims_that_name_nothing_watched():
    assert len(false_claims("You listened to YouTube audio content at 20:07 [4].", TRUTH)) == 1
    assert len(false_claims("You tuned in to some clips [1]. You viewed a vlog [2].", TRUTH)) == 2
    assert len(false_claims('You watched "Glass Rivers" [1].', TRUTH)) == 1


def test_true_claims_and_other_sentences_pass():
    assert false_claims('You watched "Harbour Lane Ep 7" [1]. You edited parser.py [2].', TRUTH) == []


def test_it_shares_no_code_with_the_filter():
    tree = ast.parse(Path(media_claims.__file__).read_text())
    imported = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    assert imported == {"re"} and not any(isinstance(n, ast.ImportFrom) for n in ast.walk(tree))
