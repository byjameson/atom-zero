"""Hidden audit84 tests: doc_memory.DocMemory.add_blocks_result non-finite page.

Target: atomzero/doc_memory.py::DocMemory.add_blocks_result. `int(page)` only
catches (TypeError, ValueError), so non-finite page values (float inf/-inf,
Decimal Infinity) raise OverflowError and abort the ingestion transaction
instead of treating the page as None. Non-finite pages normalize to None;
valid/invalid/nan/overflow controls stay unchanged.
"""
from __future__ import annotations

from decimal import Decimal

import pytest

from atomzero.doc_memory import DocMemory


def _mem(tmp_path):
    return DocMemory(tmp_path / "docs.db")


def _rows(mem, source):
    return [row for row in mem.chunks() if row["source"] == source]


# ---------------------------------------------------------------- defects

def test_defect_positive_inf_page_normalized_to_none(tmp_path):
    mem = _mem(tmp_path)
    try:
        report = mem.add_blocks_result(
            "inf.txt", [{"text": "alpha line", "page": float("inf"),
                         "section": "S"}], title="T")
        assert report["chunks"] == 1
        rows = _rows(mem, "inf.txt")
        assert len(rows) == 1
        assert rows[0]["chunk"] == "alpha line"
        assert rows[0]["page"] is None
        assert rows[0]["section"] == "S"
    finally:
        mem.close()


def test_defect_negative_inf_page_normalized_to_none(tmp_path):
    mem = _mem(tmp_path)
    try:
        report = mem.add_blocks_result(
            "neginf.txt", [{"text": "beta line", "page": float("-inf")}],
            title="T")
        assert report["chunks"] == 1
        rows = _rows(mem, "neginf.txt")
        assert len(rows) == 1 and rows[0]["page"] is None
    finally:
        mem.close()


def test_defect_decimal_infinity_page_normalized_to_none(tmp_path):
    mem = _mem(tmp_path)
    try:
        report = mem.add_blocks_result(
            "dec.txt", [{"text": "gamma line", "page": Decimal("Infinity")}],
            title="T")
        assert report["chunks"] == 1
        assert _rows(mem, "dec.txt")[0]["page"] is None
    finally:
        mem.close()


def test_defect_add_blocks_with_inf_returns_count(tmp_path):
    mem = _mem(tmp_path)
    try:
        assert mem.add_blocks(
            "a.txt", [{"text": "one line", "page": float("inf")}]) == 1
        assert _rows(mem, "a.txt")[0]["page"] is None
    finally:
        mem.close()


def test_defect_replace_with_inf_replaces_old_source(tmp_path):
    mem = _mem(tmp_path)
    try:
        mem.add_text("s.txt", "old content")
        report = mem.add_blocks_result(
            "s.txt", [{"text": "new content", "page": float("-inf")}],
            replace=True)
        assert report["chunks"] == 1
        chunks = [row["chunk"] for row in _rows(mem, "s.txt")]
        assert chunks == ["new content"]
        assert _rows(mem, "s.txt")[0]["page"] is None
    finally:
        mem.close()


def test_defect_inf_page_does_not_block_search_or_meta(tmp_path):
    mem = _mem(tmp_path)
    try:
        mem.add_blocks_result(
            "manual.txt",
            [{"text": "The launch code is L-7781.", "page": float("inf"),
              "section": "Launch"}], title="Manual")
        hits = mem.search("launch code")
        assert hits and hits[0]["source"] == "manual.txt"
        assert hits[0]["page"] is None
        assert hits[0]["section"] == "Launch"
    finally:
        mem.close()


# ---------------------------------------------------------------- controls

def test_nan_page_still_none(tmp_path):
    mem = _mem(tmp_path)
    try:
        mem.add_blocks_result(
            "nan.txt", [{"text": "nan line", "page": float("nan")}])
        assert _rows(mem, "nan.txt")[0]["page"] is None
    finally:
        mem.close()


def test_invalid_page_strings_and_objects_still_none(tmp_path):
    mem = _mem(tmp_path)
    try:
        mem.add_blocks_result(
            "bad.txt",
            [{"text": "bad one", "page": "bad"},
             {"text": "bad two", "page": object()}],
            title="T")
        pages = [row["page"] for row in _rows(mem, "bad.txt")]
        assert pages == [None, None]
    finally:
        mem.close()


def test_valid_int_and_numeric_string_pages_preserved(tmp_path):
    mem = _mem(tmp_path)
    try:
        mem.add_blocks_result(
            "good.txt",
            [{"text": "p1", "page": 3},
             {"text": "p2", "page": "2"},
             {"text": "p3", "page": 0}],
            title="T")
        pages = [row["page"] for row in _rows(mem, "good.txt")]
        assert pages == [3, 2, 0]
    finally:
        mem.close()


def test_missing_page_key_still_none(tmp_path):
    mem = _mem(tmp_path)
    try:
        mem.add_blocks_result("nopage.txt", [{"text": "no page"}])
        assert _rows(mem, "nopage.txt")[0]["page"] is None
    finally:
        mem.close()


def test_report_shape_unchanged(tmp_path):
    mem = _mem(tmp_path)
    try:
        report = mem.add_blocks_result(
            "shape.txt", [{"text": "shape text", "page": 1}], title="Shape")
        assert set(report) == {
            "source", "title", "chunks", "skipped", "content_sha256"}
        assert report["source"] == "shape.txt"
        assert report["title"] == "Shape"
        assert report["chunks"] == 1
        assert report["skipped"] is False
        assert len(report["content_sha256"]) == 64
    finally:
        mem.close()


def test_huge_int_page_still_raises_overflow_and_rolls_back(tmp_path):
    mem = _mem(tmp_path)
    try:
        mem.add_text("s.txt", "old content")
        with pytest.raises(OverflowError):
            mem.add_blocks("s.txt", [{"text": "new content", "page": 10**30}])
        assert mem.con.in_transaction is False
        assert [row["chunk"] for row in _rows(mem, "s.txt")] == ["old content"]
    finally:
        mem.close()
