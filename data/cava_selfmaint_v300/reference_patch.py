"""Reference fix for agent_bridge unsafe Windows path components.

Target: src/atomzero/agent_bridge.py:_repository_relative lines 44:48.
Reject colon syntax (NTFS alternate data streams) and path components with
trailing dots/spaces (Windows path aliases) in allowed_files and check targets,
matching jobs._safe_relative_name's path hardening.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    parts = normalized.split("/")
    if any(part in ("", ".", "..") for part in parts):
        raise ValueError(f"{label} must name a repository-relative path: {value}")
    if any(part.startswith("~") for part in parts):
        raise ValueError(f"{label} must not use '~': {value}")
'''

NEW_BLOCK = '''    parts = normalized.split("/")
    if any(part in ("", ".", "..") or part != part.rstrip(" .")
           or ":" in part for part in parts):
        raise ValueError(f"{label} must name a repository-relative path: {value}")
    if any(part.startswith("~") for part in parts):
        raise ValueError(f"{label} must not use '~': {value}")
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/agent_bridge.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"anchor not unique: agent_bridge._repository_relative count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("agent_bridge._repository_relative path hardening fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
