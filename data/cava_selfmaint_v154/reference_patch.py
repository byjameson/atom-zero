"""Reference fix for a non-isotonic citation calibration being accepted."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """    if list(x_values) != sorted(x_values):
        raise ValueError("calibration x_thresholds must be sorted")
"""

NEW = """    if list(x_values) != sorted(x_values):
        raise ValueError("calibration x_thresholds must be sorted")
    if any(right < left for left, right in zip(y_values, y_values[1:])):
        raise ValueError("calibration y_thresholds must be non-decreasing")
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/citation_gate.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: x sorted check")
    if text.count(OLD) != 1:
        raise SystemExit("anchor not unique: x sorted check")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("citation_gate_monotone_calibration reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
