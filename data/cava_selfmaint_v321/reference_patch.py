"""Reference fix for ModerationHead.score threshold validation.

Target: src/atomzero/ml_safety.py:ModerationHead.score lines 84:89.
The ML threshold (explicit argument or constructor override) was converted
with float() but never checked for finiteness or [0, 1] bounds. NaN made the
comparison always false (every input refused), while a value above 1 made it
always true (the ML head silently never refused). Non-numeric values leaked
raw TypeError/ValueError differences. Validate the resolved threshold as a
finite number in [0, 1] and raise ValueError for invalid values.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = r'''        if threshold is None:
            threshold = (float(self.threshold_override)
                         if self.threshold_override is not None
                         else float(head["threshold"]))
        if probability < threshold:
            return None
'''

NEW_BLOCK = r'''        if threshold is None:
            threshold = (self.threshold_override
                         if self.threshold_override is not None
                         else head["threshold"])
        if isinstance(threshold, bool):
            raise ValueError("threshold must be a number between 0 and 1")
        try:
            threshold = float(threshold)
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError(
                "threshold must be a number between 0 and 1") from exc
        if not math.isfinite(threshold) or not 0.0 <= threshold <= 1.0:
            raise ValueError("threshold must be a number between 0 and 1")
        if probability < threshold:
            return None
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/ml_safety.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"anchor not unique: ml_safety.ModerationHead.score count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("ml_safety.ModerationHead.score threshold fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
