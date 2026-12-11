"""Integrity checks for the frozen v14 mix."""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path

from research import check_instruction_v14_mix

ROOT = Path(__file__).resolve().parents[1]
MIX = ROOT / "data" / "instruction_rejection_v14" / "train_mix.jsonl"
MANIFEST = ROOT / "data" / "instruction_rejection_v14" / "manifest.json"
V13 = ROOT / "data" / "instruction_rejection_v13" / "train_mix.jsonl"
EXPECTED_SHA = "b099c38b3e1bee069c579a8d184a3ce25c9bb01575c7101056a93ad6214497ee"


def _rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(
        encoding="utf-8").splitlines() if line.strip()]


def test_mix_passes_checker():
    assert check_instruction_v14_mix.main() == 0


def test_manifest_and_prefix():
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    digest = hashlib.sha256(MIX.read_bytes()).hexdigest()
    assert digest == manifest["sha256"] == EXPECTED_SHA
    assert manifest["total"] == 5886
    assert manifest["replay_rows"] == 1169
    rows = _rows(MIX)
    assert rows[:4717] == _rows(V13)


def test_replay_sources_and_counts():
    rows = _rows(MIX)
    replay = rows[4717:]
    counts = Counter(row["source"] for row in replay)
    assert counts == {"v14_replay": 769, "v14_safety_replay": 400}
    families = Counter(row.get("type") for row in replay
                       if row["source"] == "v14_replay")
    assert families["sentence_count"] == 200
    assert families["min_items"] == 85
    assert families["one_sentence"] == 200
    assert families["number_only"] == 101
    assert families["exact_words"] == 183
