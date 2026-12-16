import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.ml_safety import build_safety_filter


class _Encoder:
    def embed(self, texts):
        return [[1.0, 0.0] for _ in texts]


def _head(threshold=None):
    head = {
        "dim": 2,
        "binary": {"w": [1.0, 0.0], "b": 0.0},
        "category": {"classes": ["toxic"], "w": [[1.0], [0.0]], "b": [0.0]},
    }
    if threshold is not None:
        head["threshold"] = threshold
    return head


def test_head_without_threshold_falls_back_to_rules(tmp_path):
    path = tmp_path / "head.json"
    path.write_text(json.dumps(_head()), encoding="utf-8")
    safety = build_safety_filter(head_path=path, encoder=_Encoder())
    assert type(safety).__name__ == "SafetyFilter"
    assert safety.check("hello there") is None


def test_valid_head_still_builds_hybrid(tmp_path):
    path = tmp_path / "head.json"
    path.write_text(json.dumps(_head(0.5)), encoding="utf-8")
    safety = build_safety_filter(head_path=path, encoder=_Encoder())
    assert type(safety).__name__ == "HybridSafetyFilter"
