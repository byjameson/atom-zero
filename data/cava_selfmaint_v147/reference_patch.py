"""Reference fix for a moderation head without a usable threshold."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """            if int(payload["dim"]) != len(weights):
                raise ValueError("moderation head dimension mismatch")
"""

NEW = """            if int(payload["dim"]) != len(weights):
                raise ValueError("moderation head dimension mismatch")
            threshold = float(payload["threshold"])
            if not 0.0 <= threshold <= 1.0:
                raise ValueError("moderation head threshold must be in [0, 1]")
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/ml_safety.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: moderation head dimension")
    if text.count(OLD) != 1:
        raise SystemExit("anchor not unique: moderation head dimension")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("ml_safety_head_threshold_validation reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
