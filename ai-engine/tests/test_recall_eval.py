"""The evaluation fixture through the real pipeline with stand-in models:
retrieval finds every gold memory, and activity answers are exact."""

from evaluation import recall_fixture as fx


def test_fixture_retrieval_and_activity_answers(fresh_store):
    import recall
    from fake_models import FakeLlama
    from vector_store import embed_text

    fx.load(embed_text)
    llm = FakeLlama()
    for kind, question, groups, gold in fx.QUESTIONS:
        events = list(recall.recall(question, llm, embed_text, tz=fx.TZ, now=fx.NOW))
        meta, done = events[0], events[-1]
        expected_route = {"latest": "content", "unanswerable": "content", "episode": "content", "day": "summary"}.get(kind, kind)
        assert done["route"] == expected_route, question
        if kind == "activity":
            answer = done["answer"].lower()
            assert all(any(k.lower() in answer for k in g) for g in groups), (question, done["answer"])
        if kind == "content":
            assert set(gold) & {s["id"] for s in meta["sources"]}, question


def test_a_watched_video_is_not_mixed_with_its_recommendations(fresh_store):
    import recall
    from fake_models import FakeLlama
    from vector_store import embed_text

    fx.load(embed_text)
    for question in ("Which album reaction did I watch on YouTube?", "Give me a recap of today"):
        events = list(recall.recall(question, FakeLlama(), embed_text, tz=fx.TZ, now=fx.NOW))
        shown = " ".join(s["snippet"] for s in events[0]["sources"]) + " " + events[-1]["answer"]
        assert not any(name in shown for name in fx.RECOMMENDED_ONLY), (question, shown)
    content = list(recall.recall("Which album reaction did I watch on YouTube?", FakeLlama(), embed_text, tz=fx.TZ, now=fx.NOW))
    assert 'Watched on YouTube: "First Listen: Juno Hart - Paper Moons (Full Album Reaction)"' in content[-1]["answer"]
