"""Hidden tests for consensus._overlap Turkish dotted-I case folding.

Defect: consensus._tokens lowercases tokens with str.lower(), turning Turkish
"İ" into "i" plus a combining dot. Tokens that differ only in Turkish casing
therefore did not match, so identical claims from two sources failed the
overlap threshold and were not clustered as consensus.
"""
from __future__ import annotations

from atomzero.consensus import (
    audit_consensus,
    cluster_claims,
    consensus_from_rows,
)


def test_audit_consensus_turkish_capital_i_same_claim():
    report = audit_consensus([
        {"source": "a.txt", "chunk": "İzmir şehir."},
        {"source": "b.txt", "chunk": "izmir şehir."},
    ])
    assert report["summary"]["cluster_count"] == 1
    assert report["summary"]["consensus_clusters"] == 1
    assert report["clusters"][0]["source_count"] == 2


def test_cluster_claims_turkish_upper_i_overlap():
    rows = [
        {"claim_id": "c1", "text": "İzmir limanı.", "start": 0,
         "source": "a.txt"},
        {"claim_id": "c2", "text": "izmir limanı.", "start": 0,
         "source": "b.txt"},
    ]
    clusters = cluster_claims(rows)
    assert len(clusters) == 1
    assert clusters[0]["sources"] == ["a.txt", "b.txt"]


def test_consensus_from_rows_turkish_upper_i():
    rows = [
        {"claim_id": "c1", "text": "İzmir limanı.", "start": 0,
         "source": "b.txt"},
        {"claim_id": "c2", "text": "izmir limanı.", "start": 0,
         "source": "a.txt"},
    ]
    report = consensus_from_rows(rows)
    assert report["summary"]["cluster_count"] == 1
    assert report["summary"]["consensus_clusters"] == 1


def test_audit_consensus_turkish_uppercase_word_matches_lowercase():
    report = audit_consensus([
        {"source": "a.txt", "chunk": "İSTANBUL şehir."},
        {"source": "b.txt", "chunk": "istanbul şehir."},
    ])
    assert report["summary"]["consensus_clusters"] == 1
    assert report["clusters"][0]["text"] in {
        "İSTANBUL şehir.", "istanbul şehir."}


def test_audit_consensus_turkish_equal_number_still_clusters():
    report = audit_consensus([
        {"source": "a.txt", "chunk": "İzmir 5 liman."},
        {"source": "b.txt", "chunk": "izmir 5 liman."},
    ])
    assert report["summary"]["cluster_count"] == 1
    assert report["summary"]["conflict_count"] == 0


def test_cluster_claims_turkish_dotted_i_short_claim():
    rows = [
        {"claim_id": "c1", "text": "İzmir açıldı.", "start": 0,
         "source": "a.txt"},
        {"claim_id": "c2", "text": "izmir açıldı.", "start": 0,
         "source": "b.txt"},
    ]
    clusters = cluster_claims(rows)
    assert len(clusters) == 1
    assert clusters[0]["claim_count"] == 2


def test_control_english_same_claim_two_sources():
    report = audit_consensus([
        {"source": "a.txt", "chunk": "The battery lasts 8 hours."},
        {"source": "b.txt", "chunk": "The battery lasts 8 hours."},
    ])
    assert report["summary"]["cluster_count"] == 1
    assert report["summary"]["consensus_clusters"] == 1


def test_control_numeric_conflict_is_not_merged():
    report = audit_consensus([
        {"source": "a.txt", "chunk": "The battery lasts 8 hours."},
        {"source": "b.txt", "chunk": "The battery lasts 10 hours."},
    ])
    assert report["summary"]["cluster_count"] == 2
    assert report["conflict_count"] == 1


def test_control_unrelated_claims_stay_separate():
    report = audit_consensus([
        {"source": "a.txt", "chunk": "The capital of France is Paris."},
        {"source": "b.txt", "chunk": "The warranty code is W-7781."},
    ])
    assert report["summary"]["cluster_count"] == 2
    assert report["summary"]["consensus_clusters"] == 0


def test_control_same_source_repeated_claim_is_single_source():
    report = audit_consensus([
        {"source": "a.txt", "chunk": "The battery lasts 8 hours."},
        {"source": "a.txt", "chunk": "The battery lasts 8 hours."},
    ])
    assert report["summary"]["cluster_count"] == 1
    assert report["summary"]["consensus_clusters"] == 0
    assert report["clusters"][0]["source_count"] == 1


def test_control_min_sources_one_marks_consensus():
    report = audit_consensus([
        {"source": "a.txt", "chunk": "The warranty code is W-7781."},
    ], min_sources=1)
    assert report["clusters"][0]["status"] == "consensus"


def test_control_cluster_claims_rejects_bad_overlap():
    try:
        cluster_claims([], min_overlap=2.0)
    except ValueError:
        pass
    else:
        raise AssertionError("expected ValueError")


def test_control_empty_hits():
    report = audit_consensus([])
    assert report["summary"]["claim_count"] == 0
    assert report["clusters"] == []
    assert report["conflict_count"] == 0


def test_control_consensus_from_rows_deterministic():
    rows = [
        {"claim_id": "b", "text": "The battery lasts 8 hours.",
         "start": 0, "source": "b.txt"},
        {"claim_id": "a", "text": "The battery lasts 8 hours.",
         "start": 0, "source": "a.txt"},
    ]
    first = consensus_from_rows(rows)
    second = consensus_from_rows(list(reversed(rows)))
    assert first == second
    assert first["clusters"][0]["sources"] == ["a.txt", "b.txt"]


def test_control_turkish_different_entities_stay_separate():
    report = audit_consensus([
        {"source": "a.txt", "chunk": "İzmir limanı."},
        {"source": "b.txt", "chunk": "Ankara limanı."},
    ])
    assert report["summary"]["cluster_count"] == 2
    assert report["summary"]["consensus_clusters"] == 0
