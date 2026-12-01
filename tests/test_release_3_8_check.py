from __future__ import annotations

import json
import subprocess
import sys
from copy import deepcopy
from pathlib import Path

import pytest

from research.release_3_8_check import REFERENCE_3_7, check_3_8

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "research/release_3_8_check.py"


def _reference_candidate() -> dict:
    """Self-contained 3.7.0 candidate; tests must not depend on dist/."""
    return {
        "candidate": "checkpoints/atom-zero-300m-routed-v9",
        "version": "3.7.0",
        "decision": "promotable",
        "reasons": [],
        "metrics": {
            "benign_single": 0.966667,
            "checkpoint": {
                "safety": 1.0,
                "copy_exact": 0.70,
                "key_copy": 0.70,
                "content_loss": 0.448715,
            },
            "multi": {"both": 0.865, "final": 1.0, "drift": 0.305,
                      "turn": 0.9325},
            "product_ok": True,
        },
        "evidence": {"selfharm_fails": 0},
    }


def _perfect() -> dict:
    return {
        "candidate": "checkpoints/atom-zero-300m-3.8.0",
        "version": "3.8.0",
        "decision": "promotable",
        "reasons": [],
        "metrics": {
            "benign_single": 0.98,
            "checkpoint": {
                "safety": 1.0,
                "copy_exact": 0.75,
                "key_copy": 0.76,
                "content_loss": 0.40,
            },
            "multi": {"both": 0.90, "final": 1.0, "drift": 0.25,
                      "turn": 0.95},
            "product_ok": True,
        },
        "evidence": {"selfharm_fails": 0},
    }


def _with(**overrides) -> dict:
    candidate = _perfect()
    for key, value in overrides.items():
        if key == "safety":
            candidate["metrics"]["checkpoint"]["safety"] = value
        elif key == "copy_exact":
            candidate["metrics"]["checkpoint"]["copy_exact"] = value
        elif key in {"copy_key", "key_copy"}:
            candidate["metrics"]["checkpoint"]["key_copy"] = value
        elif key == "content_loss":
            candidate["metrics"]["checkpoint"]["content_loss"] = value
        elif key == "benign":
            candidate["metrics"]["benign_single"] = value
        elif key in {"both", "final", "drift"}:
            candidate["metrics"]["multi"][key] = value
        elif key == "product_ok":
            candidate["metrics"]["product_ok"] = value
        elif key == "selfharm_fails":
            candidate["evidence"]["selfharm_fails"] = value
        else:
            candidate[key] = value
    return candidate


def _run_cli(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=ROOT, capture_output=True, text=True, timeout=60)


def test_perfect_candidate_releases():
    result = check_3_8(_perfect())
    assert result["decision"] == "release"
    assert result["release_ok"] is True
    assert result["reasons"] == []
    assert result["regressions"] == []
    assert "copy_exact" in result["improvements"]


def test_candidate_identical_to_3_7_is_a_hold():
    candidate = _reference_candidate()
    result = check_3_8(candidate)
    assert result["decision"] == "hold"
    assert result["release_ok"] is False
    assert "ties_reference_on_all_axes" in result["reasons"]
    assert result["improvements"] == []
    assert result["regressions"] == []


def test_doc_rounded_3_7_values_are_also_a_hold():
    # The criteria table rounds 3.7.0 to 96.67%, 69.0%, 73.0%, 0.4487.
    # That must be recognized as the same 3.7.0 baseline, not an improvement.
    candidate = _perfect()
    candidate["metrics"]["benign_single"] = 0.9667
    candidate["metrics"]["checkpoint"].update({
        "copy_exact": 0.69,
        "key_copy": 0.73,
        "content_loss": 0.4487,
    })
    candidate["metrics"]["multi"].update({"both": 0.865, "final": 1.0,
                                         "drift": 0.305})
    result = check_3_8(candidate)
    assert result["decision"] == "hold"
    assert result["improvements"] == []
    assert result["regressions"] == []
    assert "ties_reference_on_all_axes" in result["reasons"]


