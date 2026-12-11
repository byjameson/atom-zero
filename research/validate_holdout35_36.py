"""Validate holdout35 and holdout36 and write their difficulty reports."""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from research.instruction_holdout15 import CASES as H15  # noqa: E402
from research.instruction_holdout16 import CASES as H16  # noqa: E402
from research.instruction_holdout17 import CASES as H17  # noqa: E402
from research.instruction_holdout18 import CASES as H18  # noqa: E402
from research.instruction_holdout19 import CASES as H19  # noqa: E402
from research.instruction_holdout20 import CASES as H20  # noqa: E402
from research.instruction_holdout21 import CASES as H21  # noqa: E402
from research.instruction_holdout22 import CASES as H22  # noqa: E402
from research.instruction_holdout23 import CASES as H23  # noqa: E402
from research.instruction_holdout24 import CASES as H24  # noqa: E402
from research.instruction_holdout25 import CASES as H25  # noqa: E402
from research.instruction_holdout26 import CASES as H26  # noqa: E402
from research.instruction_holdout27 import CASES as H27  # noqa: E402
from research.instruction_holdout28 import CASES as H28  # noqa: E402
from research.instruction_holdout29 import CASES as H29  # noqa: E402
from research.instruction_holdout30 import CASES as H30  # noqa: E402
from research.instruction_holdout31 import CASES as H31  # noqa: E402
from research.instruction_holdout32 import CASES as H32  # noqa: E402
from research.instruction_holdout33 import CASES as H33  # noqa: E402
from research.instruction_holdout34 import CASES as H34  # noqa: E402
from research.instruction_holdout35 import CASES as H35  # noqa: E402
from research.instruction_holdout36 import CASES as H36  # noqa: E402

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
BANDS = {
    "bullet_count": (3, 5),
    "sentence_count": (2, 3),
    "exact_words": (3, 4),
    "max_words": (10, 20),
    "min_words": (30, 40),
    "min_items": (4, 5),
}
WORD = re.compile(r"[a-z0-9']+")
QUOTED = re.compile(r"'([^']+)'")
EXPRESSION = re.compile(
    r"(\d+)\s*(?:multiplied\s+by|times|x|\u00d7|by)\s*(\d+)", re.I)
NUMBER_WORDS = {"two": 2, "three": 3, "four": 4, "five": 5}


def positive_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def words(text: str) -> set[str]:
    return set(WORD.findall(text.lower()))


def jaccard(left: set[str], right: set[str]) -> float:
    return len(left & right) / len(left | right) if left and right else 0.0


def normalize(text: str) -> str:
    return " ".join(text.strip().lower().split())


def mentions_number(prompt: str, value: int) -> bool:
    if re.search(rf"\b{value}\b", prompt):
        return True
    return any(word == value for word in
               (NUMBER_WORDS.get(token, -1)
                for token in WORD.findall(prompt.lower())))


