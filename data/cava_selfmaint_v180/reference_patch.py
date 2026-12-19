"""Reference fix for isotonic mapping validation in predict."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_FUNCTION = '''def predict(mapping: dict, score: float) -> float:
    return _interpolate(mapping["x_thresholds"],
                        mapping["y_thresholds"], _as_score(score))
'''

NEW_FUNCTION = '''def predict(mapping: dict, score: float) -> float:
    if not isinstance(mapping, dict):
        raise ValueError("mapping must be a dict")
    x_values = mapping.get("x_thresholds")
    y_values = mapping.get("y_thresholds")
    if x_values is None or y_values is None:
        raise ValueError("mapping needs x_thresholds and y_thresholds")
    if isinstance(x_values, (str, bytes)) or isinstance(y_values, (str, bytes)):
        raise ValueError("mapping thresholds must be sequences of numbers")
    try:
        x_values = [_as_score(value) for value in x_values]
        y_values = [_as_score(value) for value in y_values]
    except TypeError as exc:
        raise ValueError(
            "mapping thresholds must be sequences of numbers") from exc
    if len(x_values) != len(y_values) or len(x_values) < 2:
        raise ValueError("mapping thresholds must have equal length >= 2")
    if any(right < left for left, right in zip(x_values, x_values[1:])):
        raise ValueError("mapping x_thresholds must be sorted")
    if any(right < left for left, right in zip(y_values, y_values[1:])):
        raise ValueError("mapping y_thresholds must be non-decreasing")
    if any(value < 0.0 or value > 1.0 for value in y_values):
        raise ValueError("mapping y_thresholds must be in 0..1")
    return _interpolate(x_values, y_values, _as_score(score))
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/calibrate.py"
    text = path.read_text(encoding="utf-8")
    if OLD_FUNCTION not in text:
        raise SystemExit("anchor not found: predict")
    if text.count(OLD_FUNCTION) != 1:
        raise SystemExit("anchor not unique: predict")
    path.write_text(text.replace(OLD_FUNCTION, NEW_FUNCTION, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("calibrate_mapping_validation reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
