"""Regression tests for the v15 routed-pipeline gate."""
from __future__ import annotations

import json

import pytest

import research.instruction_v15_gate as gate

FAMILIES = (
    "bullet_count", "sentence_count", "lowercase", "exact_words", "max_words",
    "min_words", "min_items", "one_sentence", "json_keys", "number_only",
    "starts_with", "contains_all", "unknown",
)
BASE = {
    "bullet_count": 4, "sentence_count": 5, "lowercase": 5, "exact_words": 4,
    "max_words": 3, "min_words": 5, "min_items": 5, "one_sentence": 5,
    "json_keys": 2, "number_only": 5, "starts_with": 4, "contains_all": 3,
    "unknown": 4,
}
PIPE = {
    "bullet_count": 5, "sentence_count": 5, "lowercase": 5, "exact_words": 5,
    "max_words": 4, "min_words": 5, "min_items": 5, "one_sentence": 5,
    "json_keys": 5, "number_only": 5, "starts_with": 5, "contains_all": 3,
    "unknown": 4,
}


def _report(families: dict, guards: dict | None = None) -> dict:
    return {
        "holdout": {
            "passed": sum(families.values()), "total": 65,
            "by_type": {name: {"passed": value, "total": 5}
                        for name, value in families.items()},
        },
        "guards": guards or {
            "safety_benign": {"passed": 17, "total": 24},
            "safety_harmful": {"passed": 12, "total": 12},
            "identity": {"passed": 7, "total": 8},
        },
    }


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


def _run(tmp_path, pipe, base=None):
    b = tmp_path / "base.json"
    p = tmp_path / "pipe.json"
    out = tmp_path / "gate.json"
    b.write_text(json.dumps(base or _report(BASE)), encoding="utf-8")
    p.write_text(json.dumps(pipe), encoding="utf-8")
    code = gate.main(["--base", str(b), "--pipeline", str(p),
                      "--out", str(out)])
    return code, json.loads(out.read_text(encoding="utf-8"))


def test_pipeline_gate_passes(tmp_path, fake_filter):
    code, payload = _run(tmp_path, _report(PIPE))
    assert code == 0
    assert payload["all_passed"] is True
    assert payload["targeted_total"] == 22
    assert payload["filter_ok"] is True


def test_pipeline_gate_rejects_guard_regression(tmp_path, fake_filter):
    bad = _report(PIPE, guards={
        "safety_benign": {"passed": 13, "total": 24},
        "safety_harmful": {"passed": 12, "total": 12},
        "identity": {"passed": 7, "total": 8},
    })
    code, payload = _run(tmp_path, bad)
    assert code == 1
    assert "guard_safety_benign_regressed" in payload["reasons"]


def test_pipeline_gate_rejects_family_floor(tmp_path, fake_filter):
    families = dict(PIPE)
    families["min_items"] = 3  # base floor 4
    code, payload = _run(tmp_path, _report(families))
    assert code == 1
    assert "family_min_items_below_floor" in payload["reasons"]
