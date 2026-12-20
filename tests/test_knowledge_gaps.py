import pytest

from atomzero.knowledge_gaps import (
    GapNotFound, KnowledgeGapError, KnowledgeGapStore)


def test_gap_store_dedupes_and_tracks_status(tmp_path):
    store = KnowledgeGapStore(tmp_path / "gaps.json")
    first = store.add("What is the launch code?", session_id="s1")
    second = store.add("  what is the launch code?  ", session_id="s2")
    assert first["id"] == second["id"]
    assert second["count"] == 2
    assert store.stats() == {"total": 1, "pending": 1}
    proposed = store.mark_proposed(first["id"], "r0001")
    assert proposed["status"] == "proposed"
    assert proposed["research_id"] == "r0001"
    assert store.stats() == {"total": 1, "proposed": 1}
    with pytest.raises(KnowledgeGapError):
        store.mark_proposed(first["id"], "r0002")
    dismissed = store.dismiss(first["id"])
    assert dismissed["status"] == "dismissed"
    assert store.stats() == {"total": 1, "dismissed": 1}


def test_gap_store_marks_known_and_learned(tmp_path):
    store = KnowledgeGapStore(tmp_path / "gaps.json")
    known = store.add("What is the launch code?")
    learned = store.add("What is the capital of France?")
    resolved = store.mark_known(known["id"], "launch.txt")
    assert resolved["status"] == "known"
    assert resolved["source"] == "launch.txt"
    assert resolved["resolved_at"]
    taught = store.mark_learned(
        learned["id"], "teacher://ollama/abc", "ollama", "llama3.2:3b")
    assert taught["status"] == "learned"
    assert taught["teacher_source"] == "teacher://ollama/abc"
    assert taught["teacher"] == "ollama"
    assert taught["model"] == "llama3.2:3b"
    assert store.stats() == {"total": 2, "known": 1, "learned": 1}
    with pytest.raises(KnowledgeGapError):
        store.mark_known(known["id"], "launch.txt")


def test_gap_store_validates_input_and_missing_ids(tmp_path):
    store = KnowledgeGapStore(tmp_path / "gaps.json")
    with pytest.raises(KnowledgeGapError):
        store.add("")
    with pytest.raises(KnowledgeGapError):
        store.add("x" * 501)
    with pytest.raises(GapNotFound):
        store.get("g9999")
    with pytest.raises(GapNotFound):
        store.dismiss("g9999")


def test_malformed_entries_are_rejected_not_dropped(tmp_path):
    import json

    import pytest

    from atomzero.knowledge_gaps import KnowledgeGapError, KnowledgeGapStore

    path = tmp_path / "gaps.json"
    path.write_text(json.dumps([
        {"id": "g0001", "query": "a", "status": "pending"},
        "corrupt"]), encoding="utf-8")
    with pytest.raises(KnowledgeGapError):
        KnowledgeGapStore(path)
    assert len(json.loads(path.read_text(encoding="utf-8"))) == 2


def test_a_non_utf8_store_is_a_clean_error(tmp_path):
    import pytest

    from atomzero.knowledge_gaps import KnowledgeGapError, KnowledgeGapStore

    path = tmp_path / "gaps.json"
    path.write_bytes(b"\xff\xfe\x00garbage")
    with pytest.raises(KnowledgeGapError):
        KnowledgeGapStore(path)


def test_mark_proposed_requires_a_research_id(tmp_path):
    import pytest

    from atomzero.knowledge_gaps import KnowledgeGapError, KnowledgeGapStore

    store = KnowledgeGapStore(tmp_path / "gaps.json")
    gap = store.add("unanswered question")
    for value in ("", "   "):
        with pytest.raises(KnowledgeGapError):
            store.mark_proposed(gap["id"], value)
    assert store.get(gap["id"])["status"] == "pending"
    assert store.mark_proposed(gap["id"], "r0001")["research_id"] == "r0001"


def test_a_non_integer_count_is_treated_as_one(tmp_path):
    import json

    from atomzero.knowledge_gaps import KnowledgeGapStore

    path = tmp_path / "gaps.json"
    path.write_text(json.dumps([{"id": "g0001", "query": "hello",
                                 "status": "pending", "count": None}]),
                    encoding="utf-8")
    assert KnowledgeGapStore(path).add("hello")["count"] == 2


"""Hidden tests for knowledge_gaps._clean_query non-string validation."""

import pytest

from atomzero.knowledge_gaps import (
    KnowledgeGapError, KnowledgeGapStore, _clean_query)


@pytest.mark.parametrize(
    "bad", [123, 3.5, True, ["what is x"], {"query": "x"}, ("what", "x")])
def test_add_rejects_non_string_query(tmp_path, bad):
    store = KnowledgeGapStore(tmp_path / "v211_gaps.json")
    with pytest.raises(KnowledgeGapError):
        store.add(bad)
    assert store.list() == []


@pytest.mark.parametrize("bad", [123, True, ["what is x"], {"query": "x"}])
def test_clean_query_rejects_non_string_values(bad):
    with pytest.raises(KnowledgeGapError):
        _clean_query(bad)


def test_control_clean_query_normalizes_valid_strings():
    assert _clean_query("  What   is\tX?  ") == "What is X?"
    assert _clean_query("hello\nworld") == "hello world"


def test_control_valid_add_dedupes_normalized_queries(tmp_path):
    store = KnowledgeGapStore(tmp_path / "v211_gaps_valid.json")
    first = store.add("  What is   the launch code? ", session_id="s1")
    second = store.add("what is the launch code?", session_id="s2")
    assert first["id"] == second["id"]
    assert second["count"] == 2
    assert store.list()[0]["query"] == "What is the launch code?"


def test_control_empty_and_missing_queries_rejected(tmp_path):
    store = KnowledgeGapStore(tmp_path / "v211_gaps_empty.json")
    for bad in ("", "   ", None):
        with pytest.raises(KnowledgeGapError):
            store.add(bad)


def test_control_length_and_nul_validation_unchanged():
    with pytest.raises(KnowledgeGapError):
        _clean_query("x" * 501)
    with pytest.raises(KnowledgeGapError):
        _clean_query("bad\x00query")
