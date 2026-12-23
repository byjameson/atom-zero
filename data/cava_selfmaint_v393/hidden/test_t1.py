"""Hidden tests for consensus._compatible numeric equivalence.

Defect: _compatible() compares the raw numeric substrings returned by
_numbers() as strings. Numerically equal values written in different forms
("10" vs "10.0", "1,000" vs "1000", "1,5" vs "1.5") are therefore treated as
incompatible, so the same claim is split into separate clusters instead of
forming consensus. Numeric comparison must use the same canonical numeric
values as the claim conflict audit.
"""
from __future__ import annotations

from atomzero.consensus import (
    _compatible,
    audit_consensus,
    consensus_from_rows,
)


def _report(left, right):
    return audit_consensus([
        {"source": "a.txt", "chunk": left},
        {"source": "b.txt", "chunk": right},
    ])


def test_integer_and_decimal_forms_cluster_as_consensus():
    report = _report(
        "The battery lasts 10 hours.",
        "The battery lasts 10.0 hours.",
    )
    assert report["summary"]["claim_count"] == 2
    assert report["summary"]["cluster_count"] == 1
    assert report["summary"]["consensus_clusters"] == 1
    assert report["summary"]["single_source_clusters"] == 0
    assert report["clusters"][0]["source_count"] == 2
    assert report["conflict_count"] == 0


def test_thousands_separator_and_plain_integer_cluster():
    report = _report(
        "The archive holds 1,000 documents.",
        "The archive holds 1000 documents.",
    )
    assert report["summary"]["cluster_count"] == 1
    assert report["summary"]["consensus_clusters"] == 1
    assert report["clusters"][0]["source_count"] == 2


def test_decimal_comma_and_decimal_point_cluster():
    report = _report(
        "The sample weighs 1,5 kilograms.",
        "The sample weighs 1.5 kilograms.",
    )
    assert report["summary"]["cluster_count"] == 1
    assert report["summary"]["consensus_clusters"] == 1
    assert report["clusters"][0]["source_count"] == 2


def test_trailing_zero_decimal_forms_cluster():
    report = _report(
        "The ratio is 0.5 for the sample.",
        "The ratio is 0.50 for the sample.",
    )
    assert report["summary"]["cluster_count"] == 1
    assert report["summary"]["consensus_clusters"] == 1
    assert report["clusters"][0]["source_count"] == 2


def test_multiple_equal_numeric_forms_cluster():
    report = _report(
        "The route is 10 km and 2.5 hours.",
        "The route is 10.0 km and 2.50 hours.",
    )
    assert report["summary"]["cluster_count"] == 1
    assert report["summary"]["consensus_clusters"] == 1
    assert report["clusters"][0]["source_count"] == 2


def test_direct_compatible_equal_numeric_forms():
    assert _compatible(
        "The battery lasts 10 hours.",
        "The battery lasts 10.0 hours.",
    ) is True
    assert _compatible("1,000 documents", "1000 documents") is True
    assert _compatible("weighs 1,5 kg", "weighs 1.5 kg") is True
    assert _compatible("ratio 0.5", "ratio 0.50") is True


def test_consensus_from_rows_equal_forms_is_deterministic():
    rows = [
        {"claim_id": "b", "text": "The battery lasts 10.0 hours.",
         "start": 0, "source": "b.txt"},
        {"claim_id": "a", "text": "The battery lasts 10 hours.",
         "start": 0, "source": "a.txt"},
    ]
    first = consensus_from_rows(rows)
    second = consensus_from_rows(list(reversed(rows)))
    assert first == second
    assert first["summary"]["cluster_count"] == 1
    assert first["clusters"][0]["sources"] == ["a.txt", "b.txt"]
    assert first["clusters"][0]["status"] == "consensus"


def test_control_different_numbers_still_incompatible():
    assert _compatible(
        "The battery lasts 8 hours.",
        "The battery lasts 10 hours.",
    ) is False
    report = _report(
        "The battery lasts 8 hours.",
        "The battery lasts 10 hours.",
    )
    assert report["summary"]["cluster_count"] == 2
    assert report["summary"]["consensus_clusters"] == 0
    assert report["conflict_count"] == 1


def test_control_one_differing_number_still_incompatible():
    assert _compatible(
        "route 10 km and 2.5 hours",
        "route 10.0 km and 3.0 hours",
    ) is False


def test_control_claims_without_numbers_still_cluster():
    report = _report(
        "The capital of France is Paris.",
        "The capital of France is Paris.",
    )
    assert report["summary"]["cluster_count"] == 1
    assert report["summary"]["consensus_clusters"] == 1


def test_control_number_on_one_side_only_is_compatible():
    assert _compatible(
        "The battery lasts 8 hours.",
        "The battery lasts many hours.",
    ) is True
