"""Reference fix for fit_isotonic on NumPy arrays."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """    if not scores:
        raise ValueError("at least one sample is required")
"""

NEW = """    if len(scores) == 0:
        raise ValueError("at least one sample is required")
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/calibrate.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: empty sample guard")
    # The same guard also appears in metrics(); replace the first one only
    # (fit_isotonic comes before metrics in the module).
    first = text.index(OLD)
    second = text.find(OLD, first + 1)
    if second != -1 and second < text.index("def metrics("):
        raise SystemExit("anchor appears again inside fit_isotonic")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("calibrate_numpy_fit reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
