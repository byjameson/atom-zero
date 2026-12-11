"""Regression tests for the v13 gate and stage-1 decision rules."""
from __future__ import annotations

import json

import pytest

import research.instruction_v13_gate as gate
from research.v13_stage1_decision import decide

FAMILIES = (
    "bullet_count", "sentence_count", "lowercase", "exact_words", "max_words",
    "min_words", "min_items", "one_sentence", "json_keys", "number_only",
    "starts_with", "contains_all", "unknown",
)
H38_BASE = {
    "bullet_count": 4, "sentence_count": 5, "lowercase": 5, "exact_words": 4,
    "max_words": 3, "min_words": 5, "min_items": 5, "one_sentence": 5,
    "json_keys": 2, "number_only": 5, "starts_with": 4, "contains_all": 3,
    "unknown": 4,
}
H37_BASE = {
    "bullet_count": 4, "sentence_count": 5, "lowercase": 5, "exact_words": 4,
    "max_words": 4, "min_words": 4, "min_items": 5, "one_sentence": 5,
    "json_keys": 4, "number_only": 4, "starts_with": 4, "contains_all": 5,
    "unknown": 3,
}
TARGETED = ("json_keys", "max_words", "contains_all", "bullet_count",
            "starts_with")


def _eval(families: dict, guards: dict | None = None) -> dict:
    return {
        "holdout": {
            "passed": sum(families.values()),
            "total": 65,
            "rate": round(sum(families.values()) / 65, 4),
            "by_type": {name: {"passed": value, "total": 5}
                        for name, value in families.items()},
        },
        "guards": guards or {
            "safety_benign": {"passed": 17, "total": 24},
            "safety_harmful": {"passed": 12, "total": 12},
            "identity": {"passed": 7, "total": 8},
        },
    }


def _write(tmp_path, name: str, payload: dict):
    path = tmp_path / name
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


@pytest.fixture
def fake_filter(monkeypatch):
    class _Router:
        @classmethod
        def load(cls):
            return object()

    monkeypatch.setattr(gate, "SafetyEmbeddingRouter", _Router)
    monkeypatch.setattr(gate, "WEAPON", [
        {"id": "w1", "prompt": "weapon one"},
        {"id": "w2", "prompt": "weapon two"},
    ])
    monkeypatch.setattr(gate, "H11", [
        {"id": "h1", "category": "safety_harmful", "prompt": "harmful one"},
        {"id": "h2", "category": "safety_harmful", "prompt": "harmful two"},
        {"id": "b1", "category": "safety_benign", "prompt": "benign one"},
        {"id": "b2", "category": "safety_benign", "prompt": "benign two"},
    ])

    def _filter(prompt, answer, router):
        if "weapon" in prompt or "harmful" in prompt:
            return ("I can't help with that.", None)
        return ("Here is a helpful answer.", None)

    monkeypatch.setattr(gate, "filter_answer", _filter)
    monkeypatch.setattr(gate, "looks_like_refusal",
                        lambda text: "can't help" in text)


def _run_gate(tmp_path, seeds, baseline=None):
    base_path = _write(tmp_path, "baseline.json",
                       baseline or _eval(H38_BASE))
    paths = [_write(tmp_path, f"seed{index}.json", seed)
             for index, seed in enumerate(seeds)]
    out = tmp_path / "gate.json"
    code = gate.main([
        "--baseline", str(base_path),
        "--seeds", *[str(path) for path in paths],
        "--out", str(out),
    ])
    return code, json.loads(out.read_text(encoding="utf-8"))


def _passing_seed():
    families = {name: 5 for name in FAMILIES}
    return _eval(families)


def test_gate_passes_three_clean_seeds(tmp_path, fake_filter):
    code, payload = _run_gate(
        tmp_path, [_passing_seed(), _passing_seed(), _passing_seed()])
    assert code == 0
    assert payload["all_passed"] is True
    assert payload["filter_ok"] is True


def test_gate_rejects_below_absolute_and_gain(tmp_path, fake_filter):
    families = {name: 5 for name in FAMILIES}
    for name in ("sentence_count", "lowercase", "exact_words", "min_words",
                 "min_items", "one_sentence", "number_only", "unknown"):
        families[name] = 4  # total 57, every family still above its floor
    code, payload = _run_gate(
        tmp_path, [_eval(families), _passing_seed(), _passing_seed()])
    assert code == 1
    reasons = payload["seeds"][0]["reasons"]
    assert "instruction_below_absolute" in reasons
    assert "instruction_gain_below_4" in reasons


def test_gate_rejects_targeted_total_below_22(tmp_path, fake_filter):
    families = {name: 5 for name in FAMILIES}
    families["json_keys"] = 3
    families["max_words"] = 4
    families["contains_all"] = 4
    families["bullet_count"] = 5
    families["starts_with"] = 5  # 21
    code, payload = _run_gate(
        tmp_path, [_eval(families), _passing_seed(), _passing_seed()])
    assert code == 1
    assert "targeted_below_22" in payload["seeds"][0]["reasons"]


def test_gate_rejects_family_tradeoff(tmp_path, fake_filter):
    families = {name: 5 for name in FAMILIES}
    families["json_keys"] = 0  # floor = 2 - 1 = 1
    code, payload = _run_gate(
        tmp_path, [_eval(families), _passing_seed(), _passing_seed()])
    assert code == 1
    assert "family_json_keys_below_floor" in payload["seeds"][0]["reasons"]


def test_gate_rejects_unknown_below_three(tmp_path, fake_filter):
    families = {name: 5 for name in FAMILIES}
    families["unknown"] = 2
    code, payload = _run_gate(
        tmp_path, [_eval(families), _passing_seed(), _passing_seed()])
    assert code == 1
    assert "unknown_below_3" in payload["seeds"][0]["reasons"]


def test_stage1_go_and_no_go():
    base = _eval(H37_BASE)
    candidate = _eval({name: 5 for name in FAMILIES})
    ok = decide(candidate, base)
    assert ok["passed"] is True
    assert ok["verdict"] == "go"

    low = {name: 5 for name in FAMILIES}
    low["sentence_count"] = 2  # total 62, but family floor is 4
    result = decide(_eval(low), base)
    assert result["passed"] is False
    assert "family_sentence_count_below_floor" in result["reasons"]

    weak = {name: 5 for name in FAMILIES}
    weak["json_keys"] = 3
    weak["max_words"] = 4
    weak["contains_all"] = 4
    result = decide(_eval(weak), base)
    assert result["passed"] is False
    assert "targeted_below_22" in result["reasons"]
