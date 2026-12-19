"""Reference fix for threshold_report input/threshold validation."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_FUNCTION = '''def threshold_report(scores, labels, mapping=None,
                     threshold: float = 0.5) -> dict:
    scores = [_as_score(value) for value in scores]
    labels = [_as_label(value) for value in labels]
    mapping = mapping or fit_isotonic(scores, labels)
    accepted = []
    for score, label in zip(scores, labels):
        if predict(mapping, score) >= threshold:
            accepted.append(label)
    true_positive = sum(accepted)
    positives = sum(labels)
    precision = (true_positive / len(accepted)) if accepted else 0.0
    recall = (true_positive / positives) if positives else 0.0
    return {
        "threshold": round(float(threshold), 4),
        "accepted": len(accepted),
        "true_positive": true_positive,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
    }
'''

NEW_FUNCTION = '''def threshold_report(scores, labels, mapping=None,
                     threshold: float = 0.5) -> dict:
    scores = [_as_score(value) for value in scores]
    labels = [_as_label(value) for value in labels]
    if len(scores) != len(labels):
        raise ValueError("scores and labels must have equal length")
    if not scores:
        raise ValueError("at least one sample is required")
    try:
        threshold = float(threshold)
    except (TypeError, ValueError):
        raise ValueError(f"invalid threshold: {threshold!r}")
    if not math.isfinite(threshold) or not 0.0 <= threshold <= 1.0:
        raise ValueError("threshold must be finite and in 0..1")
    mapping = mapping or fit_isotonic(scores, labels)
    accepted = []
    for score, label in zip(scores, labels):
        if predict(mapping, score) >= threshold:
            accepted.append(label)
    true_positive = sum(accepted)
    positives = sum(labels)
    precision = (true_positive / len(accepted)) if accepted else 0.0
    recall = (true_positive / positives) if positives else 0.0
    return {
        "threshold": round(float(threshold), 4),
        "accepted": len(accepted),
        "true_positive": true_positive,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
    }
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/calibrate.py"
    text = path.read_text(encoding="utf-8")
    if OLD_FUNCTION not in text:
        raise SystemExit("anchor not found: threshold_report")
    if text.count(OLD_FUNCTION) != 1:
        raise SystemExit("anchor not unique: threshold_report")
    path.write_text(text.replace(OLD_FUNCTION, NEW_FUNCTION, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("calibrate_threshold_report_validation reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
