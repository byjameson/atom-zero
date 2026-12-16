"""Reference fix for prepared self_improve non-finite metric handling."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = (
    '    if isinstance(value, bool) or not isinstance(value, (int, float)):\n'
    '        return None\n'
)

NEW = (
    '    if (isinstance(value, bool) or not isinstance(value, (int, float))\n'
    '            or value != value or abs(value) == float("inf")):\n'
    '        return None\n'
)


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/self_improve.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit(
            "anchor not found: _metric_number finite guard")
    if text.count(OLD) != 1:
        raise SystemExit(
            "anchor not unique: _metric_number finite guard")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("self_improve_metric_nonfinite reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
