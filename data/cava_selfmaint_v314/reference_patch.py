"""Reference fix for AnswerabilityGate non-finite threshold handling.

Target: src/atomzero/answerability.py:AnswerabilityGate.__init__ lines 378:386.
float("nan")/float("inf")/float("-inf") were accepted as thresholds and then
clamped by max/min to 1.0 or 0.0 (nan -> 1.0), instead of falling back to the
profile threshold or the 0.5 default like CitationGate.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = r'''        value = threshold if threshold is not None else env.get(ENV_THRESHOLD)
        try:
            self.threshold = float(value)
        except (TypeError, ValueError):
            try:
                self.threshold = float(self.profile.get("threshold", 0.5))
            except (TypeError, ValueError):
                self.threshold = 0.5
        self.threshold = max(0.0, min(1.0, self.threshold))
'''

NEW_BLOCK = r'''        value = threshold if threshold is not None else env.get(ENV_THRESHOLD)
        try:
            number = float(value)
            if not math.isfinite(number):
                raise ValueError("threshold must be finite")
            self.threshold = number
        except (TypeError, ValueError):
            try:
                fallback = float(self.profile.get("threshold", 0.5))
                if not math.isfinite(fallback):
                    raise ValueError("threshold must be finite")
                self.threshold = fallback
            except (TypeError, ValueError):
                self.threshold = 0.5
        self.threshold = max(0.0, min(1.0, self.threshold))
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/answerability.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"anchor not unique: AnswerabilityGate.__init__ count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("AnswerabilityGate non-finite threshold fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