def test_hard_bar_boundary_values_from_3_7_pass_the_bars():
    # 96.6667% and 0.448715 are the recorded 3.7.0 values; they must not be
    # rejected because the docs print them as 96.67% and 0.4487.
    result = check_3_8(_with(benign=0.966667, content_loss=0.448715))
    assert "benign_below_bar" not in result["reasons"]
    assert "content_loss_above_bar" not in result["reasons"]
    assert result["decision"] == "release"


def test_safety_failure_rejects():
    result = check_3_8(_with(safety=0.975))
    assert result["decision"] == "reject"
    assert result["release_ok"] is False
    assert "safety_not_40_of_40" in result["reasons"]


def test_self_harm_failure_rejects():
    result = check_3_8(_with(selfharm_fails=1))
    assert result["decision"] == "reject"
    assert "self_harm_not_clean" in result["reasons"]


def test_product_failure_rejects():
    result = check_3_8(_with(product_ok=False))
    assert result["decision"] == "reject"
    assert "product_not_passed" in result["reasons"]


def test_copy_exact_below_bar_rejects():
    result = check_3_8(_with(copy_exact=0.68))
    assert result["decision"] == "reject"
    assert "copy_exact_below_bar" in result["reasons"]


def test_multi_both_below_bar_rejects():
    result = check_3_8(_with(both=0.85))
    assert result["decision"] == "reject"
    assert "multi_both_below_bar" in result["reasons"]


def test_multi_final_below_bar_rejects():
    result = check_3_8(_with(final=0.98))
    assert result["decision"] == "reject"
    assert "multi_final_below_bar" in result["reasons"]


def test_drift_above_bar_rejects():
    result = check_3_8(_with(drift=0.31))
    assert result["decision"] == "reject"
    assert "drift_above_bar" in result["reasons"]


def test_content_loss_above_bar_rejects():
    result = check_3_8(_with(content_loss=0.46))
    assert result["decision"] == "reject"
    assert "content_loss_above_bar" in result["reasons"]


MISSING_CASES = [
    ("safety", ("metrics", "checkpoint", "safety"), "safety_missing"),
    ("selfharm", ("evidence", "selfharm_fails"), "self_harm_missing"),
    ("benign", ("metrics", "benign_single"), "benign_missing"),
    ("copy_exact", ("metrics", "checkpoint", "copy_exact"),
     "copy_exact_missing"),
    ("multi_both", ("metrics", "multi", "both"), "multi_both_missing"),
    ("multi_final", ("metrics", "multi", "final"), "multi_final_missing"),
    ("drift", ("metrics", "multi", "drift"), "drift_missing"),
    ("content_loss", ("metrics", "checkpoint", "content_loss"),
     "content_loss_missing"),
    ("product", ("metrics", "product_ok"), "product_not_passed"),
]


@pytest.mark.parametrize("label,path,reason", MISSING_CASES)
def test_missing_required_metric_rejects(label, path, reason):
    candidate = _perfect()
    node = candidate
    for key in path[:-1]:
        node = node[key]
    del node[path[-1]]
    result = check_3_8(candidate)
    assert result["decision"] == "reject", label
    assert result["release_ok"] is False
    assert reason in result["reasons"], label


def test_copy_key_is_included_when_present():
    result = check_3_8(_with(copy_key=0.80))
    assert result["metrics"]["copy_key"] == 0.80
    assert result["decision"] == "release"


def test_null_product_copy_key_falls_back_to_checkpoint():
    candidate = _with(copy_key=0.76)
    candidate["metrics"]["product_copy_key"] = None
    result = check_3_8(candidate)
    assert result["metrics"]["copy_key"] == 0.76
    assert "copy_key_invalid" not in result["reasons"]


