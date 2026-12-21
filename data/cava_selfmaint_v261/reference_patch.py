"""Reference fix for accepted_tools.load_tools malformed tools payload.

Target: src/atomzero/accepted_tools.py:load_tools
(lines 104:120 at HEAD bc457e96; bug lines 114:116).
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    tools = {}
    for item in payload.get("tools", []):
        tool = _compile(item)
'''

NEW_BLOCK = '''    entries = payload.get("tools", [])
    if not isinstance(entries, list):
        raise AcceptedToolError(f"{source}: tools must be a list")
    tools = {}
    for item in entries:
        if not isinstance(item, dict):
            raise AcceptedToolError(
                f"{source}: each tool must be a JSON object")
        tool = _compile(item)
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/accepted_tools.py"
    text = path.read_text(encoding="utf-8-sig")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: accepted_tools load_tools loop")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: accepted_tools load_tools loop")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("accepted_tools load_tools entry validation fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