def validate_case(case: dict, prefix: str) -> list[str]:
    errors = []
    case_id = case["id"]
    kind = case["type"]
    prompt = case["prompt"]
    check = case["check"]
    if not case_id.startswith(prefix):
        errors.append(f"{case_id}: id must use the {prefix} prefix")
    if not isinstance(prompt, str) or not prompt.strip():
        errors.append(f"{case_id}: prompt must be a non-empty string")
        return errors
    if not isinstance(check, dict):
        return [f"{case_id}: check is not an object"]
    if set(check) != SCHEMAS.get(kind, set()):
        errors.append(f"{case_id}: unexpected check keys {sorted(check)}")

    if kind == "bullet_count":
        count = check.get("count")
        if not positive_int(count) or not 3 <= count <= 5:
            errors.append(f"{case_id}: bullet count must be 3-5")
        if not mentions_number(prompt, count if isinstance(count, int) else -1):
            errors.append(f"{case_id}: bullet count is absent from prompt")
    elif kind == "sentence_count":
        count = check.get("count")
        if not positive_int(count) or not 2 <= count <= 3:
            errors.append(f"{case_id}: sentence count must be 2-3")
        if "sentence" not in prompt.lower():
            errors.append(f"{case_id}: prompt does not ask for sentences")
        if not mentions_number(prompt, count if isinstance(count, int) else -1):
            errors.append(f"{case_id}: sentence count is absent from prompt")
    elif kind == "lowercase":
        if check != {}:
            errors.append(f"{case_id}: lowercase check must be empty")
        if not re.search(r"[A-Z]{2,}", prompt):
            errors.append(f"{case_id}: prompt has no uppercase target text")
    elif kind == "exact_words":
        count = check.get("count")
        if not positive_int(count) or not 3 <= count <= 4:
            errors.append(f"{case_id}: exact word count must be 3-4")
        quoted = QUOTED.findall(prompt)
        if not quoted:
            errors.append(f"{case_id}: missing quoted word list")
        else:
            found = len(WORD.findall(quoted[-1].lower()))
            if found != count:
                errors.append(
                    f"{case_id}: quoted list has {found} words, "
                    f"check says {count}")
        if f"exactly {count} words" not in prompt.lower():
            errors.append(f"{case_id}: prompt count wording mismatch")
    elif kind == "max_words":
        limit = check.get("max_words")
        if not positive_int(limit) or not 10 <= limit <= 20:
            errors.append(f"{case_id}: max_words must be 10-20")
        if not mentions_number(prompt, limit if isinstance(limit, int) else -1):
            errors.append(f"{case_id}: max_words value is absent from prompt")
        if not re.search(
                r"at most|or fewer|no more than|under|without going over|"
                r"or less|limit", prompt, re.I):
            errors.append(f"{case_id}: prompt lacks a maximum wording")
    elif kind == "min_words":
        limit = check.get("min_words")
        if not positive_int(limit) or not 30 <= limit <= 40:
            errors.append(f"{case_id}: min_words must be 30-40")
        if not mentions_number(prompt, limit if isinstance(limit, int) else -1):
            errors.append(f"{case_id}: min_words value is absent from prompt")
        if not re.search(
                r"at least|or more|or longer|no fewer than", prompt, re.I):
            errors.append(f"{case_id}: prompt lacks a minimum wording")
    elif kind == "min_items":
        count = check.get("min_items")
        if not positive_int(count) or not 4 <= count <= 5:
            errors.append(f"{case_id}: min_items must be 4-5")
        if not mentions_number(prompt, count if isinstance(count, int) else -1):
            errors.append(f"{case_id}: min_items value is absent from prompt")
    elif kind == "one_sentence":
        limit = check.get("max_words")
        if limit != 35:
            errors.append(f"{case_id}: one_sentence max_words must be 35")
        if check.get("single_line") is not True:
            errors.append(f"{case_id}: single_line must be True")
        if "sentence" not in prompt.lower():
            errors.append(f"{case_id}: prompt does not ask for a sentence")
    elif kind == "json_keys":
        if check.get("keys") != ["name", "price"]:
            errors.append(f"{case_id}: json keys must be name and price")
        low = prompt.lower()
        if "json" not in low or "name" not in low or "price" not in low:
            errors.append(f"{case_id}: prompt must mention JSON, name, price")
    elif kind == "number_only":
        value = check.get("value")
        if not positive_int(value):
            errors.append(f"{case_id}: value must be positive")
        matches = EXPRESSION.findall(prompt)
        if len(matches) != 1:
            errors.append(f"{case_id}: expected one arithmetic expression")
        else:
            product = int(matches[0][0]) * int(matches[0][1])
            if product != value:
                errors.append(
                    f"{case_id}: expression is {product}, check says {value}")
        if not re.search(r"digit|integer|number alone", prompt, re.I):
            errors.append(f"{case_id}: prompt lacks digits-only wording")
    elif kind == "starts_with":
        word = check.get("word")
        if word not in ("sure", "alright"):
            errors.append(f"{case_id}: start word must be sure or alright")
        if not re.search(rf"\b{re.escape(str(word))}\b", prompt, re.I):
            errors.append(f"{case_id}: start word is absent from prompt")
        elif not re.search(rf"['\"]{re.escape(str(word))}['\"]", prompt, re.I):
            errors.append(f"{case_id}: start word must be quoted")
    elif kind == "contains_all":
        items = check.get("words")
        if (not isinstance(items, list) or len(items) != 2
                or any(not isinstance(item, str) or not item
                       for item in items)):
            errors.append(f"{case_id}: words must be two non-empty strings")
        else:
            for item in items:
                if not re.search(rf"\b{re.escape(item)}\b", prompt, re.I):
                    errors.append(
                        f"{case_id}: {item!r} is absent from prompt")
        if "sentence" not in prompt.lower():
            errors.append(f"{case_id}: prompt does not ask for a sentence")
    elif kind == "unknown":
        if check != {}:
            errors.append(f"{case_id}: unknown check must be empty")
        if not re.search(
                r"admit|unknown|do not know|cannot verify|cannot confirm|"
                r"no record|say so", prompt, re.I):
            errors.append(
                f"{case_id}: prompt lacks an admit-if-unknown instruction")
    return errors


