"""Reference fix for accepted_tools._compile version validation.

Target: src/atomzero/accepted_tools.py:_compile (base lines 96-101).
Require version to be an integer (not bool) and raise AcceptedToolError for
malformed values, matching tool_registry._validate_entry, instead of silently
truncating floats or leaking raw TypeError/ValueError/OverflowError.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    fn = namespace.get(function)
    if not callable(fn):
        raise AcceptedToolError(f"{name}: function {function} is missing")
    return {"name": name, "function": function, "fn": fn,
            "version": int(item.get("version", 1)),
            "provenance": dict(item.get("provenance") or {})}
'''

NEW_BLOCK = '''    fn = namespace.get(function)
    if not callable(fn):
        raise AcceptedToolError(f"{name}: function {function} is missing")
    raw_version = item.get("version", 1)
    if isinstance(raw_version, bool) or not isinstance(raw_version, int):
        raise AcceptedToolError(f"{name}: version must be an integer")
    return {"name": name, "function": function, "fn": fn,
            "version": raw_version,
            "provenance": dict(item.get("provenance") or {})}
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/accepted_tools.py"
    text = path.read_text(encoding="utf-8-sig")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit(
            f"anchor not unique: accepted_tools._compile count="
            f"{text.count(OLD_BLOCK)}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("accepted_tools._compile version validation fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
