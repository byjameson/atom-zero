import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.claims import export_claims, extract_claims


def test_export_round_trip(tmp_path):
    claims = extract_claims(
        "The sky is blue. Water is wet. The battery lasts 8 hours.")
    assert len(claims) == 3
    path = tmp_path / "claims.json"
    written = export_claims(claims, path)
    assert written == 3

    data = json.loads(path.read_text(encoding="utf-8"))
    assert isinstance(data, list) and len(data) == 3
    assert all(set(row) == {"claim_id", "text", "start", "end"}
               for row in data)
    assert [row["claim_id"] for row in data] == sorted(
        row["claim_id"] for row in data)
    assert {row["text"] for row in data} == {
        claim["text"] for claim in claims}
    assert {row["claim_id"] for row in data} == {
        claim["claim_id"] for claim in claims}

    again = export_claims(list(reversed(claims)), path)
    assert again == 3
    assert json.loads(path.read_text(encoding="utf-8")) == data


def test_export_empty_and_parent_creation(tmp_path):
    path = tmp_path / "nested" / "claims.json"
    assert export_claims([], path) == 0
    assert json.loads(path.read_text(encoding="utf-8")) == []
