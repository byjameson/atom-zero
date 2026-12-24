"""Hidden audit75 tests: drift.load_profile deep JSON recursion.

Target: atomzero/drift.py::load_profile(). json.loads is unguarded, so deeply
nested profile JSON raises RecursionError out of load_profile and main()
(which catches only OSError/ValueError/JSONDecodeError), instead of ValueError
and CLI exit code 2. Deep JSON must raise ValueError (and CLI return 2);
valid/BOM/moderate-depth profiles, non-object/malformed JSON and missing files
stay unchanged. CPU-only deterministic.
"""
from __future__ import annotations

import json

import pytest

from atomzero.drift import load_profile, main

DEEP_ARRAY = "[" * 1200 + "]" * 1200
DEEP_OBJECT = '{"a":' * 1200 + "1" + "}" * 1200


# ---------------------------------------------------------------- defects

def test_defect_deep_array_profile_raises_value_error(tmp_path):
    path = tmp_path / "deep_array.json"
    path.write_text(DEEP_ARRAY, encoding="utf-8")
    with pytest.raises(ValueError, match="nested too deeply"):
        load_profile(path)


def test_defect_deep_object_profile_raises_value_error(tmp_path):
    path = tmp_path / "deep_object.json"
    path.write_text(DEEP_OBJECT, encoding="utf-8")
    with pytest.raises(ValueError, match="nested too deeply"):
        load_profile(str(path))


def test_defect_deep_profile_cli_returns_two(tmp_path, capsys):
    baseline = tmp_path / "baseline.json"
    baseline.write_text("{}", encoding="utf-8")
    deep = tmp_path / "deep.json"
    deep.write_text(DEEP_ARRAY, encoding="utf-8")
    code = main(["--baseline", str(baseline), "--profile", str(deep),
                 "--json"])
    captured = capsys.readouterr()
    assert code == 2
    assert captured.out == ""
    assert "input error:" in captured.err
    assert "nested too deeply" in captured.err


def test_defect_deep_baseline_cli_returns_two(tmp_path, capsys):
    deep = tmp_path / "deep_base.json"
    deep.write_text(DEEP_OBJECT, encoding="utf-8")
    profile = tmp_path / "profile.json"
    profile.write_text("{}", encoding="utf-8")
    code = main(["--baseline", str(deep), "--profile", str(profile), "--json"])
    captured = capsys.readouterr()
    assert code == 2
    assert captured.out == ""
    assert "input error:" in captured.err


def test_defect_deep_profile_never_leaks_recursion_error(tmp_path):
    path = tmp_path / "deep.json"
    path.write_text(DEEP_ARRAY, encoding="utf-8")
    try:
        load_profile(path)
    except ValueError:
        pass
    except RecursionError:
        pytest.fail("RecursionError leaked from load_profile")
    else:
        pytest.fail("expected ValueError")


# ---------------------------------------------------------------- controls

def test_control_valid_profile_dict_loads_unchanged(tmp_path):
    path = tmp_path / "profile.json"
    payload = {"brier": 0.1, "ece": 0.05, "n": 20}
    path.write_text(json.dumps(payload), encoding="utf-8")
    assert load_profile(path) == payload


def test_control_non_object_json_rejected_unchanged(tmp_path):
    for text in ("[1, 2, 3]", '"text"', "12", "null"):
        path = tmp_path / "nonobj.json"
        path.write_text(text, encoding="utf-8")
        with pytest.raises(ValueError, match="profile must be a JSON object"):
            load_profile(path)


def test_control_malformed_json_and_missing_file_unchanged(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    with pytest.raises(ValueError):
        load_profile(bad)
    with pytest.raises(FileNotFoundError):
        load_profile(tmp_path / "missing.json")


def test_control_bom_profile_accepted_unchanged(tmp_path):
    path = tmp_path / "bom.json"
    payload = {"brier": 0.2, "n": 5}
    path.write_bytes(b"\xef\xbb\xbf" + json.dumps(payload).encode("utf-8"))
    assert load_profile(path) == payload


def test_control_moderate_nesting_loads_unchanged(tmp_path):
    nested = {"leaf": 1}
    for _ in range(100):
        nested = {"a": nested}
    path = tmp_path / "moderate.json"
    path.write_text(json.dumps(nested), encoding="utf-8")
    assert load_profile(path) == nested
