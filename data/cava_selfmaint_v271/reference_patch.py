"""Reference fix for chat_server.resolve_adapter malformed active-adapter handling.

Target: src/atomzero/chat_server.py:resolve_adapter (lines 223-233).
When adapter == "auto", an active_adapter.json that is not a JSON object
(JSON list/null/scalar), is not valid UTF-8, or carries a non-string/null
"path" must fall back to "" instead of raising AttributeError /
UnicodeDecodeError (UnicodeDecodeError is a ValueError) or returning the
stringification of a non-string path. Explicit adapter names still pass
through unchanged and valid string paths are returned as-is.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    path = Path(active_file)
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return ""
    return str(payload.get("path", ""))
'''

NEW_BLOCK = '''    path = Path(active_file)
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    if not isinstance(payload, dict):
        return ""
    value = payload.get("path", "")
    return value if isinstance(value, str) else ""
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/chat_server.py"
    text = path.read_text(encoding="utf-8-sig")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: chat_server resolve_adapter")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: chat_server resolve_adapter")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("chat_server resolve_adapter malformed-metadata fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
