import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.self_improve import _metric_number, _run_adapter_curriculum


def test_nonfinite_metrics_are_treated_as_missing():
    assert _metric_number(float("inf")) is None
    assert _metric_number(float("-inf")) is None
    assert _metric_number(float("nan")) is None


def test_finite_and_invalid_values_keep_their_behavior():
    assert _metric_number(0.25) == 0.25
    assert _metric_number(3) == 3
    assert _metric_number(0) == 0
    assert _metric_number(True) is None
    assert _metric_number(False) is None
    assert _metric_number("0.25") is None
    assert _metric_number(None) is None


def test_curriculum_result_does_not_record_nonfinite_metrics(tmp_path):
    result = tmp_path / "result.json"
    result.write_text(
        '{"gate": {"status": "pass", "ok": true}, '
        '"exact_match_rate": Infinity, "key_copy_rate": NaN}',
        encoding="utf-8")
    block = _run_adapter_curriculum(
        command=[sys.executable, "-c", "pass"],
        repo_root=tmp_path,
        result_path=str(result),
        min_exact_match=0.25,
        min_key_copy_rate=0.25,
        timeout=60)
    assert block["returncode"] == 0
    assert block["gate_status"] == "pass"
    assert block["exact_match"] is None
    assert block["key_copy"] is None
    json.dumps(block, allow_nan=False)
