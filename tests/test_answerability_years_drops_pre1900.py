"""Hidden audit64 tests: answerability._years drops pre-1900 years.

Target: atomzero/answerability.py::_years(). DATE_RE accepts years 1000-2099,
but _years filters with (19|20)\\d{2}, dropping historical years such as 1066
and 1776. Year features (novel_date, type_answer, year_alignment) must include
all DATE_RE years; existing 19xx/20xx and non-date behavior stays unchanged.

CPU-only, deterministic, self-contained.
"""
from __future__ import annotations

from atomzero.answerability import _dates, _years, extract_features


# ---------------------------------------------------------------- defects

def test_defect_years_keeps_1066():
    assert _dates("in 1066") == {"1066"}
    assert _years(_dates("in 1066")) == {"1066"}


def test_defect_years_keeps_1776():
    assert _dates("in 1776") == {"1776"}
    assert _years(_dates("in 1776")) == {"1776"}


def test_defect_years_keeps_year_inside_full_date():
    dates = _dates("January 5, 1776")
    assert _years(dates) == {"1776"}


def test_defect_years_keeps_1492_in_direct_values():
    assert _years({"in 1492", "1990", "May 5, 2099"}) == {
        "1492", "1990", "2099"}


def test_defect_extract_features_historical_date_is_novel():
    features = extract_features(
        "When did it happen?",
        [{"chunk": "It happened in 1776.", "rerank_score": 0.9}])
    assert features["novel_date"] == 1.0
    assert features["type_answer"] == 1.0


def test_defect_extract_features_historical_year_alignment():
    features = extract_features(
        "When did it happen in 1776?",
        [{"chunk": "It happened in 1776.", "rerank_score": 0.9}])
    assert features["year_alignment"] == 1.0


# ---------------------------------------------------------------- controls

def test_control_existing_1900s_years_unchanged():
    assert _years(_dates("in 1990")) == {"1990"}
    assert _years({"in 1990"}) == {"1990"}


def test_control_2000s_year_unchanged():
    assert _years(_dates("May 5, 2099")) == {"2099"}
    assert _years({"2099"}) == {"2099"}


def test_control_out_of_date_range_years_ignored():
    assert _years(_dates("in 2100")) == set()
    assert _years({"999", "2100"}) == set()
    assert _years(set()) == set()


def test_control_non_year_text_returns_empty():
    assert _years({"no year here", ""}) == set()


def test_control_existing_1990_features_unchanged():
    features = extract_features(
        "When did it happen in 1990?",
        [{"chunk": "It happened on January 5, 1990.", "rerank_score": 0.9}])
    assert features["novel_date"] == 0.0
    assert features["year_alignment"] == 1.0
