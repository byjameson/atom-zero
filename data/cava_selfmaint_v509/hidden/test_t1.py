"""Hidden audit87 tests: contradictions.compare_sources nonfinite max_claims."""
from __future__ import annotations

from decimal import Decimal

from atomzero.contradictions import compare_sources
from atomzero.doc_memory import DocMemory


def _docs(tmp_path):
    docs = DocMemory(tmp_path / "docs.db")
    docs.add_text("alpha.txt", "The warranty period is 24 months.")
    docs.add_text("beta.txt", "The warranty period is 36 months.")
    return docs


def _run(tmp_path, value, against: str = "beta.txt"):
    docs = _docs(tmp_path)
    try:
        return compare_sources(docs, "alpha.txt", against, max_claims=value)
    finally:
        docs.close()


def test_compare_sources_inf_max_claims_returns_report(tmp_path):
    result = _run(tmp_path, float("inf"))
    assert isinstance(result, dict)
    assert "summary" in result


def test_compare_sources_negative_inf_max_claims_returns_report(tmp_path):
    result = _run(tmp_path, float("-inf"))
    assert isinstance(result, dict)
    assert "summary" in result


def test_compare_sources_overflow_literal_returns_report(tmp_path):
    result = _run(tmp_path, 1e309)
    assert isinstance(result, dict)
    assert "summary" in result


def test_compare_sources_decimal_pos_inf_returns_report(tmp_path):
    result = _run(tmp_path, Decimal("Infinity"))
    assert isinstance(result, dict)
    assert "summary" in result


def test_compare_sources_decimal_neg_inf_returns_report(tmp_path):
    result = _run(tmp_path, Decimal("-Infinity"))
    assert isinstance(result, dict)
    assert "summary" in result


def test_compare_sources_nan_max_claims_falls_back(tmp_path):
    result = _run(tmp_path, float("nan"))
    assert isinstance(result, dict)
    assert result["summary"]["conflict_count"] >= 1


def test_compare_sources_none_max_claims_falls_back(tmp_path):
    result = _run(tmp_path, None)
    assert isinstance(result, dict)
    assert "summary" in result


def test_compare_sources_numeric_string_max_claims_works(tmp_path):
    result = _run(tmp_path, "50")
    assert isinstance(result, dict)
    assert result["summary"]["conflict_count"] >= 1


def test_compare_sources_object_max_claims_falls_back(tmp_path):
    result = _run(tmp_path, object())
    assert isinstance(result, dict)
    assert "summary" in result


def test_compare_sources_small_limit_clamps_to_twenty(tmp_path):
    small = _run(tmp_path, 5)
    default = _run(tmp_path, 200)
    assert small["summary"] == default["summary"]


def test_compare_sources_large_limit_clamps_to_thousand(tmp_path):
    result = _run(tmp_path, 10**9)
    assert isinstance(result, dict)
    assert result["summary"]["conflict_count"] >= 1


def test_compare_sources_all_sources_with_inf_limit(tmp_path):
    result = _run(tmp_path, float("inf"), against="")
    assert isinstance(result, dict)
    assert "summary" in result
