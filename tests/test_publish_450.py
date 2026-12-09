"""Tests for the 4.5.0 publish dry-run and no-partial-release guard."""
from __future__ import annotations

from pathlib import Path

from scripts.publish_450 import build_parser, main, missing_files


def test_publish_parser_defaults() -> None:
    args = build_parser().parse_args([])
    assert args.execute is False
    assert args.skip_stage is False
    assert args.targets == ["pypi", "hf", "modelscope", "github"]


def test_execute_aborts_before_upload_when_a_token_is_missing(
        monkeypatch, capsys) -> None:
    for name in ("HF_TOKEN", "HUGGING_FACE_HUB_TOKEN"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(
        "scripts.publish_450.required_files",
        lambda: {"dummy": Path(__file__)})
    code = main(["--execute", "--targets", "hf", "--skip-stage"])
    assert code == 2
    output = capsys.readouterr().out
    assert "missing tokens" in output


def test_missing_files_reports_absent_paths(tmp_path) -> None:
    assert missing_files({"missing": tmp_path / "nope"}) == ["missing"]
