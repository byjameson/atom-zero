import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.claims import export_claim_ids, extract_claims


def test_export_ids_round_trip(tmp_path):
    claims = extract_claims(
        "The sky is blue. Water is wet. The battery lasts 8 hours.")
    assert len(claims) == 3
    path = tmp_path / "ids.json"
    written = export_claim_ids(claims, path)
    assert written == 3

    data = json.loads(path.read_text(encoding="utf-8"))
    assert data == sorted(claim["claim_id"] for claim in claims)
    assert all(isinstance(item, str) for item in data)

    again = export_claim_ids(list(reversed(claims)), path)
    assert again == 3
    assert json.loads(path.read_text(encoding="utf-8")) == data


def test_export_ids_empty_and_parent_creation(tmp_path):
    path = tmp_path / "nested" / "ids.json"
    assert export_claim_ids([], path) == 0
    assert json.loads(path.read_text(encoding="utf-8")) == []
