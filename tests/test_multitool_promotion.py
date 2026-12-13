"""Promotion and product-sync tests for the multi-tool stage."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from atomzero.tool_registry import ToolRegistry, code_sha256
from research.promote_multitool import main as promote
from research.sync_accepted_tools import main as sync
from research.tool_adapter_v26 import TIME_CODES
from research.tool_adapter_v26_dates import DATE_CODES


def make_entry(name: str, code: str, stage: str, function: str,
               holdout: str, domain: str = "time") -> dict:
    return {
        "name": name,
        "version": 1,
        "description": "test",
        "code": code,
        "triggers": [],
        "tests": {},
        "provenance": {
            "stage": stage,
            "adapter": "test",
            "adapter_sha256": "adapter-sha",
            "train_mix_sha256": "train-sha",
            "domain": domain,
            "function": function,
            "holdout": holdout,
        },
        "status": "accepted",
    }


def passing_gate(time_code: str, date_code: str) -> dict:
    return {
        "all_passed": True,
        "stage": "multi-tool-adapter",
        "adapter_sha256": "adapter-sha",
        "train_mix_sha256": "train-sha",
        "domains": {
            "time": {"accepted": True,
                     "registry": {"code_sha256": code_sha256(time_code)}},
            "date": {"accepted": True,
                     "registry": {"code_sha256": code_sha256(date_code)}},
        },
    }


def test_promotion_archives_old_and_syncs_canonical(tmp_path):
    source = ToolRegistry.from_dir(tmp_path / "source")
    source.save(make_entry("multi_time_add_minutes", TIME_CODES[0],
                           "multi-tool-adapter", "add_minutes", "holdout19"))
    source.save(make_entry("multi_date_weekday", DATE_CODES[0],
                           "multi-tool-adapter", "weekday_of", "holdout20",
                           domain="date"))

    target = ToolRegistry.from_dir(tmp_path / "target")
    target.save(make_entry("time_add_minutes", TIME_CODES[1],
                           "tool-adapter", "add_minutes", "holdout17"))
    target.save(make_entry("date_weekday", DATE_CODES[1],
                           "tool-adapter", "weekday_of", "holdout18",
                           domain="date"))

    gate = tmp_path / "gate.json"
    gate.write_text(json.dumps(passing_gate(TIME_CODES[0], DATE_CODES[0])),
                    encoding="utf-8")
    assert promote(["--source", str(tmp_path / "source"),
                    "--target", str(tmp_path / "target"),
                    "--gate", str(gate)]) == 0
    registry = ToolRegistry.from_dir(tmp_path / "target")
    time_entry = registry.get("time_add_minutes")
    date_entry = registry.get("date_weekday")
    assert time_entry["version"] == 3
    assert date_entry["version"] == 3
    assert time_entry["code"] == TIME_CODES[0]
    assert date_entry["code"] == DATE_CODES[0]
    assert time_entry["provenance"]["stage"] == "multi-tool-adapter"
    assert date_entry["provenance"]["stage"] == "multi-tool-adapter"
    assert registry.get("time_add_minutes_tool_adapter") is not None
    assert registry.get("date_weekday_tool_adapter") is not None

    out = tmp_path / "accepted_tools.json"
    assert sync(["--registry", str(tmp_path / "target"),
                 "--out", str(out)]) == 0
    payload = json.loads(out.read_text(encoding="utf-8"))
    names = {tool["name"] for tool in payload["tools"]}
    assert names == {"time_add_minutes", "date_weekday"}
    stages = {tool["provenance"]["stage"] for tool in payload["tools"]}
    assert stages == {"multi-tool-adapter"}


def test_promotion_refuses_failed_gate(tmp_path):
    target = ToolRegistry.from_dir(tmp_path / "target")
    target.save(make_entry("time_add_minutes", TIME_CODES[1],
                           "tool-adapter", "add_minutes", "holdout17"))
    gate = tmp_path / "gate.json"
    gate.write_text(json.dumps({"all_passed": False,
                                "stage": "multi-tool-adapter"}),
                    encoding="utf-8")
    with pytest.raises(SystemExit):
        promote(["--source", str(tmp_path / "source"),
                 "--target", str(tmp_path / "target"),
                 "--gate", str(gate)])
    registry = ToolRegistry.from_dir(tmp_path / "target")
    assert registry.get("time_add_minutes")["code"] == TIME_CODES[1]


def test_promotion_validates_all_entries_before_writing(tmp_path):
    source = ToolRegistry.from_dir(tmp_path / "source")
    source.save(make_entry("multi_time_add_minutes", TIME_CODES[0],
                           "multi-tool-adapter", "add_minutes", "holdout19"))
    target = ToolRegistry.from_dir(tmp_path / "target")
    target.save(make_entry("time_add_minutes", TIME_CODES[1],
                           "tool-adapter", "add_minutes", "holdout17"))
    gate = tmp_path / "gate.json"
    gate.write_text(json.dumps(passing_gate(TIME_CODES[0], DATE_CODES[0])),
                    encoding="utf-8")
    with pytest.raises(SystemExit):
        promote(["--source", str(tmp_path / "source"),
                 "--target", str(tmp_path / "target"),
                 "--gate", str(gate)])
    registry = ToolRegistry.from_dir(tmp_path / "target")
    assert registry.get("time_add_minutes")["code"] == TIME_CODES[1]
    assert registry.get("date_weekday") is None


def test_promotion_rejects_gate_bound_to_other_code(tmp_path):
    source = ToolRegistry.from_dir(tmp_path / "source")
    source.save(make_entry("multi_time_add_minutes", TIME_CODES[0],
                           "multi-tool-adapter", "add_minutes", "holdout19"))
    source.save(make_entry("multi_date_weekday", DATE_CODES[0],
                           "multi-tool-adapter", "weekday_of", "holdout20",
                           domain="date"))
    target = ToolRegistry.from_dir(tmp_path / "target")
    gate = tmp_path / "gate.json"
    gate.write_text(json.dumps(passing_gate(TIME_CODES[1], DATE_CODES[0])),
                    encoding="utf-8")
    with pytest.raises(SystemExit):
        promote(["--source", str(tmp_path / "source"),
                 "--target", str(tmp_path / "target"),
                 "--gate", str(gate)])
    assert ToolRegistry.from_dir(tmp_path / "target").get(
        "time_add_minutes") is None
