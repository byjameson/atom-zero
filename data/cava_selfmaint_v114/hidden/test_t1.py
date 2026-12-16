import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.consensus import audit_consensus, cluster_claims


def test_conflicting_numeric_claims_do_not_share_cluster():
    rows = [
        {"claim_id": "c1", "text": "The battery lasts many hours.",
         "start": 0, "source": "a.txt"},
        {"claim_id": "c2", "text": "The battery lasts 8 hours.",
         "start": 0, "source": "b.txt"},
        {"claim_id": "c3", "text": "The battery lasts 10 hours.",
         "start": 0, "source": "c.txt"},
    ]
    clusters = cluster_claims(rows)
    assert len(clusters) == 2
    groups = [[claim["text"] for claim in cluster["claims"]]
              for cluster in clusters]
    assert not any(
        any("8 hours" in text for text in group)
        and any("10 hours" in text for text in group)
        for group in groups)


def test_non_conflicting_and_two_claim_conflict_behavior_unchanged():
    consensus = audit_consensus([
        {"source": "a.txt", "chunk": "The battery lasts 8 hours."},
        {"source": "b.txt", "chunk": "The battery lasts 8 hours."},
    ])
    assert consensus["summary"]["cluster_count"] == 1
    assert consensus["clusters"][0]["source_count"] == 2
    assert consensus["clusters"][0]["status"] == "consensus"

    conflict = audit_consensus([
        {"source": "a.txt", "chunk": "The battery lasts 8 hours."},
        {"source": "b.txt", "chunk": "The battery lasts 10 hours."},
    ])
    assert conflict["summary"]["cluster_count"] == 2
    assert conflict["summary"]["consensus_clusters"] == 0
    assert conflict["conflict_count"] == 1
