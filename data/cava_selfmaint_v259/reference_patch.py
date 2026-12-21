"""Reference fix for sandbox.run_tests default temporary HOME cleanup.

Target: src/atomzero/sandbox.py:run_tests
(lines 217:240 at HEAD bc457e96; bug call lines 223:225).
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    result = run_command(
        command, cwd=workdir, timeout=timeout,
        env=env if env is not None else sanitized_env(workdir))
'''

NEW_BLOCK = '''    result = run_command(
        command, cwd=workdir, timeout=timeout,
        env=env)
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/sandbox.py"
    text = path.read_text(encoding="utf-8-sig")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: sandbox run_tests env call")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: sandbox run_tests env call")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("sandbox run_tests temp home cleanup fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
