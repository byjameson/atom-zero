"""Reference fix for negative sign preservation in contradictions."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_FUNCTION = '''def _numbers_and_measures(text: str) -> tuple[set[str], set[str]]:
    numbers: set[str] = set()
    measures: set[str] = set()
    for match in MEASURE_RE.finditer(text):
        unit = match.group("unit") or ""
        scale = match.group("scale") or ""
        if unit:
            measure = _canonical_measure(match.group("number"), scale, unit)
            if measure is not None:
                measures.add(measure)
                continue
        numbers.add(_canonical_number(match.group("number"), scale))
    return numbers, measures
'''

NEW_FUNCTION = '''def _numbers_and_measures(text: str) -> tuple[set[str], set[str]]:
    numbers: set[str] = set()
    measures: set[str] = set()
    for match in MEASURE_RE.finditer(text):
        raw = match.group("number")
        unit = match.group("unit") or ""
        scale = match.group("scale") or ""
        negative = bool(re.search(
            r"(?<![\\w.])[-\\u2212](?:[$\\u20ac\\u00a3\\u00a5])?$",
            text[:match.start()]))
        if unit:
            measure = _canonical_measure(raw, scale, unit)
            if measure is not None:
                if negative:
                    dimension, _, amount = measure.partition(":")
                    if amount and amount != "0":
                        measure = f"{dimension}:-{amount}"
                measures.add(measure)
                continue
        number = _canonical_number(raw, scale)
        if negative and number != "0":
            number = f"-{number}"
        numbers.add(number)
    return numbers, measures
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/contradictions.py"
    text = path.read_text(encoding="utf-8")
    if OLD_FUNCTION not in text:
        raise SystemExit("anchor not found: _numbers_and_measures")
    if text.count(OLD_FUNCTION) != 1:
        raise SystemExit("anchor not unique: _numbers_and_measures")
    path.write_text(text.replace(OLD_FUNCTION, NEW_FUNCTION, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("contradictions_negative_sign reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