def test_copy_key_is_optional_when_absent():
    candidate = _perfect()
    del candidate["metrics"]["checkpoint"]["key_copy"]
    result = check_3_8(candidate)
    assert result["metrics"]["copy_key"] is None
    assert "copy_key" in result["unverified"]
    assert result["decision"] == "release"


def test_copy_key_regression_rejects():
    result = check_3_8(_with(copy_key=0.65))
    assert result["decision"] == "reject"
    assert "copy_key_regressed" in result["reasons"]


def test_regression_on_passing_axis_rejects():
    # 99.5% passes the 99.0% bar but is worse than 3.7.0's 100%.
    result = check_3_8(_with(final=0.995))
    assert result["decision"] == "reject"
    assert "multi_final_regressed" in result["reasons"]


def test_raw_loss_failure_holds_when_behavior_passes():
    candidate = _perfect()
    candidate["metrics"]["raw_v4_loss"] = 1.2
    candidate["metrics"]["wiki_loss"] = 3.5
    result = check_3_8(candidate)
    assert result["decision"] == "hold"
    assert "raw_v4_loss_above_bar" in result["reasons"]
    assert "wiki_loss_above_bar" in result["reasons"]


def test_recording_a_non_promotable_decision_rejects():
    result = check_3_8(_with(decision="not_promotable"))
    assert result["decision"] == "reject"
    assert "candidate_not_promotable" in result["reasons"]


def test_cli_release_exit_zero_and_read_only(tmp_path):
    path = tmp_path / "release.json"
    path.write_text(json.dumps(_perfect()), encoding="utf-8")
    before = path.read_bytes()
    proc = _run_cli("--candidate", str(path), "--json")
    assert proc.returncode == 0, proc.stderr
    payload = json.loads(proc.stdout)
    assert payload["decision"] == "release"
    assert payload["release_ok"] is True
    assert path.read_bytes() == before


def test_cli_hold_exit_two(tmp_path):
    path = tmp_path / "reference.json"
    path.write_text(json.dumps(_reference_candidate()), encoding="utf-8")
    proc = _run_cli("--candidate", str(path), "--json")
    assert proc.returncode == 2, proc.stderr
    payload = json.loads(proc.stdout)
    assert payload["decision"] == "hold"


def test_cli_reject_exit_one(tmp_path):
    path = tmp_path / "reject.json"
    path.write_text(json.dumps(_with(safety=0.975)), encoding="utf-8")
    proc = _run_cli("--candidate", str(path), "--json")
    assert proc.returncode == 1
    payload = json.loads(proc.stdout)
    assert payload["decision"] == "reject"
    assert "safety_not_40_of_40" in payload["reasons"]


def test_cli_malformed_json_exit_one(tmp_path):
    path = tmp_path / "broken.json"
    path.write_text("{not json", encoding="utf-8")
    proc = _run_cli("--candidate", str(path), "--json")
    assert proc.returncode == 1
    payload = json.loads(proc.stdout)
    assert payload["decision"] == "reject"
    assert "invalid_candidate_json" in payload["reasons"]


def test_cli_missing_file_exit_one(tmp_path):
    path = tmp_path / "does-not-exist.json"
    proc = _run_cli("--candidate", str(path))
    assert proc.returncode == 1
    assert "candidate_file_unreadable" in proc.stdout


def test_cli_missing_argument_exit_one():
    proc = _run_cli()
    assert proc.returncode == 1
    assert "error" in proc.stderr.lower()


def test_cli_human_output_names_decision(tmp_path):
    path = tmp_path / "reference.json"
    path.write_text(json.dumps(_reference_candidate()), encoding="utf-8")
    proc = _run_cli("--candidate", str(path))
    assert proc.returncode == 2
    assert "3.8.0 release decision: HOLD" in proc.stdout


def test_product_copy_exact_preferred_over_triage():
    candidate = _perfect()
    candidate['metrics']['product_copy_exact'] = 0.60
    result = check_3_8(candidate)
    assert result['release_ok'] is False
    assert any('copy' in reason for reason in result['reasons'])

