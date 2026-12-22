"""Reference fix for lora.normalize_adapter_weights count validation.

Target: src/atomzero/lora.py:normalize_adapter_weights (lines 769-804 at HEAD 63cfc325).
``count`` is compared with ``<= 0`` and then used as a list multiplier, so bool
True is accepted as 1, and strings/fractional floats/None leak TypeError
instead of the module's AdapterMergeError. Validate a non-bool integer count
>= 1 before using it.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    if count <= 0:
        raise AdapterMergeError("at least one adapter is required")
'''

NEW_BLOCK = '''    if isinstance(count, bool) or not isinstance(count, int) or count < 1:
        raise AdapterMergeError(
            f"adapter count must be a positive integer, got {count!r}")
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/lora.py"
    text = path.read_text(encoding="utf-8-sig")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: normalize_adapter_weights count")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: normalize_adapter_weights count")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("lora normalize_adapter_weights positive-integer count fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
