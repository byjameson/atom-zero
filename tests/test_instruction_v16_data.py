"""Integrity checks for the v16 hard-format specialist mix."""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path

from research import check_instruction_v16_mix
from research.instruction_rejection import check_reply, words

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "instruction_rejection_v16"
MIX = DATA / "train_mix.jsonl"
MANIFEST = DATA / "manifest.json"
BUILDER = ROOT / "research" / "build_instruction_v16_data.py"
FAMILIES = ("min_words", "number_only", "starts_with")


def _rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(
        encoding="utf-8").splitlines() if line.strip()]


def _sha256_lf(path: Path) -> str:
    return hashlib.sha256(
        path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def test_mix_passes_checker():
    assert check_instruction_v16_mix.main() == 0


def test_manifest_sha_counts_and_builder():
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    digest = hashlib.sha256(MIX.read_bytes()).hexdigest()
    assert digest == manifest["sha256"] == _sha256_lf(MIX)
    assert manifest["total"] == manifest["rows"] == 1200
    assert manifest["by_family"] == {
        "min_words": 400, "number_only": 400, "starts_with": 400}
    assert manifest["by_source"] == {"v16_hard": 1200}
    assert manifest["unique_prompts"] == 1200
    assert manifest["builder_sha256"] == _sha256_lf(BUILDER)
    assert manifest["line_endings"] == "LF"


def test_rows_are_lf_and_schema_is_exact():
    raw = MIX.read_bytes()
    assert b"\r" not in raw
    rows = _rows(MIX)
    assert len(rows) == 1200
    assert Counter(row["type"] for row in rows) == {
        "min_words": 400, "number_only": 400, "starts_with": 400}
    for row in rows:
        assert set(row) == {"messages", "type", "check", "source"}
        assert row["source"] == "v16_hard"
        assert [message["role"] for message in row["messages"]] == [
            "user", "assistant"]


def test_unique_answers_per_family():
    rows = _rows(MIX)
    for family in FAMILIES:
        answers = {row["messages"][1]["content"] for row in rows
                   if row["type"] == family}
        assert len(answers) >= 300, (family, len(answers))
        assert len(answers) == 400, (family, len(answers))


def test_sample_answers_pass_check_reply():
    rows = _rows(MIX)
    samples = []
    for family in FAMILIES:
        family_rows = [row for row in rows if row["type"] == family]
        samples.extend(family_rows[index]
                       for index in range(0, len(family_rows), 80))
    assert len(samples) == 15
    for row in samples:
        ok, note = check_reply(
            {"type": row["type"], "check": row["check"]},
            row["messages"][1]["content"])
        assert ok, (row["type"], note)


def test_min_words_samples_are_40_to_75_words():
    rows = _rows(MIX)
    min_rows = [row for row in rows if row["type"] == "min_words"]
    assert len(min_rows) == 400
    for row in min_rows[::40]:
        answer = row["messages"][1]["content"]
        length = len(words(answer))
        assert 40 <= length <= 75, length
        assert 40 <= len(answer.split()) <= 75, len(answer.split())
        assert length >= row["check"]["min_words"]


def test_manifest_jaccard_target():
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    assert manifest["jaccard_limit"] == 0.70
    assert manifest["build_jaccard_limit"] == 0.65
    assert manifest["jaccard_failures"] == 0
    assert manifest["max_jaccard"] < 0.65
    assert all(score < 0.65
               for score in manifest["family_max_jaccard"].values())
