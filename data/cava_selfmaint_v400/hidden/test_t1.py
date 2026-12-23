"""Hidden audit60 tests 1/4: research_queue._page_row chunk count normalization.

Target: atomzero/research_queue.py::_page_row() and its use in
ResearchQueue.run_approved(). A fetcher page's `chunks` is coerced with
int() inside try/except (TypeError, ValueError) only: non-finite numbers
(Python inf / JSON 1e400) raise OverflowError, bools become 1, negative
counts are stored as negative, and run_approved() aborts with a raw
OverflowError leaving the item `running`. _page_row must normalize `chunks`
to a non-negative integer count: non-finite, non-numeric and bool values count
as 0, negative counts clamp to 0, while valid counts and page text stay
unchanged.

CPU-only, deterministic, self-contained.
"""
from __future__ import annotations

import json

import pytest

from atomzero.research_queue import ResearchQueue, _page_row


def _queue(tmp_path):
    queue = ResearchQueue(tmp_path / "queue.json")
    item = queue.add("topic")
    queue.approve(item["id"])
    return queue, item["id"]


def _page_fetcher(page):
    def fetcher(docs, topic, lang, pages):
        return [dict({"source": "https://example.com/a", "title": "T",
                      "preview": "preview"}, **page)]
    return fetcher


# ---------------------------------------------------------------- defects

def test_defect_nonfinite_chunks_in_page_row(tmp_path):
    for bad in (float("inf"), float("-inf"), float("nan")):
        row = _page_row({"source": "https://example.com/a", "title": "T",
                         "chunks": bad, "preview": "p"})
        assert row["chunks"] == 0
        assert row["source"] == "https://example.com/a"
        assert row["title"] == "T"
        assert row["preview"] == "p"


def test_defect_json_1e400_chunks_in_page_row(tmp_path):
    page = json.loads(
        '{"source": "s", "title": "t", "chunks": 1e400, "preview": "p"}')
    assert page["chunks"] == float("inf")
    row = _page_row(page)
    assert row["chunks"] == 0
    assert row["source"] == "s"


def test_defect_bool_chunks_normalized_to_zero(tmp_path):
    assert _page_row({"chunks": True})["chunks"] == 0
    assert _page_row({"chunks": False})["chunks"] == 0


def test_defect_negative_chunks_normalized_to_zero(tmp_path):
    for bad in (-1, -5, -2.9, "-5"):
        row = _page_row({"chunks": bad})
        assert row["chunks"] == 0


def test_defect_nonfinite_chunks_with_long_preview(tmp_path):
    row = _page_row({"chunks": float("inf"), "preview": "x" * 300})
    assert row["chunks"] == 0
    assert len(row["preview"]) == 200


def test_defect_run_approved_nonfinite_fetcher_chunks(tmp_path):
    queue, item_id = _queue(tmp_path)
    rows = queue.run_approved(
        object(), fetcher=_page_fetcher({"chunks": float("inf")}))
    assert len(rows) == 1
    assert rows[0]["id"] == item_id
    assert rows[0]["status"] == "done"
    assert rows[0]["sources"][0]["chunks"] == 0
    assert rows[0]["sources"][0]["source"] == "https://example.com/a"
    reloaded = ResearchQueue(tmp_path / "queue.json").list()[0]
    assert reloaded["status"] == "done"
    assert reloaded["sources"][0]["chunks"] == 0


def test_defect_run_approved_negative_fetcher_chunks(tmp_path):
    queue, _ = _queue(tmp_path)
    rows = queue.run_approved(
        object(), fetcher=_page_fetcher({"chunks": -3}))
    assert rows[0]["status"] == "done"
    assert rows[0]["sources"][0]["chunks"] == 0


def test_defect_run_approved_bool_fetcher_chunks(tmp_path):
    queue, _ = _queue(tmp_path)
    rows = queue.run_approved(
        object(), fetcher=_page_fetcher({"chunks": True}))
    assert rows[0]["status"] == "done"
    assert rows[0]["sources"][0]["chunks"] == 0


def test_defect_run_approved_json_1e400_source_chunks(tmp_path):
    queue, item_id = _queue(tmp_path)
    page = json.loads(
        '{"source": "https://example.com/b", "title": "B", '
        '"chunks": 1e400, "preview": "p"}')
    rows = queue.run_approved(
        object(), fetcher=lambda docs, topic, lang, pages: [page])
    assert rows[0]["id"] == item_id
    assert rows[0]["status"] == "done"
    assert rows[0]["sources"][0]["chunks"] == 0


# ---------------------------------------------------------------- controls

def test_control_valid_chunks_preserved():
    assert _page_row({"chunks": 5})["chunks"] == 5
    assert _page_row({"chunks": 7.0})["chunks"] == 7
    assert _page_row({"chunks": "12"})["chunks"] == 12
    assert _page_row({"chunks": 10 ** 6})["chunks"] == 10 ** 6


def test_control_non_numeric_chunks_normalize_to_zero():
    for bad in ("abc", None, [], {}, "", "nan"):
        assert _page_row({"chunks": bad})["chunks"] == 0


def test_control_non_mapping_page_uses_defaults():
    for bad in (None, [], "page", 5):
        row = _page_row(bad)
        assert row == {"source": "", "title": "", "chunks": 0,
                       "preview": ""}


def test_control_preview_truncation_and_text_casting_preserved():
    row = _page_row({"source": 12, "title": None, "chunks": 2,
                     "preview": "y" * 500})
    assert row["source"] == "12"
    assert row["title"] == "None"
    assert row["chunks"] == 2
    assert len(row["preview"]) == 200


def test_control_run_approved_normal_page(tmp_path):
    queue, item_id = _queue(tmp_path)
    rows = queue.run_approved(
        object(), fetcher=_page_fetcher({"chunks": 3, "preview": "short"}))
    assert rows[0]["id"] == item_id
    assert rows[0]["status"] == "done"
    assert rows[0]["sources"] == [{
        "source": "https://example.com/a", "title": "T",
        "chunks": 3, "preview": "short"}]


def test_control_run_approved_empty_pages_marks_error(tmp_path):
    queue, _ = _queue(tmp_path)
    rows = queue.run_approved(
        object(), fetcher=lambda docs, topic, lang, pages: [])
    assert rows[0]["status"] == "error"
    assert rows[0]["error"] == "no source pages found"
    assert rows[0]["sources"] == []
