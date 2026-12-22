"""Reference fix for chat_server GET /v1/learning/adapters active file parsing.

Target: src/atomzero/chat_server.py:Handler.do_GET lines 4744:4749.
Validate the parsed active_adapter JSON is an object and its "path" value is a
string; treat non-object JSON, non-string paths and non-UTF-8 files as an empty
active adapter (matching resolve_adapter) instead of crashing the GET handler.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''            if active_path.exists():
                try:
                    active = str(json.loads(
                        active_path.read_text(encoding="utf-8")).get("path", ""))
                except (OSError, json.JSONDecodeError):
                    active = ""
'''

NEW_BLOCK = '''            if active_path.exists():
                try:
                    payload = json.loads(
                        active_path.read_text(encoding="utf-8"))
                except (OSError, UnicodeDecodeError, json.JSONDecodeError):
                    payload = None
                value = (payload.get("path", "")
                         if isinstance(payload, dict) else "")
                active = value if isinstance(value, str) else ""
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/chat_server.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"anchor not unique: chat_server.Handler.do_GET count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("chat_server.do_GET active adapter validation fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
