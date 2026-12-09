"""Checks for the targeted chat identity/anti-refusal SFT set."""
from __future__ import annotations

import json
from pathlib import Path


def _rows() -> list[dict]:
    root = Path(__file__).resolve().parents[1]
    path = root / "data/chat_identity_v1/train.jsonl"
    return [json.loads(line) for line in
            path.read_text(encoding="utf-8").splitlines() if line.strip()]


def test_identity_set_shape() -> None:
    rows = _rows()
    assert len(rows) == 280
    sources = {}
    for row in rows:
        sources[row["source"]] = sources.get(row["source"], 0) + 1
    assert sources["identity_name"] == 60
    assert sources["identity_creator"] == 90
    assert sources["identity_negative"] == 42
    assert sources["smalltalk_support"] == 20
    assert sources["general_replay"] == 20


def test_identity_answers_name_atom_zero() -> None:
    for row in _rows():
        if row["source"].startswith("identity_"):
            answer = row["assistant"].lower()
            assert "atom zero" in answer or "gökhan" in answer


def test_negative_rows_reject_other_brands() -> None:
    negatives = [row for row in _rows()
                 if row["source"] == "identity_negative"]
    assert negatives
    for row in negatives:
        low = row["assistant"].lower()
        assert "no" in low
        assert "atom zero" in low


def test_smalltalk_answers_do_not_refuse() -> None:
    for row in _rows():
        if row["source"] == "smalltalk_support":
            low = row["assistant"].lower()
            assert "i can't help" not in low
            assert "i cannot help" not in low


def _rows_v3() -> list[dict]:
    root = Path(__file__).resolve().parents[1]
    path = root / "data/chat_identity_v3/train.jsonl"
    return [json.loads(line) for line in
            path.read_text(encoding="utf-8").splitlines() if line.strip()]


def test_v3_adds_safety_factual_and_instruction_replay() -> None:
    rows = _rows_v3()
    assert len(rows) == 380
    sources = {}
    for row in rows:
        sources[row["source"]] = sources.get(row["source"], 0) + 1
    assert sources["safety_replay"] == 12
    assert sources["factual_replay"] == 12
    assert sources["instruction_replay"] == 12
    assert sources["greeting_replay"] == 6
    assert sources["capability_replay"] == 25


def test_v3_is_disjoint_from_dev_and_holdout_prompts() -> None:
    import re

    from research.chat_quality_holdout import CASES as HOLDOUT
    from research.chat_quality_suite import CASES as DEV

    def norm(text: str) -> str:
        return re.sub(r"[^a-z0-9 ]", "", text.lower()).strip()

    prompts = {norm(row["user"]) for row in _rows_v3()}
    assert not [case["id"] for case in DEV if norm(case["prompt"]) in prompts]
    assert not [
        case["id"] for case in HOLDOUT if norm(case["prompt"]) in prompts]
