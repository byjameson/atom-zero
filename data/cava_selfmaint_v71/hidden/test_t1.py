import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.adapter_candidates import promote_candidate


def _gate():
    return {
        "status": "pass",
        "ok": True,
        "promotable": True,
        "candidate_id": "ad-1",
        "min_exact_match": 0.5,
        "adapter_exact_match": 0.75,
        "min_key_copy_rate": 0.5,
        "adapter_key_copy_rate": 0.75,
        "reasons": [
            "content_loss_improved",
            "content_ppl_not_worse",
            "exact_match_ok",
            "key_copy_ok",
        ],
    }


def _promote(tmp_path, name, now=None):
    adapter = tmp_path / f"adapter-{name}"
    adapter.mkdir()
    (adapter / "adapter.pt").write_bytes(b"fake")
    candidate = {"candidate_id": "ad-1", "family_separation": True}
    return promote_candidate(
        candidate, _gate(), adapter, tmp_path / f"{name}.json", now=now)


def test_aware_now_is_converted_to_utc_before_z_stamp(tmp_path):
    now = datetime(2026, 12, 16, 10, 0,
                   tzinfo=timezone(timedelta(hours=3)))
    record = _promote(tmp_path, "plus3", now=now)
    assert record["promoted_at"] == "2026-12-16T07:00:00Z"
    now = datetime(2026, 12, 16, 10, 0,
                   tzinfo=timezone(timedelta(hours=-5, minutes=-30)))
    record = _promote(tmp_path, "minus530", now=now)
    assert record["promoted_at"] == "2026-12-16T15:30:00Z"


def test_naive_dict_and_canonical_string_now_keep_behavior(tmp_path):
    naive = datetime(2026, 12, 16, 10, 0)
    assert _promote(tmp_path, "naive", now=naive)["promoted_at"] == (
        "2026-12-16T10:00:00Z")
    assert _promote(
        tmp_path, "utc", now=datetime(2026, 12, 16, 10, 0,
                                     tzinfo=timezone.utc)
    )["promoted_at"] == "2026-12-16T10:00:00Z"
    default = _promote(tmp_path, "default")["promoted_at"]
    assert default.endswith("Z") and len(default) == 20
    text = "2026-12-16T10:00:00Z"
    assert _promote(tmp_path, "text", now=text)["promoted_at"] == text
