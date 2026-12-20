"""Reference fix for calibrate.recommend_threshold bound validation.

Target: src/atomzero/calibrate.py:recommend_threshold (top-level function),
complete score/label/mapping-statement region on 1-based lines 219:222 at HEAD
660d5aca.

``recommend_threshold`` compares float precision/recall with the supplied
``target_precision`` and ``min_recall`` without validating them.  Non-numeric
values crash with an opaque TypeError at the comparison, NaN silently makes
``matched_target`` False instead of being rejected, and out-of-range values
(negative or > 1) silently change the feasible set.  ``threshold_report``
already converts its threshold with ``float`` and requires a finite value in
0..1 raising ``ValueError``; apply the same contract to target_precision and
min_recall, rejecting booleans, preserving valid numeric/string inputs, and
keeping the chosen report unchanged for valid calls.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    scores = [_as_score(value) for value in scores]
    labels = [_as_label(value) for value in labels]
    if mapping is None:
        mapping = fit_isotonic(scores, labels)
'''

NEW_BLOCK = '''    scores = [_as_score(value) for value in scores]
    labels = [_as_label(value) for value in labels]
    for name, value in (("target_precision", target_precision),
                        ("min_recall", min_recall)):
        if isinstance(value, bool):
            raise ValueError(f"invalid {name}: {value!r}")
        try:
            number = float(value)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"invalid {name}: {value!r}") from exc
        if not math.isfinite(number) or not 0.0 <= number <= 1.0:
            raise ValueError(f"{name} must be finite and in 0..1")
        if name == "target_precision":
            target_precision = number
        else:
            min_recall = number
    if mapping is None:
        mapping = fit_isotonic(scores, labels)
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/calibrate.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: recommend_threshold inputs")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: recommend_threshold inputs")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("calibrate recommend_threshold target validation fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
