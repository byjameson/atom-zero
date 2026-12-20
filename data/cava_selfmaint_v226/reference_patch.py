"""Reference fix for adapter_candidates.promote_candidate gate threshold checks.

Target: src/atomzero/adapter_candidates.py:promote_candidate (top-level
function), selected lines 894:905 at HEAD 6a25fecd / dc52d505.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    gate_min_exact = actual_gate.get("min_exact_match")
    if gate_min_exact is not None:
        gate_exact = actual_gate.get("adapter_exact_match")
        if (isinstance(gate_exact, bool)
                or not isinstance(gate_exact, (int, float))):
            raise ValueError(
                "gate must include adapter_exact_match when min_exact_match "
                "is set")
        if float(gate_exact) < float(gate_min_exact):
            raise ValueError(
                f"gate adapter_exact_match {gate_exact} is below "
                f"min_exact_match {gate_min_exact}")
'''

NEW_BLOCK = '''    for threshold_key, value_key in (
            ("min_exact_match", "adapter_exact_match"),
            ("min_key_copy_rate", "adapter_key_copy_rate")):
        gate_minimum = actual_gate.get(threshold_key)
        if gate_minimum is None:
            continue
        if (isinstance(gate_minimum, bool)
                or not isinstance(gate_minimum, (int, float))
                or not math.isfinite(float(gate_minimum))
                or not 0.0 <= float(gate_minimum) <= 1.0):
            raise ValueError(
                f"gate {threshold_key} must be a finite rate in [0, 1]")
        gate_value = actual_gate.get(value_key)
        if (isinstance(gate_value, bool)
                or not isinstance(gate_value, (int, float))
                or not math.isfinite(float(gate_value))
                or not 0.0 <= float(gate_value) <= 1.0):
            raise ValueError(
                f"gate must include {value_key} as a finite rate in [0, 1] "
                f"when {threshold_key} is set")
        if float(gate_value) < float(gate_minimum):
            raise ValueError(
                f"gate {value_key} {gate_value} is below "
                f"{threshold_key} {gate_minimum}")
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/adapter_candidates.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: promote_candidate thresholds")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: promote_candidate thresholds")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("adapter_candidates promote_candidate threshold fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
