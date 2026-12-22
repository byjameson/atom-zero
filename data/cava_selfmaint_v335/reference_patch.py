"""Reference fix for agent_runner._repository_relative Windows path aliases.

Target: src/atomzero/agent_runner.py:_repository_relative lines 37:47.
The runner copy of _repository_relative rejected only empty/./.. and leading
~ segments; Windows alternate-data-stream colon syntax (``a.py:stream``,
``a.py::$DATA``), components with trailing dots/spaces (``src/foo /a.py``,
``src/a.py.``), empty segments and control characters were accepted in packet
allowed_files and check targets. The fix matches the hardened agent_bridge
path validation while keeping valid repository-relative paths working.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = r'''    normalized = value.replace("\\", "/")
    windows = PureWindowsPath(value)
    if (windows.drive or windows.root or windows.is_absolute()
            or PurePosixPath(value).is_absolute()
            or normalized.startswith("//")):
        raise RunnerError(f"{label} is not repository-relative: {value}")
    parts = normalized.split("/")
    if ".." in parts:
        raise RunnerError(f"{label} must not contain '..': {value}")
    if any(part.startswith("~") for part in parts):
        raise RunnerError(f"{label} must not use '~': {value}")
'''

NEW_BLOCK = r'''    if any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
        raise RunnerError(
            f"{label} must be one line without control characters: {value!r}")
    normalized = value.replace("\\", "/")
    windows = PureWindowsPath(value)
    if (windows.drive or windows.root or windows.is_absolute()
            or PurePosixPath(value).is_absolute()
            or normalized.startswith("//")):
        raise RunnerError(f"{label} is not repository-relative: {value}")
    parts = normalized.split("/")
    if any(part in ("", ".", "..") or part != part.rstrip(" .")
           or ":" in part for part in parts):
        raise RunnerError(
            f"{label} must name a repository-relative path: {value}")
    if any(part.startswith("~") for part in parts):
        raise RunnerError(f"{label} must not use '~': {value}")
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/agent_runner.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"anchor not unique: _repository_relative count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("agent_runner._repository_relative Windows path alias fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
