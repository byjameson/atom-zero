"""Reference fix for non-finite scores in calibrate.predict."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_FUNCTION = '''def predict(mapping: dict, score: float) -> float:
    return _interpolate(mapping["x_thresholds"],
                        mapping["y_thresholds"], score)
'''

NEW_FUNCTION = '''def predict(mapping: dict, score: float) -> float:
    return _interpolate(mapping["x_thresholds"],
                        mapping["y_thresholds"], _as_score(score))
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
    print("calibrate_predict_finite reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
