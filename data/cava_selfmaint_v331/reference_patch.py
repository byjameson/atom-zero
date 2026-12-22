"""Reference fix for tool_planner._extract_json nested plan bypass.

Target: src/atomzero/tool_planner.py:_extract_json lines 145:159.
_extract_json scanned every '{' / '[' character in a provider string, including
characters inside an already-decoded JSON value. A payload such as
``{"outer": {"steps": [{"tool": "time"}]}}`` therefore returned the nested
``steps`` object, and propose_plan accepted it instead of rejecting the extra
outer field. The fix advances past each decoded JSON value so only top-level
JSON fragments in prose are considered.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = r'''    first = None
    for start, char in enumerate(payload):
        if char not in "[{":
            continue
        try:
            value, _ = json.JSONDecoder().raw_decode(payload[start:])
        except ValueError:
            continue
        if isinstance(value, dict) and "steps" in value:
            return value
        if first is None:
            first = value
    if first is not None:
        return first
    raise ToolPlanError("provider did not return valid JSON")
'''

NEW_BLOCK = r'''    first = None
    index = 0
    while index < len(payload):
        char = payload[index]
        if char in "[{":
            try:
                value, end = json.JSONDecoder().raw_decode(payload[index:])
            except ValueError:
                pass
            else:
                if isinstance(value, dict) and "steps" in value:
                    return value
                if first is None:
                    first = value
                index += end
                continue
        index += 1
    if first is not None:
        return first
    raise ToolPlanError("provider did not return valid JSON")
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/tool_planner.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"anchor not unique: _extract_json count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("tool_planner._extract_json nested plan fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
