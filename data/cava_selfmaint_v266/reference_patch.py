"""Reference fix for lora.merge_adapter_state_dicts rank validation.

Target: src/atomzero/lora.py:merge_adapter_state_dicts
(lines 924:978 at base; bug lines 940:949).
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    if rank is not None:
        if isinstance(rank, bool):
            raise AdapterMergeError(f"rank must be an integer, got {rank!r}")
        try:
            rank = int(rank)
        except (TypeError, ValueError) as exc:
            raise AdapterMergeError(
                f"rank must be an integer, got {rank!r}") from exc
        if rank < 1:
            raise AdapterMergeError(f"rank must be >= 1, got {rank}")
'''

NEW_BLOCK = '''    if rank is not None:
        if isinstance(rank, bool):
            raise AdapterMergeError(f"rank must be an integer, got {rank!r}")
        if isinstance(rank, float):
            if not math.isfinite(rank) or not rank.is_integer():
                raise AdapterMergeError(
                    f"rank must be an integer, got {rank!r}")
            rank = int(rank)
        elif not isinstance(rank, int):
            raise AdapterMergeError(
                f"rank must be an integer, got {rank!r}")
        if rank < 1:
            raise AdapterMergeError(f"rank must be >= 1, got {rank}")
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/lora.py"
    text = path.read_text(encoding="utf-8-sig")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: lora merge_adapter_state_dicts rank")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: lora merge_adapter_state_dicts rank")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("lora merge_adapter_state_dicts rank validation fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
