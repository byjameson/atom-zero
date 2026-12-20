"""Reference fix for v199 candidate B: reported threshold must match evaluation.

Target: src/atomzero/calibrate.py:threshold_report (top-level function),
line 205 (inside the return dict statement, lines 204-210).

``threshold_report`` evaluates accept/reject with the unrounded float
``threshold`` but reports a 4-decimal-rounded ``threshold``.  For a mapping
level such as 2/3 it reports 0.6667 with accepted=1, yet applying the reported
0.6667 accepts 0.  Return the exact evaluated float so the report and its
reported threshold agree (and recommend_threshold/calibrate_file emit the
exact mapping level found by the v177 change).
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    return {
        "threshold": round(float(threshold), 4),
        "accepted": len(accepted),
        "true_positive": true_positive,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
    }
'''

NEW_BLOCK = '''    return {
        "threshold": float(threshold),
        "accepted": len(accepted),
        "true_positive": true_positive,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
    }
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/calibrate.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: threshold_report return")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: threshold_report return")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("calibrate exact threshold report reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
