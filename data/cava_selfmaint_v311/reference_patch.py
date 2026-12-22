"""Reference fix for adapter_candidates.build_candidate numeric overflow.

Target: src/atomzero/adapter_candidates.py:build_candidate lines 140:146.
The numeric validation caught only TypeError/ValueError, so an oversized
eval_ratio integer or an infinite seed leaked OverflowError from float()/int()
instead of the documented ValueError for invalid arguments.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = r'''    try:
        eval_ratio = float(eval_ratio)
        seed = int(seed)
    except (TypeError, ValueError) as exc:
        raise ValueError("eval_ratio and seed must be numeric") from exc
    if not 0.0 <= eval_ratio < 1.0:
        raise ValueError("eval_ratio must be in [0, 1)")
'''

NEW_BLOCK = r'''    try:
        eval_ratio = float(eval_ratio)
        seed = int(seed)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("eval_ratio and seed must be numeric") from exc
    if not 0.0 <= eval_ratio < 1.0:
        raise ValueError("eval_ratio must be in [0, 1)")
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/adapter_candidates.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"anchor not unique: adapter_candidates.build_candidate count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("adapter_candidates.build_candidate numeric overflow fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
