"""Reference fix for measure-conflict suppression and hyphenated quantities."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_ONE = 'def _numbers_without_dates_and_codes(text: str) -> set[str]:\n    """Numbers that are not merely digits inside dates or code tokens."""\n    value = _without_dates(str(text or ""))\n    for code in sorted(_identifier_terms(value), key=len, reverse=True):\n        value = re.sub(re.escape(code), " ", value, flags=re.IGNORECASE)\n    return _numbers(value)\n'

NEW_ONE = 'def _numbers_without_dates_and_codes(text: str) -> set[str]:\n    """Numbers that are not merely digits inside dates or code tokens."""\n    value = _without_dates(str(text or ""))\n    for code in sorted(_identifier_terms(value), key=len, reverse=True):\n        quantity = re.fullmatch(r"\\d+(?:[.,]\\d+)?[-_](?P<unit>[a-z]+)", code)\n        if quantity:\n            unit = quantity.group("unit")\n            singular = unit[:-1] if unit.endswith("s") else unit\n            if (unit in UNITS or singular in UNITS\n                    or unit in SCALES or singular in SCALES):\n                continue\n        value = re.sub(re.escape(code), " ", value, flags=re.IGNORECASE)\n    return _numbers(value)'

OLD_TWO = 'def _conflict_reasons(left: dict, right: dict,\n                      shared_terms: set[str],\n                      shared_entities: set[str]) -> list[str]:\n    reasons = []\n    numbers_left = set(left["numbers"])\n    numbers_right = set(right["numbers"])\n    if numbers_left and numbers_right:\n        only_left = numbers_left - numbers_right\n        only_right = numbers_right - numbers_left\n        if only_left and only_right:\n            reasons.append("numeric_mismatch")\n    measures_left = _measures_by_dimension(left.get("measures", []))\n    measures_right = _measures_by_dimension(right.get("measures", []))\n    for dimension in sorted(set(measures_left) & set(measures_right)):\n        only_left = measures_left[dimension] - measures_right[dimension]\n        only_right = measures_right[dimension] - measures_left[dimension]\n        if only_left and only_right:\n            if "numeric_mismatch" not in reasons:\n                reasons.append("numeric_mismatch")\n            break\n    dates_left = set(left.get("dates", []))\n    dates_right = set(right.get("dates", []))\n    if dates_left and dates_right:\n        only_left = dates_left - dates_right\n        only_right = dates_right - dates_left\n        if only_left and only_right:\n            reasons.append("date_mismatch")\n    codes_left = set(left["codes"])\n    codes_right = set(right["codes"])\n    if codes_left and codes_right:\n        only_left = codes_left - codes_right\n        only_right = codes_right - codes_left\n        if only_left and only_right:\n            reasons.append("identifier_mismatch")\n    if left["negated"] != right["negated"] and (\n            len(shared_terms) >= 2 or shared_entities):\n        reasons.append("negation_mismatch")\n    if ("numeric_mismatch" in reasons\n            and ("date_mismatch" in reasons\n                 or "identifier_mismatch" in reasons)):\n        left_text = str(left.get("text", "") or "")\n        right_text = str(right.get("text", "") or "")\n        if left_text and right_text:\n            left_numbers = _numbers_without_dates_and_codes(left_text)\n            right_numbers = _numbers_without_dates_and_codes(right_text)\n            if not (left_numbers - right_numbers\n                    and right_numbers - left_numbers):\n                reasons.remove("numeric_mismatch")\n    return reasons\n'

NEW_TWO = 'def _conflict_reasons(left: dict, right: dict,\n                      shared_terms: set[str],\n                      shared_entities: set[str]) -> list[str]:\n    reasons = []\n    measure_conflict = False\n    numbers_left = set(left["numbers"])\n    numbers_right = set(right["numbers"])\n    if numbers_left and numbers_right:\n        only_left = numbers_left - numbers_right\n        only_right = numbers_right - numbers_left\n        if only_left and only_right:\n            reasons.append("numeric_mismatch")\n    measures_left = _measures_by_dimension(left.get("measures", []))\n    measures_right = _measures_by_dimension(right.get("measures", []))\n    for dimension in sorted(set(measures_left) & set(measures_right)):\n        only_left = measures_left[dimension] - measures_right[dimension]\n        only_right = measures_right[dimension] - measures_left[dimension]\n        if only_left and only_right:\n            measure_conflict = True\n            if "numeric_mismatch" not in reasons:\n                reasons.append("numeric_mismatch")\n            break\n    dates_left = set(left.get("dates", []))\n    dates_right = set(right.get("dates", []))\n    if dates_left and dates_right:\n        only_left = dates_left - dates_right\n        only_right = dates_right - dates_left\n        if only_left and only_right:\n            reasons.append("date_mismatch")\n    codes_left = set(left["codes"])\n    codes_right = set(right["codes"])\n    if codes_left and codes_right:\n        only_left = codes_left - codes_right\n        only_right = codes_right - codes_left\n        if only_left and only_right:\n            reasons.append("identifier_mismatch")\n    if left["negated"] != right["negated"] and (\n            len(shared_terms) >= 2 or shared_entities):\n        reasons.append("negation_mismatch")\n    if ("numeric_mismatch" in reasons\n            and ("date_mismatch" in reasons\n                 or "identifier_mismatch" in reasons)):\n        left_text = str(left.get("text", "") or "")\n        right_text = str(right.get("text", "") or "")\n        if left_text and right_text:\n            left_numbers = _numbers_without_dates_and_codes(left_text)\n            right_numbers = _numbers_without_dates_and_codes(right_text)\n            if not (measure_conflict\n                    or (left_numbers - right_numbers\n                        and right_numbers - left_numbers)):\n                reasons.remove("numeric_mismatch")\n    return reasons'


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/contradictions.py"
    text = path.read_text(encoding="utf-8")
    for old, new, name in ((OLD_ONE, NEW_ONE, "_numbers_without_dates_and_codes"),
                           (OLD_TWO, NEW_TWO, "_conflict_reasons")):
        if old not in text:
            raise SystemExit(f"anchor not found: {name}")
        if text.count(old) != 1:
            raise SystemExit(f"anchor not unique: {name}")
        text = text.replace(old, new, 1)
    path.write_text(text, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("contradictions_measure_conflict_guard reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
