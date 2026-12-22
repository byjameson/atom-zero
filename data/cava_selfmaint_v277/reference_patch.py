"""Reference fix for chat_server.Handler.do_POST query-string routing.

Target: src/atomzero/chat_server.py:Handler.do_POST (lines 4779-5445 at HEAD
188882e9). POST /v1/documents/search dispatches on self.path instead of the
already-parsed route, so a valid URL query string makes the allowed route fall
through to the generation branch. Dispatch on the parsed route instead.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''            if self.path == "/v1/documents/search":
                docs = _state.get("docs")
'''

NEW_BLOCK = '''            if route == "/v1/documents/search":
                docs = _state.get("docs")
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/chat_server.py"
    text = path.read_text(encoding="utf-8-sig")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: do_POST documents/search route")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: do_POST documents/search route")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("chat_server do_POST documents/search route dispatch fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
