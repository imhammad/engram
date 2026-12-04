"""Demo mode, for screen recordings: Engram filled with an invented workday.

    ENGRAM_DEMO=workday ENGRAM_DATA_DIR=<an empty folder> npm run tauri dev

Only ever for an empty store in a folder of its own. On first start the
evaluation's invented workday is loaded, moved in time so that its Tuesday
is yesterday and its after-midnight session is early this morning, and then
consolidated like any finished day. While demo mode is on, nothing real is
recorded: captures and activity from the windows on screen are ignored, so
a recording shows only invented data.
"""

import os
from datetime import datetime, timedelta

FIXTURES = {"workday"}


def mode() -> str | None:
    name = os.environ.get("ENGRAM_DEMO", "").strip()
    return name if name in FIXTURES else None


def seed(embed) -> int:
    """Load the fixture into an empty store. Returns the traces loaded."""
    import importlib

    import db
    from timeparse import logical_today

    name = mode()
    if not name or db.memory_count() > 0:
        return 0
    fx = importlib.import_module(f"evaluation.{name}_fixture")
    now = datetime.now().astimezone()
    # The fixture's own day (Tuesday, which its NOW still belongs to) becomes yesterday.
    days = (logical_today(now) - logical_today(fx.NOW)).days - 1
    fx.load(embed, shift=timedelta(days=days))
    return len(fx.TRACES)
