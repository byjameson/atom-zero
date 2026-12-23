"""Hidden audit62 tests 4/4: KnowledgeGapStore._load oversized-int JSON ValueError.

Target: atomzero/knowledge_gaps.py::KnowledgeGapStore._load() (constructor and
reload path). The index file is parsed with json.loads inside except (OSError,
UnicodeDecodeError, json.JSONDecodeError). A JSON integer literal over
Python's digit limit raises a plain ValueError (not JSONDecodeError), escaping
raw out of the constructor/reload instead of KnowledgeGapError('cannot read
knowledge gaps: ...'). Oversized-int indexes must raise the contextual
KnowledgeGapError; valid files, missing-file defaults and schema checks stay
unchanged.

CPU-only, deterministic, self-contained.
"""
from __future__ import annotations

import json

import pytest

from atomzero.knowledge_gaps import KnowledgeGapError, KnowledgeGapStore


HUGE = "9" * 5000


def _write(tmp_path, text, name="gaps.json"):
    path = tmp_path / name
    if isinstance(text, bytes):
        path.write_bytes(text)
    else:
        path.write_text(text, encoding="utf-8")
    return path


def _valid_payload():
    return [
        {"id": "g0001", "query": "first question", "status": "pending",
         "count": 1},
        {"id": "g0002", "query": "second question", "status": "known",
         "count": 2},
    ]


# ---------------------------------------------------------------- defects

def test_defect_constructor_huge_positive_int_is_knowledge_gap_error(tmp_path):
    path = _write(tmp_path, '[{"id": "g0001", "query": "q", "count": '
                   + HUGE + "}]")
    with pytest.raises(KnowledgeGapError,
                       match="cannot read knowledge gaps"):
        KnowledgeGapStore(path)


def test_defect_constructor_huge_negative_int_is_knowledge_gap_error(tmp_path):
    path = _write(tmp_path, '[{"id": "g0001", "query": "q", "count": -'
                   + HUGE + "}]")
    with pytest.raises(KnowledgeGapError,
                       match="cannot read knowledge gaps"):
        KnowledgeGapStore(path)


def test_defect_constructor_nested_huge_int_is_knowledge_gap_error(tmp_path):
    path = _write(tmp_path, '[{"id": "g0001", "query": "q", '
                   '"extra": {"n": ' + HUGE + "}}]")
    with pytest.raises(KnowledgeGapError,
                       match="cannot read knowledge gaps"):
        KnowledgeGapStore(path)


def test_defect_direct_load_huge_int_is_knowledge_gap_error(tmp_path):
    path = _write(tmp_path, '[{"id": "g0001", "query": "q", "n": ' + HUGE + "}]")
    store = KnowledgeGapStore(tmp_path / "empty.json")
    store.path = path
    with pytest.raises(KnowledgeGapError,
                       match="cannot read knowledge gaps"):
        store._load()


def test_defect_error_context_present_for_huge_int(tmp_path):
    path = _write(tmp_path, '[{"id": "g0001", "n": ' + HUGE + "}]")
    with pytest.raises(KnowledgeGapError) as excinfo:
        KnowledgeGapStore(path)
    assert "cannot read knowledge gaps" in str(excinfo.value)


# ---------------------------------------------------------------- controls

def test_control_valid_file_loads_entries(tmp_path):
    path = _write(tmp_path, json.dumps(_valid_payload()))
    store = KnowledgeGapStore(path)
    assert [item["id"] for item in store.list()] == ["g0001", "g0002"]
    assert store.stats()["total"] == 2


def test_control_missing_file_returns_empty_store(tmp_path):
    store = KnowledgeGapStore(tmp_path / "missing.json")
    assert store.list() == []
    assert store.stats()["total"] == 0


def test_control_invalid_json_syntax_raises_knowledge_gap_error(tmp_path):
    path = _write(tmp_path, "[{not json")
    with pytest.raises(KnowledgeGapError,
                       match="cannot read knowledge gaps"):
        KnowledgeGapStore(path)


def test_control_invalid_utf8_raises_knowledge_gap_error(tmp_path):
    path = _write(tmp_path, b'[{"id": "g0001", "query": "\xff"}]')
    with pytest.raises(KnowledgeGapError,
                       match="cannot read knowledge gaps"):
        KnowledgeGapStore(path)


def test_control_schema_errors_unchanged(tmp_path):
    path = _write(tmp_path, json.dumps({"not": "a list"}))
    with pytest.raises(KnowledgeGapError, match="must be a JSON list"):
        KnowledgeGapStore(path)
    path = _write(tmp_path, json.dumps(["string item"]),
                  name="bad_items.json")
    with pytest.raises(KnowledgeGapError,
                       match="entries must be JSON objects"):
        KnowledgeGapStore(path)


def test_control_add_after_valid_load_works(tmp_path):
    path = _write(tmp_path, json.dumps(_valid_payload()))
    store = KnowledgeGapStore(path)
    added = store.add("third question")
    assert added["id"] == "g0003"
    assert len(KnowledgeGapStore(path).list()) == 3
