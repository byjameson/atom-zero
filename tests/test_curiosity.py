from atomzero.doc_memory import DocMemory
from atomzero.knowledge_gaps import KnowledgeGapStore
from atomzero.research_queue import ResearchQueue
from atomzero.curiosity import propose_from_gaps


def _docs(tmp_path):
    return DocMemory(tmp_path / "docs.db")


def test_curiosity_proposes_pending_gaps_only(tmp_path):
    gaps = KnowledgeGapStore(tmp_path / "gaps.json")
    queue = ResearchQueue(tmp_path / "queue.json")
    gaps.add("What is the capital of New Zealand?")
    gaps.add("What is the capital of New Zealand?")
    result = propose_from_gaps(gaps, queue, limit=3)
    assert len(result["proposed"]) == 1
    item = result["proposed"][0]["research"]
    assert item["status"] == "pending"
    assert item["kind"] == "curiosity"
    assert item["origin_id"].startswith("g")
    assert result["proposed"][0]["gap"]["status"] == "proposed"
    assert gaps.list()[0]["count"] == 2


def test_curiosity_requires_approval_before_teacher(tmp_path):
    docs = _docs(tmp_path)
    gaps = KnowledgeGapStore(tmp_path / "gaps.json")
    queue = ResearchQueue(tmp_path / "queue.json")
    gaps.add("What is the capital of New Zealand?")
    calls = []

    class Teacher:
        label = "fake"
        model = "fake-1"

        def ask(self, prompt, system="", max_tokens=512):
            calls.append(prompt)
            return "The capital of New Zealand is Wellington."

    def fetcher(memory, topic, lang, pages):
        source = "https://en.wikipedia.org/?curid=99"
        chunks = memory.add_text(
            source, "Wellington is the capital of New Zealand.",
            title="Wellington")
        return [{"source": source, "title": "Wellington", "chunks": chunks,
                 "preview": "Wellington is the capital of New Zealand.",
                 "context": "Wellington is the capital of New Zealand."}]

    proposed = propose_from_gaps(gaps, queue, limit=1)["proposed"][0]
    assert queue.run_approved(docs, fetcher=fetcher, teacher=Teacher()) == []
    assert calls == []
    queue.approve(proposed["research"]["id"])
    ran = queue.run_approved(docs, fetcher=fetcher, teacher=Teacher())
    assert ran[0]["status"] == "done"
    assert calls
    assert ran[0]["teacher"]["verified"] is False
    assert docs.search("Wellington")
    docs.close()


def test_curiosity_limit_and_deduped_queue(tmp_path):
    gaps = KnowledgeGapStore(tmp_path / "gaps.json")
    queue = ResearchQueue(tmp_path / "queue.json")
    for query in ("Question one?", "Question two?", "Question three?"):
        gaps.add(query)
    first = propose_from_gaps(gaps, queue, limit=2)
    assert len(first["proposed"]) == 2
    second = propose_from_gaps(gaps, queue, limit=2)
    assert len(second["proposed"]) == 1
    assert len(queue.list()) == 3
    assert all(item["kind"] == "curiosity" for item in queue.list())


class _Gaps:
    def __init__(self, items):
        self.items = items

    def list(self):
        return [dict(item) for item in self.items]

    def mark_proposed(self, gid, rid):
        return {"id": gid}


class _Queue:
    def add(self, *a, **k):
        return {"id": "r0001"}


def test_a_gap_without_a_query_is_ignored():
    from atomzero.curiosity import propose_from_gaps

    result = propose_from_gaps(
        _Gaps([{"id": "g1", "status": "pending", "count": 1}]), _Queue())
    assert result["proposed"] == []


def test_a_bad_count_is_treated_as_one():
    from atomzero.curiosity import propose_from_gaps

    result = propose_from_gaps(
        _Gaps([{"id": "g1", "query": "q?", "status": "pending",
                "count": None}]), _Queue())
    assert len(result["proposed"]) == 1


def test_invalid_pages_is_a_caller_error():
    import pytest

    from atomzero.curiosity import CuriosityError, propose_from_gaps

    gap = [{"id": "g1", "query": "q?", "status": "pending", "count": 1}]
    for pages in (0, 6):
        with pytest.raises(CuriosityError):
            propose_from_gaps(_Gaps(gap), _Queue(), pages=pages)


def test_a_failed_mark_releases_the_queue_item(tmp_path):
    from atomzero.curiosity import propose_from_gaps
    from atomzero.knowledge_gaps import KnowledgeGapError
    from atomzero.research_queue import ResearchQueue

    class Gaps:
        def __init__(self):
            self.fail = True

        def list(self):
            return [{"id": "g0001", "query": "What is X?",
                     "status": "pending", "count": 1}]

        def mark_proposed(self, gid, rid):
            if self.fail:
                raise KnowledgeGapError("cannot propose")
            return {"id": gid, "research_id": rid}

    queue = ResearchQueue(tmp_path / "queue.json")
    gaps = Gaps()
    propose_from_gaps(gaps, queue)
    assert [item["status"] for item in queue.list()] == ["rejected"]
    gaps.fail = False
    assert len(propose_from_gaps(gaps, queue)["proposed"]) == 1


def test_a_zero_limit_returns_nothing():
    from atomzero.curiosity import curiosity_items

    class Q:
        def list(self):
            return [{"id": "r1", "kind": "curiosity"}]

    assert curiosity_items(Q(), limit=0) == []
    assert curiosity_items(Q(), limit=-5) == []
    assert len(curiosity_items(Q(), limit=1)) == 1
