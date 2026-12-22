"""Hidden tests for SkillRegistry.from_dir non-UTF-8 skill files.

Defect: SkillRegistry.from_dir reads each skill JSON with utf-8-sig but only
catches OSError and json.JSONDecodeError. A malformed non-UTF-8 file raises
UnicodeDecodeError out of from_dir and out of the CLI instead of the documented
SkillError / JSON error result.
"""
from __future__ import annotations

import json

import pytest

from atomzero.skills import SkillError, SkillRegistry, main


def _valid_skill(name: str = "daily-brief") -> dict:
    return {
        "name": name,
        "description": "test skill",
        "triggers": [name.replace("-", " ")],
        "prompt": "Request: {query}\nContext:\n{context}",
        "use_context": True,
        "max_chunks": 3,
        "provider": True,
    }


def test_from_dir_non_utf8_file_raises_skill_error(tmp_path):
    (tmp_path / "bad.json").write_bytes(
        b'{"name": "bad", "triggers": ["bad"], "prompt": "\xff"}')
    with pytest.raises(SkillError, match="bad.json"):
        SkillRegistry.from_dir(tmp_path)


def test_from_dir_invalid_utf8_bytes_raises_skill_error(tmp_path):
    (tmp_path / "broken.json").write_bytes(b"\xff\xfe\x00")
    with pytest.raises(SkillError, match="broken.json"):
        SkillRegistry.from_dir(tmp_path)


def test_from_dir_mixed_valid_and_non_utf8_reports_skill_error(tmp_path):
    (tmp_path / "aaa.json").write_text(
        json.dumps(_valid_skill("aaa")), encoding="utf-8")
    (tmp_path / "zzz.json").write_bytes(b"\xff\xfe")
    with pytest.raises(SkillError, match="zzz.json"):
        SkillRegistry.from_dir(tmp_path)


def test_cli_validate_non_utf8_returns_json_error(tmp_path, capsys):
    (tmp_path / "bad.json").write_bytes(b'{"name": "\xff"}')
    code = main(["--dir", str(tmp_path), "validate"])
    assert code == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is False
    assert "bad.json" in payload["error"]


def test_cli_list_non_utf8_returns_json_error(tmp_path, capsys):
    (tmp_path / "bad.json").write_bytes(b"\xff\xfe")
    code = main(["--dir", str(tmp_path), "list"])
    assert code == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is False
    assert "bad.json" in payload["error"]


def test_control_valid_utf8_bom_skill_loads(tmp_path):
    raw = b"\xef\xbb\xbf" + json.dumps(_valid_skill("bom-skill")).encode("utf-8")
    (tmp_path / "bom-skill.json").write_bytes(raw)
    registry = SkillRegistry.from_dir(tmp_path)
    assert [item["name"] for item in registry.list()] == ["bom-skill"]
    assert registry.match("bom skill")["name"] == "bom-skill"


def test_control_malformed_json_still_raises_skill_error(tmp_path):
    (tmp_path / "bad.json").write_text("{not json", encoding="utf-8")
    with pytest.raises(SkillError, match="bad.json"):
        SkillRegistry.from_dir(tmp_path)


def test_control_missing_directory_is_empty_registry(tmp_path):
    registry = SkillRegistry.from_dir(tmp_path / "missing")
    assert registry.list() == []


def test_control_invalid_skill_fields_still_raise_skill_error(tmp_path):
    (tmp_path / "bad.json").write_text(
        json.dumps({"name": 123, "triggers": ["bad"], "prompt": "p"}),
        encoding="utf-8")
    with pytest.raises(SkillError):
        SkillRegistry.from_dir(tmp_path)


def test_control_cli_validate_valid_skill_exits_zero(tmp_path, capsys):
    (tmp_path / "ok.json").write_text(
        json.dumps(_valid_skill("ok-skill")), encoding="utf-8")
    assert main(["--dir", str(tmp_path), "validate"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is True
    assert payload["skills"] == 1
