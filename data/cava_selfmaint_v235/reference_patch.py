"""Reference fix for chat_server.chat_prompt nested control markers.

Target: src/atomzero/chat_server.py:chat_prompt (lines 4006:4024),
selected block lines 4012:4015 at HEAD cd2b5d81.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''        # Content must never carry control markers: a forged <|user|> would
        # hide the real request from the router.
        for marker in ("<|user|>", "<|assistant|>", "<|end|>"):
            content = content.replace(marker, "")
'''

NEW_BLOCK = '''        # Content must never carry control markers: a forged <|user|> would
        # hide the real request from the router. Re-scan because removing a
        # nested marker can join its surrounding fragments into a new one.
        markers = ("<|user|>", "<|assistant|>", "<|end|>")
        while any(marker in content for marker in markers):
            for marker in markers:
                content = content.replace(marker, "")
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/chat_server.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: chat_prompt markers")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: chat_prompt markers")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("chat_server chat_prompt nested marker fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
