"""Reference fix for drift.compare_profiles huge integer metric overflow.

Target: src/atomzero/drift.py:compare_profiles
(lines 132:244 at base; bug conversion lines 158:169 and threshold use 179:181).
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    old_brier = _number(baseline, "brier")
    new_brier = _number(current, "brier")
    old_ece = _number(baseline, "ece")
    new_ece = _number(current, "ece")
    old_n = _sample_size(baseline)
    new_n = _sample_size(current)
    old_threshold = _threshold(baseline)
    new_threshold = _threshold(current)
    old_policy = {key: _policy_number(baseline, key)
                  for key in POLICY_METRICS}
    new_policy = {key: _policy_number(current, key)
                  for key in POLICY_METRICS}
'''

NEW_BLOCK = '''    try:
        old_brier = _number(baseline, "brier")
        new_brier = _number(current, "brier")
        old_ece = _number(baseline, "ece")
        new_ece = _number(current, "ece")
        old_n = _sample_size(baseline)
        new_n = _sample_size(current)
        old_threshold = _threshold(baseline)
        new_threshold = _threshold(current)
        for threshold in (old_threshold, new_threshold):
            if threshold is not None:
                float(threshold)
        old_policy = {key: _policy_number(baseline, key)
                      for key in POLICY_METRICS}
        new_policy = {key: _policy_number(current, key)
                      for key in POLICY_METRICS}
    except OverflowError as exc:
        raise ValueError(
            "profile metrics must be finite numbers") from exc
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/drift.py"
    text = path.read_text(encoding="utf-8-sig")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: drift compare_profiles metrics")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: drift compare_profiles metrics")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("drift compare_profiles huge integer metric fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
