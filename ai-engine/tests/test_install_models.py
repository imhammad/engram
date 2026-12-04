"""scripts/install-models.sh (for the released app) installs exactly what
fetch_models.py does: the same files, revisions and hashes."""

import importlib.util
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def test_the_shell_installer_matches_fetch_models():
    spec = importlib.util.spec_from_file_location("fetch_models", REPO / "ai-engine/scripts/fetch_models.py")
    fm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fm)
    expected = {(m["repo"], m["revision"], m["subdir"] or ".", f, h) for m in fm.MODELS for f, h in m["files"].items()}
    sh = (REPO / "scripts/install-models.sh").read_text()
    found = {tuple(line.split()) for line in re.findall(r'^  "([^"]+)"$', sh, re.M)}
    assert found == expected
    for m in fm.MODELS:
        for d in m.get("empty_dirs", []):
            assert f'"{m["subdir"]}/{d}"' in sh