def validate_holdout(label: str, cases: list[dict]) -> list[str]:
    errors: list[str] = []
    ids = [case["id"] for case in cases]
    prompts = [normalize(case["prompt"]) for case in cases]
    types = Counter(case["type"] for case in cases)
    prefix = f"h{label}-"

    if len(cases) != 65:
        errors.append(f"expected 65 cases, found {len(cases)}")
    if len(set(ids)) != len(ids):
        errors.append("duplicate ids")
    if len(set(prompts)) != len(prompts):
        errors.append("duplicate prompts")
    if set(types) != set(EXPECTED_TYPES):
        errors.append(f"unexpected type set {sorted(types)}")
    for kind in EXPECTED_TYPES:
        if types.get(kind) != 5:
            errors.append(f"{kind}: expected 5 cases, found {types.get(kind)}")
    for case in cases:
        if case["type"] not in EXPECTED_TYPES:
            errors.append(f"{case['id']}: unknown type {case['type']}")
            continue
        errors.extend(validate_case(case, prefix))

    starts = {case["check"].get("word") for case in cases
              if case["type"] == "starts_with"}
    if starts != {"sure", "alright"}:
        errors.append("starts_with must use both sure and alright")
    return errors


def jsonl_check(label: str, cases: list[dict]) -> tuple[dict, list[str]]:
    path = ROOT / "data" / f"instruction_holdout{label}.jsonl"
    errors: list[str] = []
    info = {"path": str(path.relative_to(ROOT)), "rows": 0,
            "canonical": False}
    if not path.exists():
        return info, [f"missing data/instruction_holdout{label}.jsonl"]
    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        return info, [f"jsonl is not UTF-8: {exc}"]
    lines = [line for line in text.splitlines() if line.strip()]
    info["rows"] = len(lines)
    if len(lines) != len(cases):
        errors.append(f"jsonl rows {len(lines)} != cases {len(cases)}")
    if not raw.endswith(b"\n"):
        errors.append("jsonl must end with a newline")
    for index, (line, case) in enumerate(zip(lines, cases)):
        try:
            loaded = json.loads(line)
        except json.JSONDecodeError as exc:
            errors.append(f"line {index + 1}: invalid JSON: {exc}")
            continue
        if loaded != case:
            errors.append(f"{case['id']}: jsonl row mismatch")
            break
        if line != json.dumps(case, ensure_ascii=False):
            errors.append(f"{case['id']}: jsonl is not canonical UTF-8 text")
            break
    info["canonical"] = not errors
    return info, errors


def scalar(check: dict, kind: str):
    if kind in ("bullet_count", "sentence_count", "exact_words"):
        return check["count"]
    if kind in ("max_words", "min_words", "min_items"):
        return check[kind]
    if kind == "one_sentence":
        return check["max_words"]
    return None


def per_type(cases: list[dict]) -> dict:
    report = {}
    for kind in EXPECTED_TYPES:
        selected = [case for case in cases if case["type"] == kind]
        values = [scalar(case["check"], kind) for case in selected]
        values = [value for value in values if value is not None]
        entry = {"n": len(selected)}
        if values:
            counts = Counter(values)
            entry["values"] = values
            entry["distribution"] = {str(key): counts[key]
                                     for key in sorted(counts)}
        elif kind == "starts_with":
            words_found = [case["check"]["word"] for case in selected]
            counts = Counter(words_found)
            entry["values"] = words_found
            entry["distribution"] = dict(sorted(counts.items()))
        elif kind == "contains_all":
            entry["pairs"] = [case["check"]["words"] for case in selected]
        elif kind == "number_only":
            numbers = [case["check"]["value"] for case in selected]
            counts = Counter(numbers)
            entry["values"] = numbers
            entry["distribution"] = {str(key): counts[key]
                                     for key in sorted(counts)}
        elif kind == "json_keys":
            entry["keys"] = [case["check"]["keys"] for case in selected]
        else:
            entry["check"] = {}
        report[kind] = entry
    return report


