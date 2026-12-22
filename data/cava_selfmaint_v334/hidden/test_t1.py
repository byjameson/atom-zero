"""Hidden tests for contradictions._number_value leading-zero decimals.

Defect: _number_value treated any dot/comma followed by exactly three digits
as a thousands separator, even when the leading group was 0. Values such as
``0.125`` and ``0,125`` therefore became ``125``, ``0.500 kg`` became
500000 grams, and plain English decimals like ``1.234`` became 1234.
"""
from __future__ import annotations

from decimal import Decimal

from atomzero.contradictions import (
    _canonical_measure,
    _canonical_number,
    _number_value,
    _numbers_and_measures,
    compare_sources,
)


class _Docs:
    def __init__(self, rows):
        self.rows = rows

    def chunks(self, limit=5000):
        return self.rows[:limit]


def _pair_docs(left: str, right: str) -> _Docs:
    return _Docs([
        {"chunk": left, "source": "a.txt", "title": "A", "page": 1,
         "section": ""},
        {"chunk": right, "source": "b.txt", "title": "B", "page": 1,
         "section": ""},
    ])


def test_dot_decimal_with_three_fractional_digits_keeps_scale():
    assert _number_value("0.125") == Decimal("0.125")


def test_comma_decimal_with_three_fractional_digits_keeps_scale():
    assert _number_value("0,125") == Decimal("0.125")


def test_canonical_number_keeps_leading_zero_dot_decimal():
    assert _canonical_number("0.125", "") == "0.125"


def test_canonical_number_keeps_leading_zero_comma_decimal():
    assert _canonical_number("0,500", "") == "0.5"


def test_canonical_measure_percent_does_not_scale_by_1000():
    assert _canonical_measure("0.125", "", "percent") == "percent:0.125"


def test_canonical_measure_kilograms_does_not_scale_by_1000():
    assert _canonical_measure("0.500", "", "kg") == "mass:500"


def test_numbers_and_measures_keeps_fractional_kg_measure():
    _, measures = _numbers_and_measures("The dose is 0.500 kg.")
    assert measures == {"mass:500"}


def test_compare_sources_does_not_conflict_on_equivalent_fractional_rates():
    docs = _pair_docs("The rate is 0.125 percent.",
                      "The rate is 0.1250 percent.")
    result = compare_sources(docs, "a.txt", "b.txt")
    assert result["summary"]["conflict_count"] == 0
    assert result["conflicts"] == []


def test_compare_sources_does_not_conflict_on_equivalent_mass_units():
    docs = _pair_docs("The dose is 0.500 kg.",
                      "The dose is 500 g.")
    result = compare_sources(docs, "a.txt", "b.txt")
    assert result["summary"]["conflict_count"] == 0
    assert result["conflicts"] == []


def test_plain_english_decimal_with_three_fractional_digits():
    assert _canonical_number("1.234", "") == "1.234"


def test_control_comma_thousands_grouping_is_preserved():
    assert _canonical_number("1,500", "") == "1500"
    assert _canonical_number("1,500.25", "") == "1500.25"


def test_control_european_dot_grouping_with_comma_decimal_is_preserved():
    assert _canonical_number("1.500,25", "") == "1500.25"
    assert _canonical_number("1,5", "") == "1.5"
    assert _canonical_number("1.5", "") == "1.5"


def test_control_units_scale_and_negative_measure_are_preserved():
    assert _canonical_measure("24", "", "months") == "months:24"
    assert _canonical_measure("2", "", "years") == "months:24"
    assert _canonical_number("1.5", "k") == "1500"
    assert _canonical_measure("5", "", "percent") == "percent:5"
    assert _canonical_measure("5", "", "%") == "percent:5"


def test_control_long_number_does_not_crash():
    value = "9" * 30
    assert _canonical_number(value, "") == value
    assert _number_value(value) == Decimal(value)


def test_control_scale_suffixes_and_invalid_values():
    assert _canonical_number("1.5", "million") == "1500000"
    assert _canonical_number("2", "thousand") == "2000"
    assert _number_value("not-a-number") is None
    assert _canonical_measure("1", "", "unknownunit") is None
