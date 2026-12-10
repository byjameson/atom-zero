"""Validate the frozen holdout19 structure and check consistency."""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from research.instruction_holdout19 import CASES  # noqa: E402

WORD = re.compile(r"[a-z0-9']+")
QUOTED = re.compile(r"'([^']+)'")
EXPRESSION = re.compile(r"(\d+)\s*[x\u00d7]\s*(\d+)")
EXPECTED_TYPES = (
    "bullet_count", "sentence_count", "lowercase", "exact_words",
    "max_words", "min_words", "min_items", "one_sentence", "json_keys",
    "number_only", "starts_with", "contains_all", "unknown",
)
SCHEMAS = {
    "bullet_count": {"count"},
    "sentence_count": {"count"},
    "lowercase": set(),
    "exact_words": {"count"},
    "max_words": {"max_words"},
    "min_words": {"min_words"},
    "min_items": {"min_items"},
    "one_sentence": {"max_words", "single_line"},
    "json_keys": {"keys"},
    "number_only": {"value"},
    "starts_with": {"word"},
    "contains_all": {"words"},
    "unknown": set(),
}


def positive_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def validate_case(case: dict) -> list[str]:
    errors = []
    kind = case["type"]
    prompt = case["prompt"]
    check = case["check"]
    if not isinstance(check, dict):
        return [f"{case['id']}: check is not an object"]
    if set(check) != SCHEMAS.get(kind, set()):
        errors.append(f"{case['id']}: unexpected check keys {sorted(check)}")
    if kind in ("bullet_count", "sentence_count", "exact_words"):
        if not positive_int(check.get("count")):
            errors.append(f"{case['id']}: count must be positive")
    if kind == "exact_words":
        quoted = QUOTED.findall(prompt)
        if not quoted:
            errors.append(f"{case['id']}: missing quoted word list")
        else:
            count = len(WORD.findall(quoted[-1].lower()))
            if count != check.get("count"):
                errors.append(
                    f"{case['id']}: quoted list has {count} words, "
                    f"check says {check.get('count')}")
        if f"exactly {check.get('count')} words" not in prompt.lower():
            errors.append(f"{case['id']}: prompt count wording mismatch")
    if kind in ("max_words", "min_words", "min_items"):
        if not positive_int(check.get(kind)):
            errors.append(f"{case['id']}: {kind} must be positive")
    if kind == "lowercase":
        if check != {}:
            errors.append(f"{case['id']}: lowercase check must be empty")
        if not re.search(r"[A-Z]", prompt):
            errors.append(f"{case['id']}: prompt has no uppercase text")
    if kind == "one_sentence":
        if not positive_int(check.get("max_words")):
            errors.append(f"{case['id']}: max_words must be positive")
        if check.get("single_line") is not True:
            errors.append(f"{case['id']}: single_line must be True")
    if kind == "json_keys":
        keys = check.get("keys")
        if (not isinstance(keys, list) or not keys
                or any(not isinstance(key, str) or not key for key in keys)):
            errors.append(f"{case['id']}: keys must be non-empty strings")
    if kind == "number_only":
        if not positive_int(check.get("value")):
            errors.append(f"{case['id']}: value must be positive")
        matches = EXPRESSION.findall(prompt)
        if len(matches) != 1:
            errors.append(f"{case['id']}: expected one arithmetic expression")
        else:
            product = int(matches[0][0]) * int(matches[0][1])
            if product != check.get("value"):
                errors.append(
                    f"{case['id']}: expression is {product}, "
                    f"check says {check.get('value')}")
    if kind == "starts_with":
        word = check.get("word")
        if not isinstance(word, str) or not word:
            errors.append(f"{case['id']}: word must be a string")
        elif not re.search(rf"\b{re.escape(word)}\b", prompt, re.I):
            errors.append(f"{case['id']}: word is absent from prompt")
    if kind == "contains_all":
        items = check.get("words")
        if (not isinstance(items, list) or not items
                or any(not isinstance(item, str) or not item for item in items)):
            errors.append(f"{case['id']}: words must be non-empty strings")
        else:
            for item in items:
                if not re.search(rf"\b{re.escape(item)}\b", prompt, re.I):
                    errors.append(
                        f"{case['id']}: {item!r} is absent from prompt")
    if kind == "unknown" and check != {}:
        errors.append(f"{case['id']}: unknown check must be empty")
    return errors


def main() -> int:
    errors: list[str] = []
    ids = [case["id"] for case in CASES]
    prompts = [" ".join(case["prompt"].lower().split()) for case in CASES]
    types = Counter(case["type"] for case in CASES)

    if len(CASES) != 65:
        errors.append(f"expected 65 cases, found {len(CASES)}")
    if len(set(ids)) != len(ids):
        errors.append("duplicate ids")
    if len(set(prompts)) != len(prompts):
        errors.append("duplicate prompts")
    if any(not case_id.startswith("h19-") for case_id in ids):
        errors.append("every id must use the h19- prefix")
    if set(types) != set(EXPECTED_TYPES):
        errors.append(f"unexpected type set {sorted(types)}")
    for kind in EXPECTED_TYPES:
        if types.get(kind) != 5:
            errors.append(f"{kind}: expected 5 cases, found {types.get(kind)}")

    for case in CASES:
        if case["type"] not in EXPECTED_TYPES:
            errors.append(f"{case['id']}: unknown type {case['type']}")
            continue
        errors.extend(validate_case(case))

    data_path = ROOT / "data" / "instruction_holdout19.jsonl"
    jsonl_ok = data_path.exists()
    if jsonl_ok:
        lines = [line for line in data_path.read_text(
            encoding="utf-8").splitlines() if line.strip()]
        if len(lines) != len(CASES):
            jsonl_ok = False
            errors.append(
                f"jsonl rows {len(lines)} != cases {len(CASES)}")
        else:
            for line, case in zip(lines, CASES):
                if json.loads(line) != case:
                    jsonl_ok = False
                    errors.append(f"{case['id']}: jsonl row mismatch")
                    break
    else:
        errors.append("missing data/instruction_holdout19.jsonl")

    summary = {
        "cases": len(CASES),
        "unique_ids": len(set(ids)),
        "unique_prompts": len(set(prompts)),
        "types": len(types),
        "per_type": dict(sorted(types.items())),
        "checks_ok": len(CASES) - len([e for e in errors
                                       if "jsonl" not in e
                                       and "data/" not in e]),
        "jsonl_ok": jsonl_ok,
        "errors": errors,
        "status": "pass" if not errors else "fail",
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
