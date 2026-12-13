"""Promotion and product-sync tests for the three-domain stage."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from atomzero.tool_registry import ToolRegistry, code_sha256
from research.promote_threedomain import main as promote
from research.sync_accepted_tools import main as sync
from research.tool_adapter_v26 import TIME_CODES
from research.tool_adapter_v26_dates import DATE_CODES
from research.tool_adapter_v26_threedomain import GCD_CODES


def make_entry(name: str, code: str, stage: str, function: str,
               domain: str, holdout: str) -> dict:
    return {
        "name": name, "version": 1, "description": "test", "code": code,
        "triggers": [], "tests": {},
        "provenance": {
            "stage": stage, "adapter": "test",
            "adapter_sha256": "adapter-sha",
            "train_mix_sha256": "train-sha",
            "domain": domain, "function": function, "holdout": holdout,
        },
        "status": "accepted",
    }


def passing_gate() -> dict:
    return {
        "all_passed": True, "stage": "three-domain-adapter",
        "adapter_sha256": "adapter-sha",
        "train_mix_sha256": "train-sha",
        "domains": {
            "time": {"accepted": True,
                     "registry": {"code_sha256": code_sha256(TIME_CODES[0])}},
            "date": {"accepted": True,
                     "registry": {"code_sha256": code_sha256(DATE_CODES[0])}},
            "gcd": {"accepted": True,
                    "registry": {"code_sha256": code_sha256(GCD_CODES[0])}},
        },
    }


def test_three_domain_promotion_and_sync(tmp_path):
    source = ToolRegistry.from_dir(tmp_path / "source")
    source.save(make_entry("tri_time_add_minutes", TIME_CODES[0],
                           "three-domain-adapter", "add_minutes", "time",
                           "holdout19"))
    source.save(make_entry("tri_date_weekday", DATE_CODES[0],
                           "three-domain-adapter", "weekday_of", "date",
                           "holdout20"))
    source.save(make_entry("tri_gcd_integer", GCD_CODES[0],
                           "three-domain-adapter", "gcd", "gcd",
                           "holdout21"))
    target = ToolRegistry.from_dir(tmp_path / "target")
    target.save(make_entry("time_add_minutes", TIME_CODES[1],
                           "multi-tool-adapter", "add_minutes", "time",
                           "holdout19"))
    target.save(make_entry("date_weekday", DATE_CODES[1],
                           "multi-tool-adapter", "weekday_of", "date",
                           "holdout20"))
    gate = tmp_path / "gate.json"
    gate.write_text(json.dumps(passing_gate()), encoding="utf-8")
    assert promote(["--source", str(tmp_path / "source"),
                    "--target", str(tmp_path / "target"),
                    "--gate", str(gate)]) == 0
    registry = ToolRegistry.from_dir(tmp_path / "target")
    for name, code in (("time_add_minutes", TIME_CODES[0]),
                       ("date_weekday", DATE_CODES[0]),
                       ("gcd_integer", GCD_CODES[0])):
        entry = registry.get(name)
        assert entry["version"] == 4
        assert entry["code"] == code
        assert entry["provenance"]["stage"] == "three-domain-adapter"
    assert registry.get("time_add_minutes_multitool") is not None
    assert registry.get("date_weekday_multitool") is not None

    out = tmp_path / "accepted_tools.json"
    assert sync(["--registry", str(tmp_path / "target"),
                 "--out", str(out)]) == 0
    payload = json.loads(out.read_text(encoding="utf-8"))
    names = {tool["name"] for tool in payload["tools"]}
    assert names == {"time_add_minutes", "date_weekday", "gcd_integer"}
    assert {tool["version"] for tool in payload["tools"]} == {4}


def test_three_domain_promotion_refuses_wrong_gate(tmp_path):
    source = ToolRegistry.from_dir(tmp_path / "source")
    source.save(make_entry("tri_time_add_minutes", TIME_CODES[0],
                           "three-domain-adapter", "add_minutes", "time",
                           "holdout19"))
    source.save(make_entry("tri_date_weekday", DATE_CODES[0],
                           "three-domain-adapter", "weekday_of", "date",
                           "holdout20"))
    source.save(make_entry("tri_gcd_integer", GCD_CODES[0],
                           "three-domain-adapter", "gcd", "gcd",
                           "holdout21"))
    target = ToolRegistry.from_dir(tmp_path / "target")
    gate = tmp_path / "gate.json"
    payload = passing_gate()
    payload["domains"]["gcd"]["registry"]["code_sha256"] = code_sha256(
        GCD_CODES[1])
    gate.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(SystemExit):
        promote(["--source", str(tmp_path / "source"),
                 "--target", str(tmp_path / "target"),
                 "--gate", str(gate)])
    assert ToolRegistry.from_dir(tmp_path / "target").get(
        "time_add_minutes") is None
