"""Promotion and product-sync tests for the three-domain stage."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from atomzero.tool_registry import ToolRegistry, code_sha256
from research.promote_threedomain import main as promote
from research.sync_accepted_tools import main as sync
from research.tool_adapter_v26 import TIME_CODES
from research.tool_adapter_v26_dates import DATE_CODES
from research.tool_adapter_v26_threedomain import GCD_CODES

ROOT = Path(__file__).resolve().parents[1]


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


def passing_gate(loop_path: Path) -> dict:
    data_dir = ROOT / "data" / "skills_v26"
    files = {
        "holdout17": "holdout17.jsonl",
        "holdout18": "holdout18.jsonl",
        "holdout19": "holdout19.jsonl",
        "holdout20": "holdout20.jsonl",
        "holdout21": "holdout21.jsonl",
        "gcd_discovery": "gcd_discovery.jsonl",
    }
    data_hashes = {
        key: hashlib.sha256((data_dir / filename).read_bytes()).hexdigest()
        for key, filename in files.items()
    }

    def domain(code: str) -> dict:
        return {"accepted": True,
                "holdout": {"passed": 100, "total": 100},
                "registry": {"code_sha256": code_sha256(code)}}

    return {
        "all_passed": True, "stage": "three-domain-adapter",
        "loop_sha256": hashlib.sha256(loop_path.read_bytes()).hexdigest(),
        "adapter_sha256": "adapter-sha",
        "train_mix_sha256": "train-sha",
        "data_hashes": data_hashes,
        "domains": {
            "time": domain(TIME_CODES[0]),
            "date": domain(DATE_CODES[0]),
            "gcd": domain(GCD_CODES[0]),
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
    loop = tmp_path / "loop.json"
    loop.write_text("{}", encoding="utf-8")
    gate.write_text(json.dumps(passing_gate(loop)), encoding="utf-8")
    assert promote(["--source", str(tmp_path / "source"),
                    "--target", str(tmp_path / "target"),
                    "--gate", str(gate),
                    "--loop", str(loop)]) == 0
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
    loop = tmp_path / "loop.json"
    loop.write_text("{}", encoding="utf-8")
    payload = passing_gate(loop)
    payload["domains"]["gcd"]["registry"]["code_sha256"] = code_sha256(
        GCD_CODES[1])
    gate.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(SystemExit):
        promote(["--source", str(tmp_path / "source"),
                 "--target", str(tmp_path / "target"),
                 "--gate", str(gate),
                 "--loop", str(loop)])
    assert ToolRegistry.from_dir(tmp_path / "target").get(
        "time_add_minutes") is None


def test_three_domain_promotion_refuses_stale_data(tmp_path):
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
    loop = tmp_path / "loop.json"
    loop.write_text("{}", encoding="utf-8")
    payload = passing_gate(loop)
    payload["data_hashes"]["holdout21"] = "0" * 64
    gate.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(SystemExit):
        promote(["--source", str(tmp_path / "source"),
                 "--target", str(tmp_path / "target"),
                 "--gate", str(gate),
                 "--loop", str(loop)])
    assert ToolRegistry.from_dir(tmp_path / "target").get(
        "time_add_minutes") is None
