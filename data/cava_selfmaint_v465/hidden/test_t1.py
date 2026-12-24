"""Hidden audit76 tests: DocMemory.chunks non-finite limit overflow.

Target: atomzero/doc_memory.py::DocMemory.chunks(). `int(limit)` is guarded
only by (TypeError, ValueError); inf/-inf raise OverflowError escaping instead
of falling back to limit=500 like invalid strings/None/nan. Non-finite limits
must return the chunks list (fallback 500); nan/bad strings, clamping to
1..5000, default limit, ordering and chunk entry shape stay unchanged.
CPU-only deterministic.
"""
from __future__ import annotations

import pytest

from atomzero.doc_memory import DocMemory


def _memory():
    mem = DocMemory(":memory:")
    mem.add_text("a.txt", "alpha one")
    mem.add_text("b.txt", "beta two")
    mem.add_text("c.txt", "gamma three")
    return mem


# ---------------------------------------------------------------- defects

def test_defect_chunks_limit_positive_inf_returns_list():
    mem = _memory()
    try:
        rows = mem.chunks(limit=float("inf"))
        assert [row["source"] for row in rows] == ["a.txt", "b.txt", "c.txt"]
    finally:
        mem.close()


def test_defect_chunks_limit_negative_inf_returns_list():
    mem = _memory()
    try:
        rows = mem.chunks(limit=float("-inf"))
        assert len(rows) == 3
    finally:
        mem.close()


def test_defect_chunks_nonfinite_never_raises_overflow():
    mem = _memory()
    try:
        for limit in (float("inf"), float("-inf")):
            try:
                rows = mem.chunks(limit=limit)
            except OverflowError:
                pytest.fail(f"OverflowError leaked for limit={limit}")
            assert isinstance(rows, list)
            assert len(rows) == 3
    finally:
        mem.close()


def test_defect_chunks_nonfinite_fallback_matches_default():
    mem = _memory()
    try:
        assert mem.chunks(limit=float("inf")) == mem.chunks()
        assert mem.chunks(limit=float("-inf")) == mem.chunks()
    finally:
        mem.close()


# ---------------------------------------------------------------- controls

def test_control_chunks_limit_clamped_and_truncates():
    mem = _memory()
    try:
        assert [row["source"] for row in mem.chunks(limit=0)] == ["a.txt"]
        assert [row["source"] for row in mem.chunks(limit=2)] == [
            "a.txt", "b.txt"]
        assert len(mem.chunks(limit=10000)) == 3
    finally:
        mem.close()


def test_control_bad_strings_none_nan_fallback_unchanged():
    mem = _memory()
    try:
        for bad in ("bad", None, float("nan"), object()):
            assert len(mem.chunks(limit=bad)) == 3
        assert mem.chunks(limit="bad") == mem.chunks()
    finally:
        mem.close()


def test_control_chunk_entry_shape_unchanged():
    mem = _memory()
    try:
        row = mem.chunks(limit=1)[0]
        assert set(row) == {
            "chunk", "source", "title", "page", "section", "kind",
            "verified"}
        assert row["source"] == "a.txt"
        assert row["title"] == "a"
        assert row["page"] is None
        assert row["section"] == ""
        assert row["kind"] == "document"
        assert row["verified"] is True
    finally:
        mem.close()


def test_control_empty_memory_unchanged():
    mem = DocMemory(":memory:")
    try:
        assert mem.chunks() == []
        assert mem.chunks(limit=float("nan")) == []
        assert mem.chunks(limit=0) == []
    finally:
        mem.close()


def test_control_add_blocks_provenance_preserved():
    mem = DocMemory(":memory:")
    try:
        mem.add_blocks("doc.pdf", [
            {"text": "hello world", "page": 2, "section": "Intro"}])
        row = mem.chunks(limit=5)[0]
        assert row["source"] == "doc.pdf"
        assert row["page"] == 2
        assert row["section"] == "Intro"
    finally:
        mem.close()


def test_control_integral_float_and_numeric_string_limits():
    mem = _memory()
    try:
        assert len(mem.chunks(limit=2.0)) == 2
        assert len(mem.chunks(limit="2")) == 2
        assert len(mem.chunks(limit=10 ** 9)) == 3
    finally:
        mem.close()
