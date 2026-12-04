"""Demo mode: an invented day, and nothing real recorded."""

import importlib
import io
import secrets
import sys

from test_api import TOKEN, forget_engine_modules, no_network  # noqa: F401  (fixture)


def test_demo_mode_seeds_an_invented_day_and_records_nothing_real(tmp_path, monkeypatch, no_network):
    monkeypatch.setenv("ENGRAM_FAKE_MODELS", "1")
    monkeypatch.setenv("ENGRAM_TOKEN", TOKEN)
    monkeypatch.setenv("ENGRAM_DATA_DIR", str(tmp_path / "demo"))
    monkeypatch.setenv("ENGRAM_MODEL_DIR", str(tmp_path / "models"))
    monkeypatch.setenv("ENGRAM_DEMO", "workday")
    monkeypatch.setattr(sys, "stdin", io.StringIO(secrets.token_hex(32) + "\n"))
    forget_engine_modules()
    main = importlib.import_module("main")
    from fastapi.testclient import TestClient

    client = TestClient(main.app)
    client.headers.update({"X-Engram-Token": TOKEN})
    from evaluation import workday_fixture as fx
    memories = client.get("/memories").json()
    n = len(fx.TRACES)
    assert len(memories) == n and {m["id"] for m in memories} >= {"w03", "w14"}
    # Real windows on screen are not recorded.
    assert client.post("/capture/screen", json={"app_name": "Notes", "window_title": "real", "text": "real words " * 20}).json()["saved"] is False
    assert client.post("/activity", json={"app_name": "Notes", "window_title": "real"}).json()["ignored"] is True
    assert len(client.get("/memories").json()) == n
    # The workday is moved so that its Tuesday is yesterday.
    from datetime import datetime
    from timeparse import logical_today
    tuesday = next(m for m in memories if m["id"] == "w03")["created_at"]
    assert (logical_today(datetime.now().astimezone()) - datetime.fromisoformat(tuesday).astimezone().date()).days == 1
    client.close()
    main.store.close_thread_connection()
    forget_engine_modules()
