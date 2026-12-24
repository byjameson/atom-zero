"""Hidden audit74 tests: DocMemory.source_evidence non-finite limit/page.

Target: atomzero/doc_memory.py::DocMemory.source_evidence(). limit/page go
through int(...) guarded only by (TypeError, ValueError); non-finite floats
(inf/-inf) raise OverflowError, escaping source_evidence instead of the
documented ValueError('limit/page must be an integer'). Non-finite limit/page
must raise the documented ValueError; nan/bad types/bounds, valid queries,
integral float coercion, clamping and source validation stay unchanged.
CPU-only deterministic.
"""
from __future__ import annotations

import pytest

from atomzero.doc_memory import DocMemory, SourceNotFound


def _evidence_memory():
    mem = DocMemory(":memory:")
    mem.add_blocks("manual.pdf", [
        {"text": "The launch sequence starts here.", "page": 7,
         "section": "Launch"},
        {"text": "The appendix lists every spare part.", "page": 8,
         "section": "Body"},
    ])
    return mem


# ---------------------------------------------------------------- defects

def test_defect_limit_positive_inf_raises_value_error():
    mem = _evidence_memory()
    try:
        with pytest.raises(ValueError, match="limit must be an integer"):
            mem.source_evidence("manual.pdf", limit=float("inf"))
    finally:
        mem.close()


def test_defect_limit_negative_inf_raises_value_error():
    mem = _evidence_memory()
    try:
        with pytest.raises(ValueError, match="limit must be an integer"):
            mem.source_evidence("manual.pdf", limit=float("-inf"))
    finally:
        mem.close()


def test_defect_page_positive_inf_raises_value_error():
    mem = _evidence_memory()
    try:
        with pytest.raises(ValueError, match="page must be an integer"):
            mem.source_evidence("manual.pdf", page=float("inf"))
    finally:
        mem.close()


def test_defect_page_negative_inf_raises_value_error():
    mem = _evidence_memory()
    try:
        with pytest.raises(ValueError, match="page must be an integer"):
            mem.source_evidence("manual.pdf", page=float("-inf"))
    finally:
        mem.close()


def test_defect_nonfinite_limit_page_never_raise_overflow_error():
    mem = _evidence_memory()
    try:
        for kwargs in ({"limit": float("inf")}, {"limit": float("-inf")},
                       {"page": float("inf")}, {"page": float("-inf")}):
            try:
                mem.source_evidence("manual.pdf", **kwargs)
            except ValueError:
                pass
            except OverflowError:
                pytest.fail(f"OverflowError leaked for {kwargs}")
    finally:
        mem.close()


# ---------------------------------------------------------------- controls

def test_control_nan_limit_page_still_value_error():
    mem = _evidence_memory()
    try:
        with pytest.raises(ValueError, match="limit must be an integer"):
            mem.source_evidence("manual.pdf", limit=float("nan"))
        with pytest.raises(ValueError, match="page must be an integer"):
            mem.source_evidence("manual.pdf", page=float("nan"))
    finally:
        mem.close()


def test_control_bad_strings_and_types_unchanged():
    mem = _evidence_memory()
    try:
        with pytest.raises(ValueError, match="limit must be an integer"):
            mem.source_evidence("manual.pdf", limit=None)
        for bad in ("bad", object()):
            with pytest.raises(ValueError, match="limit must be an integer"):
                mem.source_evidence("manual.pdf", limit=bad)
            with pytest.raises(ValueError, match="page must be an integer"):
                mem.source_evidence("manual.pdf", page=bad)
        # page=None means "any page" and stays accepted.
        assert mem.source_evidence("manual.pdf", page=None)["returned"] == 2
    finally:
        mem.close()


def test_control_page_bounds_and_absent_page_unchanged():
    mem = _evidence_memory()
    try:
        with pytest.raises(ValueError, match="page must be >= 1"):
            mem.source_evidence("manual.pdf", page=0)
        with pytest.raises(ValueError, match="page must be >= 1"):
            mem.source_evidence("manual.pdf", page=-3)
        result = mem.source_evidence("manual.pdf")
        assert result["source"] == "manual.pdf"
        assert result["page"] is None
        assert result["returned"] == 2
        assert [row["page"] for row in result["data"]] == [7, 8]
        assert [row["section"] for row in result["data"]] == ["Launch", "Body"]
    finally:
        mem.close()


def test_control_integral_float_limit_and_page_accepted():
    mem = _evidence_memory()
    try:
        result = mem.source_evidence("manual.pdf", limit=10.0)
        assert result["returned"] == 2
        page = mem.source_evidence("manual.pdf", page=7.0)
        assert page["page"] == 7
        assert page["returned"] == 1
        assert page["data"][0]["page"] == 7
        section = mem.source_evidence("manual.pdf", page=7, section="Launch")
        assert section["returned"] == 1
        assert section["section"] == "Launch"
    finally:
        mem.close()


def test_control_limit_clamped_range_unchanged():
    mem = _evidence_memory()
    try:
        assert mem.source_evidence("manual.pdf", limit=0)["returned"] == 1
        assert mem.source_evidence("manual.pdf", limit=1)["returned"] == 1
        assert mem.source_evidence("manual.pdf", limit=1000)["returned"] == 2
    finally:
        mem.close()


def test_control_source_validation_and_missing_unchanged():
    mem = _evidence_memory()
    try:
        with pytest.raises(ValueError, match="source is required"):
            mem.source_evidence("")
        with pytest.raises(ValueError, match="source is too long"):
            mem.source_evidence("x" * 513)
        with pytest.raises(ValueError, match="control characters"):
            mem.source_evidence("bad\x01name")
        with pytest.raises(SourceNotFound):
            mem.source_evidence("missing.pdf")
    finally:
        mem.close()
