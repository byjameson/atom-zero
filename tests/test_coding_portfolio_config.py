"""Release-candidate checks for the six-model coding portfolio."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pytest

from research.portfolio_runner import DEFAULT_CANDIDATES, _parse_candidate

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs" / "coding_portfolio.json"
EXPECTED = ["base", "lora_v1", "lora_v2", "distill_v3",
            "distill_v4_pilot", "distill_v4_full"]


def test_config_has_six_unique_candidates():
    data = json.loads(CONFIG.read_text(encoding="utf-8"))
    labels = [item["label"] for item in data["candidates"]]
    assert labels == EXPECTED
    assert len(labels) == len(set(labels))
    assert data["base"] == "byjameson/atom-zero-1.5b"
    for item in data["candidates"]:
        assert "adapter" in item
        assert isinstance(item["label"], str) and item["label"]


def test_config_records_the_agent_gate():
    data = json.loads(CONFIG.read_text(encoding="utf-8"))
    gate = data["measured"]["agent_gate"]
    assert gate["train"]["pass_at_k"] == 3
    assert gate["holdout"]["pass_at_k"] == 3
    assert gate["fresh"]["pass_at_k"] == 6


def test_runner_candidate_parser():
    assert _parse_candidate("v1=/models/v1") == ("v1", "/models/v1")
    assert _parse_candidate("base=") == ("base", "")
    assert ("base", "") in DEFAULT_CANDIDATES
    with pytest.raises(argparse.ArgumentTypeError):
        _parse_candidate("missing-equals")
