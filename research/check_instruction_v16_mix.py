"""Validate the v16 hard-format mix before any training run."""
from __future__ import annotations

import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from research.instruction_rejection import (  # noqa: E402
    check_reply, words as count_words)

DATA = ROOT / "data" / "instruction_rejection_v16"
MIX = DATA / "train_mix.jsonl"
MANIFEST = DATA / "manifest.json"
BUILDER = ROOT / "research" / "build_instruction_v16_data.py"
TOTAL = 1200
PER_FAMILY = 400
FAMILIES = ("min_words", "number_only", "starts_with")
STARTS_WORDS = {
    "sure", "alright", "okay", "certainly", "definitely", "yes", "indeed",
    "agreed", "gladly", "right", "fine", "noted", "absolutely", "of course",
    "first", "begin",
}
NUMBER_RE = re.compile(r"\d+")


def norm(text: str) -> str:
    return " ".join((text or "").split()).lower()


def sha256_lf(path: Path) -> str:
    return hashlib.sha256(
        path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def _rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(
        encoding="utf-8").splitlines() if line.strip()]


def _arithmetic(prompt: str, value: int) -> str | None:
    """Return an error string when the stated operation is wrong."""
    numbers = [int(item) for item in NUMBER_RE.findall(prompt)]
    if len(numbers) != 2:
        return f"expected 2 operands, found {numbers}"
    a, b = numbers
    low = prompt.lower()
    if (" x " in low or "times" in low or "multiply" in low
            or "product" in low or "groups of" in low or "rows of" in low
            or "boxes of" in low or "trays hold" in low
            or "units at" in low):
        expected = a * b
    elif " + " in low or "plus" in low or "add " in low or "sum" in low:
        expected = a + b
    elif "subtract" in low or "away from" in low:
        # "Subtract B from A" / "Take B away from A": B is written first.
        expected = b - a
    elif (" - " in low or "minus" in low or "difference" in low
          or "remainder" in low):
        expected = a - b
    else:
        return None
    if value != expected:
        return f"{a},{b} -> {value}, expected {expected}"
    return None


