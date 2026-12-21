"""Hidden tests for aisc_spec.main error handling and exit codes."""
from __future__ import annotations

import json

from atomzero import aisc_spec


def _profile(**updates) -> dict:
    data = {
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
    data.update(updates)
    return data


def _write(path, payload) -> None:
    if isinstance(payload, str):
        path.write_text(payload, encoding="utf-8")
    else:
        path.write_text(json.dumps(payload), encoding="utf-8")


def _run(argv: list[str]):
    try:
        return ("returned", aisc_spec.main(argv))
    except BaseException as exc:  # noqa: BLE001
        return ("raised", type(exc).__name__, str(exc))


def test_missing_profile_returns_two(tmp_path, capsys):
    out = tmp_path / "spec.toml"
    outcome = _run([
        "--profile", str(tmp_path / "missing.json"), "--out", str(out)])
    assert outcome == ("returned", 2)
    captured = capsys.readouterr()
    assert "error:" in captured.err
    assert captured.out == ""


def test_malformed_json_profile_returns_two(tmp_path, capsys):
    profile = tmp_path / "bad.json"
    profile.write_text("{not json", encoding="utf-8")
    out = tmp_path / "spec.toml"
    outcome = _run([
        "--profile", str(profile), "--out", str(out),
        "--generated-on", "2026-11-23"])
    assert outcome == ("returned", 2)
    captured = capsys.readouterr()
    assert "error:" in captured.err
    assert captured.out == ""


def test_out_of_range_metric_returns_two(tmp_path, capsys):
    profile = tmp_path / "range.json"
    _write(profile, _profile(brier=2.0))
    out = tmp_path / "spec.toml"
    outcome = _run([
        "--profile", str(profile), "--out", str(out),
        "--generated-on", "2026-11-23"])
    assert outcome == ("returned", 2)
    captured = capsys.readouterr()
    assert "error:" in captured.err
    assert captured.out == ""


def test_invalid_generated_on_returns_two(tmp_path, capsys):
    profile = tmp_path / "profile.json"
    _write(profile, _profile())
    out = tmp_path / "spec.toml"
    outcome = _run([
        "--profile", str(profile), "--out", str(out),
        "--generated-on", "2026-13-40"])
    assert outcome == ("returned", 2)
    captured = capsys.readouterr()
    assert "error:" in captured.err
    assert captured.out == ""


def test_huge_integer_metric_returns_two(tmp_path, capsys):
    profile = tmp_path / "huge.json"
    _write(profile, _profile(brier=10 ** 400))
    out = tmp_path / "spec.toml"
    outcome = _run([
        "--profile", str(profile), "--out", str(out),
        "--generated-on", "2026-11-23"])
    assert outcome == ("returned", 2)
    captured = capsys.readouterr()
    assert "error:" in captured.err
    assert captured.out == ""
    assert not out.exists()


def test_control_check_on_missing_target_returns_one(tmp_path, capsys):
    profile = tmp_path / "profile.json"
    _write(profile, _profile())
    out = tmp_path / "absent.toml"
    outcome = _run([
        "--profile", str(profile), "--out", str(out),
        "--generated-on", "2026-11-23", "--check"])
    assert outcome == ("returned", 1)
    capsys.readouterr()
    assert not out.exists()


def test_control_write_and_check_cycle(tmp_path, capsys):
    profile = tmp_path / "profile.json"
    _write(profile, _profile())
    out = tmp_path / "spec.toml"
    base = [
        "--profile", str(profile), "--out", str(out),
        "--generated-on", "2026-11-23"]
    assert _run(base) == ("returned", 0)
    capsys.readouterr()
    assert out.exists()
    assert b"\r" not in out.read_bytes()
    assert _run(base + ["--check"]) == ("returned", 0)
    capsys.readouterr()
    out.write_text(out.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    assert _run(base + ["--check"]) == ("returned", 1)
    capsys.readouterr()


def test_control_json_output_reports_written_result(tmp_path, capsys):
    profile = tmp_path / "profile.json"
    _write(profile, _profile())
    out = tmp_path / "spec.toml"
    outcome = _run([
        "--profile", str(profile), "--out", str(out),
        "--generated-on", "2026-11-23", "--json"])
    assert outcome == ("returned", 0)
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is True
    assert payload["changed"] is True
    assert payload["path"] == str(out)


def test_control_valid_evidence_and_spec_shape():
    evidence = aisc_spec.collect_evidence(
        aisc_spec.ROOT, None, generated_on=None)
    profile = json.loads((
        aisc_spec.ROOT / "benchmarks/results/answerability_hybrid"
        / "answerability_profile.json").read_text(encoding="utf-8"))
    for key in aisc_spec.REQUIRED_KEYS:
        assert evidence[key] == profile[key]
    text = aisc_spec.build_spec(_profile(), generated_on="2026-11-23")
    assert "answerability_n = 200" in text
    assert "refusal_threshold = 0.600000" in text


def test_control_iso_date_validation_still_raises():
    import pytest

    assert aisc_spec._iso_date("2026-01-01", "d") == "2026-01-01"
    with pytest.raises(ValueError):
        aisc_spec._iso_date("2026-1-1", "d")