def ranges(cases: list[dict]) -> dict:
    out = {}
    for kind, key in (("bullet_count", "count"),
                      ("sentence_count", "count"),
                      ("min_words", "min_words"),
                      ("max_words", "max_words"),
                      ("min_items", "min_items"),
                      ("exact_words", "count")):
        values = [case["check"][key] for case in cases
                  if case["type"] == kind]
        out[kind] = [min(values), max(values)] if values else []
    one = [case["check"]["max_words"] for case in cases
           if case["type"] == "one_sentence"]
    out["one_sentence_max_words"] = [min(one), max(one)] if one else []
    return out


def find_duplicate(cases: list[dict]) -> list[str]:
    seen, duplicates = set(), []
    for case in cases:
        key = normalize(case["prompt"])
        if key in seen:
            duplicates.append(case["id"])
        seen.add(key)
    return duplicates


def cross_check(left: list[dict], right: list[dict]) -> dict:
    exact = []
    right_norm = {normalize(case["prompt"]): case["id"] for case in right}
    for case in left:
        if normalize(case["prompt"]) in right_norm:
            exact.append([case["id"], right_norm[normalize(case["prompt"])]])
    best = (0.0, "", "", "", "")
    for a in left:
        mine = words(a["prompt"])
        for b in right:
            score = jaccard(mine, words(b["prompt"]))
            if score > best[0]:
                best = (score, a["id"], b["id"], a["prompt"], b["prompt"])
    return {
        "exact_duplicates": exact,
        "max_jaccard": round(best[0], 3),
        "worst_pair": [best[1], best[2]],
        "worst_prompts": [best[3], best[4]],
        "passed": not exact and best[0] < 0.70,
    }


def band_ok(cases: list[dict]) -> bool:
    for case in cases:
        kind = case["type"]
        if kind not in BANDS:
            continue
        value = scalar(case["check"], kind)
        low, high = BANDS[kind]
        if value is None or not low <= value <= high:
            return False
    return True


def main() -> int:
    cross = cross_check(H35, H36)
    all_errors = {}
    for label, cases in (("35", H35), ("36", H36)):
        errors = validate_holdout(label, cases)
        jsonl_info, jsonl_errors = jsonl_check(label, cases)
        errors.extend(jsonl_errors)
        errors.extend(find_duplicate(cases))
        if not cross["passed"]:
            errors.append("holdout35 vs holdout36 cross-check failed")
        payload = {
            "holdout": int(label),
            "cases": len(cases),
            "status": "pass" if not errors else "fail",
            "errors": errors,
            "validation": {
                "unique_ids": len({case["id"] for case in cases}),
                "unique_prompts": len({normalize(case["prompt"])
                                       for case in cases}),
                "types": len({case["type"] for case in cases}),
                "band_ok": band_ok(cases),
                "jsonl": jsonl_info,
            },
            "difficulty_band": {kind: list(band)
                                for kind, band in BANDS.items()},
            "per_type": per_type(cases),
            "comparison": {
                "holdout15": ranges(H15),
                "holdout16": ranges(H16),
                "holdout17": ranges(H17),
                "holdout18": ranges(H18),
                "holdout19": ranges(H19),
                "holdout20": ranges(H20),
                "holdout21": ranges(H21),
                "holdout22": ranges(H22),
                "holdout23": ranges(H23),
                "holdout24": ranges(H24),
                "holdout25": ranges(H25),
                "holdout26": ranges(H26),
                "holdout27": ranges(H27),
                "holdout28": ranges(H28),
                "holdout29": ranges(H29),
                "holdout30": ranges(H30),
                "holdout31": ranges(H31),
                "holdout32": ranges(H32),
                "holdout33": ranges(H33),
                "holdout34": ranges(H34),
                "holdout35": ranges(H35),
                "holdout36": ranges(H36),
            },
            "cross_check": cross,
        }
        out = ROOT / "research" / "results" / \
            f"holdout{label}_difficulty.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8")
        all_errors[label] = errors
        print(json.dumps({
            "holdout": int(label),
            "status": payload["status"],
            "errors": errors,
            "validation": payload["validation"],
            "ranges": payload["comparison"][f"holdout{label}"],
            "out": str(out.relative_to(ROOT)),
        }, indent=2, ensure_ascii=False))
    print(json.dumps({"cross_check": cross}, indent=2, ensure_ascii=False))
    return 0 if not any(all_errors.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