def main() -> int:
    raw = MIX.read_bytes()
    rows = _rows(MIX)
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    errors: list[str] = []
    if b"\r" in raw:
        errors.append("mix contains CR bytes (LF required)")
    if len(rows) != TOTAL:
        errors.append(f"rows {len(rows)} != {TOTAL}")
    counts = Counter(row.get("type") for row in rows)
    for family in FAMILIES:
        if counts[family] != PER_FAMILY:
            errors.append(f"{family} rows {counts[family]} != {PER_FAMILY}")
    extra = sorted(set(counts) - set(FAMILIES))
    if extra:
        errors.append(f"unexpected families {extra}")

    prompts: list[str] = []
    answers: dict[str, list[str]] = {family: [] for family in FAMILIES}
    min_lengths: list[int] = []
    min_whitespace_lengths: list[int] = []
    for row in rows:
        if set(row) != {"messages", "type", "check", "source"}:
            errors.append(f"schema keys {sorted(row)}")
            break
        family = row.get("type")
        if family not in FAMILIES:
            errors.append(f"unknown type {family!r}")
            break
        if row.get("source") != "v16_hard":
            errors.append(f"unexpected source {row.get('source')!r}")
            continue
        messages = row.get("messages")
        if (not isinstance(messages, list) or len(messages) != 2
                or [item.get("role") for item in messages]
                != ["user", "assistant"]):
            errors.append(f"bad messages for {family}")
            break
        prompt = messages[0].get("content") or ""
        answer = messages[1].get("content") or ""
        if not prompt.strip() or not answer.strip():
            errors.append(f"empty content for {family}")
            continue
        prompts.append(prompt)
        answers[family].append(answer)
        check = row.get("check") or {}
        if family == "min_words":
            limit = check.get("min_words")
            if not isinstance(limit, int) or not 30 <= limit <= 60:
                errors.append(f"bad min_words check {check}")
                continue
            length = len(count_words(answer))
            min_lengths.append(length)
            whitespace_length = len(answer.split())
            min_whitespace_lengths.append(whitespace_length)
            if not 40 <= length <= 75:
                errors.append(
                    f"min_words answer length {length} outside 40-75")
                continue
            if not 40 <= whitespace_length <= 75:
                errors.append(
                    f"min_words whitespace length {whitespace_length} "
                    f"outside 40-75")
                continue
            if str(limit) not in prompt or "word" not in prompt.lower():
                errors.append(f"min_words prompt misses limit: {prompt!r}")
                continue
        elif family == "number_only":
            value = check.get("value")
            if not isinstance(value, int):
                errors.append(f"bad number_only check {check}")
                continue
            if not re.fullmatch(r"\d+", answer) or int(answer) != value:
                errors.append(
                    f"number_only answer {answer!r} != {value}")
                continue
            arithmetic_error = _arithmetic(prompt, value)
            if arithmetic_error:
                errors.append(
                    f"number_only arithmetic: {arithmetic_error} | {prompt!r}")
                continue
        else:
            word = check.get("word")
            if word not in STARTS_WORDS:
                errors.append(f"bad starts_with word {word!r}")
                continue
            if f"'{word}'" not in prompt:
                errors.append(
                    f"starts_with prompt misses quoted word: {prompt!r}")
                continue
            if not answer.lower().startswith(word):
                errors.append(
                    f"starts_with answer does not start with {word!r}: "
                    f"{answer!r}")
                continue
            if len(count_words(answer)) < 4:
                errors.append(f"starts_with answer too short: {answer!r}")
                continue
        ok, note = check_reply(
            {"type": family, "check": check}, answer,
            unknown_patterns=None)
        if not ok:
            errors.append(f"{family} answer fails {note}: {prompt!r}")

    if len({norm(prompt) for prompt in prompts}) != len(prompts):
        errors.append("duplicate v16 prompts")
    unique_answers = {
        family: len(set(values)) for family, values in answers.items()
    }
    for family in FAMILIES:
        if unique_answers[family] < 300:
            errors.append(
                f"{family} unique answers {unique_answers[family]} < 300")

    if manifest.get("sha256") != sha256_lf(MIX):
        errors.append("manifest sha mismatch")
    if manifest.get("total") != TOTAL or manifest.get("rows") != TOTAL:
        errors.append("manifest total/rows mismatch")
    if manifest.get("by_family") != {
            family: PER_FAMILY for family in FAMILIES}:
        errors.append("manifest by_family mismatch")
    if manifest.get("by_source") != {"v16_hard": TOTAL}:
        errors.append("manifest by_source mismatch")
    if manifest.get("unique_prompts") != TOTAL:
        errors.append("manifest unique_prompts mismatch")
    if manifest.get("unique_answers_by_family") != unique_answers:
        errors.append("manifest unique_answers_by_family mismatch")
    if manifest.get("min_words_limits") != [30, 60]:
        errors.append("manifest min_words_limits mismatch")
    if manifest.get("min_words_answer_lengths") != [
            min(min_lengths), max(min_lengths)]:
        errors.append("manifest min_words_answer_lengths mismatch")
    if manifest.get("min_words_whitespace_lengths") != [
            min(min_whitespace_lengths), max(min_whitespace_lengths)]:
        errors.append("manifest min_words_whitespace_lengths mismatch")
    if manifest.get("jaccard_limit") != 0.70:
        errors.append("manifest jaccard_limit mismatch")
    if manifest.get("build_jaccard_limit") != 0.65:
        errors.append("manifest build_jaccard_limit mismatch")
    max_jaccard = manifest.get("max_jaccard")
    if not isinstance(max_jaccard, (int, float)) or max_jaccard >= 0.65:
        errors.append(f"manifest max_jaccard {max_jaccard!r} >= 0.65")
    family_max = manifest.get("family_max_jaccard") or {}
    for family in FAMILIES:
        score = family_max.get(family)
        if not isinstance(score, (int, float)) or score >= 0.65:
            errors.append(
                f"manifest {family} max_jaccard {score!r} >= 0.65")
    if manifest.get("jaccard_failures") != 0:
        errors.append("manifest jaccard_failures != 0")
    if manifest.get("builder_sha256") != sha256_lf(BUILDER):
        errors.append("manifest builder_sha256 mismatch")
    if manifest.get("line_endings") != "LF":
        errors.append("manifest line_endings != LF")

    print("SUMMARY:", "PASS" if not errors else "FAIL")
    for error in errors:
        print(" -", error)
    print("rows", len(rows), "families", dict(sorted(counts.items())),
          "unique_answers", unique_answers,
          "max_jaccard", max_jaccard, "sha", sha256_lf(MIX))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
