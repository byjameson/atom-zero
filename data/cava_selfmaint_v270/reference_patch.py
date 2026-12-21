"""Reference fix for _run_adapter_curriculum unreadable result encoding.

Target: src/atomzero/self_improve.py:_run_adapter_curriculum (def lines
220-361; bug block lines 292-299). UnicodeDecodeError is not an OSError, so
an invalid-UTF-8 curriculum result file escaped instead of being reported as
result_unreadable in the content-free result block.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    try:
        raw = target.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        read_reason = "result_missing"
        block["error"] = "curriculum runner did not write its result JSON"
    except OSError:
        read_reason = "result_unreadable"
        block["error"] = "curriculum result JSON could not be read"
'''

NEW_BLOCK = '''    try:
        raw = target.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        read_reason = "result_missing"
        block["error"] = "curriculum runner did not write its result JSON"
    except (OSError, UnicodeError):
        read_reason = "result_unreadable"
        block["error"] = "curriculum result JSON could not be read"
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/self_improve.py"
    text = path.read_text(encoding="utf-8-sig")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: self_improve _run_adapter_curriculum")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit(
            "anchor not unique: self_improve _run_adapter_curriculum")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("self_improve _run_adapter_curriculum result-encoding fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
