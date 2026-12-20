"""Reference fix for hf_backend.normalize_messages top-level inputs.

Target: src/atomzero/hf_backend.py:normalize_messages (lines 40:60),
selected block lines 42:43 at HEAD cd2b5d81.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    out: list[dict] = []
    for item in messages or []:
'''

NEW_BLOCK = '''    out: list[dict] = []
    if isinstance(messages, str):
        messages = [messages] if messages.strip() else []
    elif isinstance(messages, dict):
        messages = [messages]
    elif isinstance(messages, tuple) and len(messages) == 2:
        messages = [messages]
    for item in messages or []:
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/hf_backend.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: normalize_messages loop")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: normalize_messages loop")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("hf_backend normalize_messages top-level fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
