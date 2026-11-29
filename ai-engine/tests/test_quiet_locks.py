"""tqdm must not create a multiprocessing semaphore (the "leaked semaphore"
warning at every quit)."""

import multiprocessing.synchronize

import pytest


def test_progress_bars_use_a_thread_lock(monkeypatch):
    created = []
    original = multiprocessing.synchronize.SemLock.__init__
    monkeypatch.setattr(multiprocessing.synchronize.SemLock, "__init__",
                        lambda self, *a, **k: (created.append(1), original(self, *a, **k))[1])
    tqdm = pytest.importorskip("tqdm")

    import quiet_locks  # noqa: F401

    for _ in tqdm.tqdm(range(3), disable=False):
        pass
    assert created == []
