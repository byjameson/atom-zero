"""Reference fix for citation_gate._load_calibration huge integer overflow.

Target: src/atomzero/citation_gate.py:_load_calibration lines 87:91.
_normalize_calibration converts JSON thresholds with float(value); huge JSON
integers raise OverflowError. Catch OverflowError alongside the existing
invalid-file errors so env calibration falls back to the default profile.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return _normalize_calibration(data), f"custom:{Path(path).name}"
    except (OSError, ValueError, TypeError):
        return None, ""
'''

NEW_BLOCK = '''    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return _normalize_calibration(data), f"custom:{Path(path).name}"
    except (OSError, ValueError, TypeError, OverflowError):
        return None, ""
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/citation_gate.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"anchor not unique: citation_gate._load_calibration count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("citation_gate._load_calibration overflow fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
