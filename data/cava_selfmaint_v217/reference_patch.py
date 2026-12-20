"""Reference fix for answerability profile non-finite numeric validation.

Target: src/atomzero/answerability.py:_normalize_profile (top-level function),
selected lines 298:311 at HEAD cfc31899 (product code unchanged since 6a91d711).
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    data["coefficients"] = [float(value) for value in coefficients]
    data["intercept"] = float(data.get("intercept", 0.0))
    calibration = data.get("calibration") or {}
    if not isinstance(calibration, dict):
        raise ValueError("answerability calibration must be an object")
    x_values = calibration.get("x") or []
    y_values = calibration.get("y") or []
    if len(x_values) != len(y_values):
        raise ValueError("answerability calibration length mismatch")
    if x_values:
        x_values = [float(value) for value in x_values]
        y_values = [float(value) for value in y_values]
        if x_values != sorted(x_values):
            raise ValueError("answerability calibration x must be sorted")
'''

NEW_BLOCK = '''    coefficients = [float(value) for value in coefficients]
    intercept = float(data.get("intercept", 0.0))
    if not math.isfinite(intercept) or any(
            not math.isfinite(value) for value in coefficients):
        raise ValueError("answerability profile values must be finite")
    data["coefficients"] = coefficients
    data["intercept"] = intercept
    calibration = data.get("calibration") or {}
    if not isinstance(calibration, dict):
        raise ValueError("answerability calibration must be an object")
    x_values = calibration.get("x") or []
    y_values = calibration.get("y") or []
    if len(x_values) != len(y_values):
        raise ValueError("answerability calibration length mismatch")
    if x_values:
        x_values = [float(value) for value in x_values]
        y_values = [float(value) for value in y_values]
        if any(not math.isfinite(value) for value in x_values + y_values):
            raise ValueError("answerability calibration values must be finite")
        if x_values != sorted(x_values):
            raise ValueError("answerability calibration x must be sorted")
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/answerability.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: _normalize_profile finite")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: _normalize_profile finite")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("answerability profile finite values fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
