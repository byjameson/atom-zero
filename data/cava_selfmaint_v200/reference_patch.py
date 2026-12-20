"""Reference fix for v199 candidate A: explicit empty mapping must be validated.

Target: src/atomzero/calibrate.py metrics / threshold_report /
recommend_threshold (top-level functions), line 153 / line 195 / line 219.

``mapping = mapping or fit_isotonic(...)`` treats an explicit falsy mapping
(notably ``{}``) as absent and silently fits a default isotonic map instead of
letting predict() reject the malformed mapping.  Only ``None`` means "absent".
"""
from __future__ import annotations

import argparse
from pathlib import Path

ANCHORS = [
    (
        '''    if not scores:
        raise ValueError("at least one sample is required")
    mapping = mapping or fit_isotonic(scores, labels)
    predictions = [predict(mapping, score) for score in scores]
''',
        '''    if not scores:
        raise ValueError("at least one sample is required")
    if mapping is None:
        mapping = fit_isotonic(scores, labels)
    predictions = [predict(mapping, score) for score in scores]
''',
        "metrics mapping fallback",
    ),
    (
        '''    if not math.isfinite(threshold) or not 0.0 <= threshold <= 1.0:
        raise ValueError("threshold must be finite and in 0..1")
    mapping = mapping or fit_isotonic(scores, labels)
    accepted = []
''',
        '''    if not math.isfinite(threshold) or not 0.0 <= threshold <= 1.0:
        raise ValueError("threshold must be finite and in 0..1")
    if mapping is None:
        mapping = fit_isotonic(scores, labels)
    accepted = []
''',
        "threshold_report mapping fallback",
    ),
    (
        '''    labels = [_as_label(value) for value in labels]
    mapping = mapping or fit_isotonic(scores, labels)
    candidates = {round(index / 100, 2) for index in range(101)}
''',
        '''    labels = [_as_label(value) for value in labels]
    if mapping is None:
        mapping = fit_isotonic(scores, labels)
    candidates = {round(index / 100, 2) for index in range(101)}
''',
        "recommend_threshold mapping fallback",
    ),
]


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/calibrate.py"
    text = path.read_text(encoding="utf-8")
    for old, new, label in ANCHORS:
        if old not in text:
            raise SystemExit(f"anchor not found: {label}")
        if text.count(old) != 1:
            raise SystemExit(f"anchor not unique: {label}")
        text = text.replace(old, new, 1)
    path.write_text(text, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("calibrate explicit empty mapping reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
