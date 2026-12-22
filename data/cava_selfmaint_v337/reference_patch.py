"""Reference fix for memory_extractor._first_json_array prose brackets.

Target: src/atomzero/memory_extractor.py:_first_json_array lines 49:57.
_first_json_array only tried the first "[" in the model output. If prose
before the JSON array contained a bracketed note such as ``[as requested]``,
raw_decode failed on that bracket and the function returned None, so
parse_proposals silently dropped a valid JSON array. The fix scans bracket
positions until one decodes, while still failing closed immediately on
RecursionError (pathological nesting) and returning None when no bracket
decodes.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = r'''    start = text.find("[")
    if start == -1:
        return None
    decoder = json.JSONDecoder()
    try:
        _, end = decoder.raw_decode(text[start:])
    except (ValueError, RecursionError):
        return None
    return text[start:start + end]
'''

NEW_BLOCK = r'''    decoder = json.JSONDecoder()
    position = text.find("[")
    while position != -1:
        try:
            _, end = decoder.raw_decode(text[position:])
        except RecursionError:
            return None
        except ValueError:
            position = text.find("[", position + 1)
            continue
        return text[position:position + end]
    return None
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/memory_extractor.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"anchor not unique: _first_json_array count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("memory_extractor._first_json_array bracket scan fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
