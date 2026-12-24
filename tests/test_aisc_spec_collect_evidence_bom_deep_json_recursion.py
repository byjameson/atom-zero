"""Hidden audit77 tests: aisc_spec.collect_evidence BOM + deep JSON recursion.

Target: atomzero/aisc_spec.py::collect_evidence(). It reads the profile with
encoding="utf-8" (leaving a UTF-8 BOM that json.loads rejects) and calls
json.loads without a RecursionError guard; deeply nested JSON raises
RecursionError out of collect_evidence and main() (which catches OSError/
ValueError/OverflowError) instead of ValueError / CLI exit 2. BOM profiles
must load and deep JSON must raise ValueError; valid/malformed/non-object
JSON, missing files/keys and validation controls stay unchanged. CPU-only.
"""
from __future__ import annotations

import json

import pytest

from atomzero import aisc_spec

DEEP_ARRAY = "[" * 1200 + "]" * 1200
DEEP_OBJECT = '{"a":' * 1200 + "1" + "}" * 1200


def _profile() -> dict:
    return {
        "n": 200,
        "brier": 0.244274,
        "ece": 0.129867,
        "threshold": 0.6,
        "refusal_precision": 0.631,
        "refusal_recall": 0.5464,
        "answerable_coverage": 0.699,
        "commit": "b4b68b18b5d7122d182e387527f4f54d8a59b094",
        "dataset_hash": (
            "d5f6a89dca4ccfb1e44d0b10b5270a7e7e8acbf367d8dd04b4b94487958de15f"),
        "calibration_date": "2026-11-23",
        "recalibration_due": "2027-02-21",
    }


def _write_text(tmp_path, name, text):
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


# ---------------------------------------------------------------- defects

def test_defect_bom_profile_accepted(tmp_path):
    _write_text(tmp_path, "profile.json",
                "\ufeff" + json.dumps(_profile()))
    result = aisc_spec.collect_evidence(
        tmp_path, "profile.json", generated_on="2026-11-23")
    assert result["n"] == 200
    assert result["brier"] == pytest.approx(0.244274)
    assert result["ece"] == pytest.approx(0.129867)
    assert result["refusal_recall"] == pytest.approx(0.5464)
    assert result["source"] == "profile.json"
    assert result["generated_on"] == "2026-11-23"


def test_defect_bom_profile_default_generated_on(tmp_path):
    _write_text(tmp_path, "profile.json",
                "\ufeff" + json.dumps(_profile()))
    result = aisc_spec.collect_evidence(tmp_path, "profile.json")
    assert result["generated_on"] == "2026-11-23"
    assert result["recalibration_due"] == "2027-02-21"


def test_defect_deep_array_profile_raises_value_error(tmp_path):
    _write_text(tmp_path, "deep.json", DEEP_ARRAY)
    with pytest.raises(ValueError):
        aisc_spec.collect_evidence(tmp_path, "deep.json")


def test_defect_deep_object_profile_raises_value_error(tmp_path):
    _write_text(tmp_path, "deep.json", DEEP_OBJECT)
    with pytest.raises(ValueError):
        aisc_spec.collect_evidence(tmp_path, "deep.json")


def test_defect_cli_deep_profile_returns_two(tmp_path, capsys):
    deep = _write_text(tmp_path, "deep.json", DEEP_ARRAY)
    code = aisc_spec.main([
        "--profile", str(deep), "--out", str(tmp_path / "out.toml"), "--json"])
    captured = capsys.readouterr()
    assert code == 2
    assert captured.out == ""
    assert captured.err.startswith("error:")


def test_defect_deep_profile_never_leaks_recursion_error(tmp_path):
    for text in (DEEP_ARRAY, DEEP_OBJECT):
        _write_text(tmp_path, "deep.json", text)
        try:
            aisc_spec.collect_evidence(tmp_path, "deep.json")
        except ValueError:
            pass
        except RecursionError:
            pytest.fail("RecursionError leaked from collect_evidence")
        else:
            pytest.fail("expected ValueError")


# ---------------------------------------------------------------- controls

def test_control_valid_plain_profile_unchanged(tmp_path):
    _write_text(tmp_path, "profile.json", json.dumps(_profile()))
    result = aisc_spec.collect_evidence(
        tmp_path, "profile.json", generated_on="2026-11-23")
    assert result == {
        "source": "profile.json",
        "generated_on": "2026-11-23",
        "n": 200,
        "brier": pytest.approx(0.244274),
        "ece": pytest.approx(0.129867),
        "threshold": pytest.approx(0.6),
        "refusal_precision": pytest.approx(0.631),
        "refusal_recall": pytest.approx(0.5464),
        "answerable_coverage": pytest.approx(0.699),
        "commit": "b4b68b18b5d7122d182e387527f4f54d8a59b094",
        "dataset_hash": (
            "d5f6a89dca4ccfb1e44d0b10b5270a7e7e8acbf367d8dd04b4b94487958de15f"),
        "calibration_date": "2026-11-23",
        "recalibration_due": "2027-02-21",
    }


def test_control_non_object_and_malformed_json_rejected(tmp_path):
    _write_text(tmp_path, "array.json", "[1, 2, 3]")
    with pytest.raises(ValueError, match="must be a mapping"):
        aisc_spec.collect_evidence(tmp_path, "array.json")
    _write_text(tmp_path, "bad.json", "{not json")
    with pytest.raises(ValueError):
        aisc_spec.collect_evidence(tmp_path, "bad.json")


def test_control_missing_file_and_keys_unchanged(tmp_path):
    with pytest.raises(FileNotFoundError):
        aisc_spec.collect_evidence(tmp_path, "missing.json")
    profile = _profile()
    del profile["commit"]
    _write_text(tmp_path, "missing_key.json", json.dumps(profile))
    with pytest.raises(ValueError, match="missing required keys"):
        aisc_spec.collect_evidence(tmp_path, "missing_key.json")


def test_control_value_and_date_validation_unchanged(tmp_path):
    profile = _profile()
    profile["brier"] = 1.5
    _write_text(tmp_path, "bad_value.json", json.dumps(profile))
    with pytest.raises(ValueError, match=r"within \[0, 1\]"):
        aisc_spec.collect_evidence(tmp_path, "bad_value.json")
    profile = _profile()
    profile["recalibration_due"] = "2020-01-01"
    _write_text(tmp_path, "bad_date.json", json.dumps(profile))
    with pytest.raises(ValueError, match="must not precede"):
        aisc_spec.collect_evidence(tmp_path, "bad_date.json")


def test_control_moderate_nesting_then_validation_unchanged(tmp_path):
    nested = {"leaf": 1}
    for _ in range(100):
        nested = {"a": nested}
    _write_text(tmp_path, "moderate.json", json.dumps(nested))
    with pytest.raises(ValueError, match="missing required keys"):
        aisc_spec.collect_evidence(tmp_path, "moderate.json")
