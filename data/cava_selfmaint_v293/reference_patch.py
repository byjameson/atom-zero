"""Reference fix for adapter_candidates._metric_pair malformed objects.

Target: src/atomzero/adapter_candidates.py:_metric_pair (base lines 320-321).
The baseline/adapter branch returned comparison values without checking they
are mappings, so evaluate_candidate leaked AttributeError from base.get().
Reject non-object baseline/adapter values with ValueError so the existing
invalid_comparison handling returns the documented invalid gate result.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    if "baseline" in comparison and "adapter" in comparison:
        baseline = comparison["baseline"]
        adapter = comparison["adapter"]
        label = str(comparison.get("adapter_label") or "adapter")
        return baseline, adapter, label, examples
'''

NEW_BLOCK = '''    if "baseline" in comparison and "adapter" in comparison:
        baseline = comparison["baseline"]
        adapter = comparison["adapter"]
        if not isinstance(baseline, dict) or not isinstance(adapter, dict):
            raise ValueError(
                "comparison baseline and adapter must be objects")
        label = str(comparison.get("adapter_label") or "adapter")
        return baseline, adapter, label, examples
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/adapter_candidates.py"
    text = path.read_text(encoding="utf-8-sig")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: _metric_pair baseline/adapter")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: _metric_pair baseline/adapter")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("adapter_candidates._metric_pair object validation fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
