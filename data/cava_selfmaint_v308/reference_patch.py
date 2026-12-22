"""Reference fix for aisc_spec._validated_evidence huge integer metrics.

Target: src/atomzero/aisc_spec.py:_validated_evidence lines 94:101.
A JSON profile may carry an integer metric too large to convert to float
(for example 10**400). float(raw) then leaks OverflowError instead of the
documented ValueError. Convert inside a try/except OverflowError and raise
ValueError with the same metric-number contract.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = r'''    for key in METRIC_KEYS:
        raw = data[key]
        if isinstance(raw, bool) or not isinstance(raw, (int, float)):
            raise ValueError(f"{where}: '{key}' must be a number")
        number = float(raw)
        if not math.isfinite(number) or not 0.0 <= number <= 1.0:
            raise ValueError(f"{where}: '{key}' must be within [0, 1]")
        values[key] = number
'''

NEW_BLOCK = r'''    for key in METRIC_KEYS:
        raw = data[key]
        if isinstance(raw, bool) or not isinstance(raw, (int, float)):
            raise ValueError(f"{where}: '{key}' must be a number")
        try:
            number = float(raw)
        except OverflowError as exc:
            raise ValueError(f"{where}: '{key}' must be a number") from exc
        if not math.isfinite(number) or not 0.0 <= number <= 1.0:
            raise ValueError(f"{where}: '{key}' must be within [0, 1]")
        values[key] = number
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/aisc_spec.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"anchor not unique: aisc_spec._validated_evidence count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("aisc_spec._validated_evidence huge integer fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
