"""Reference fix for ToolRegistry.from_dir decode-error wrapping.

Target: src/atomzero/tool_registry.py:ToolRegistry.from_dir lines 85:89.
A tool JSON file containing invalid UTF-8 bytes raises UnicodeDecodeError from
read_text(encoding="utf-8-sig"), but the try/except only caught OSError and
json.JSONDecodeError. The public loader leaked a raw UnicodeDecodeError instead
of the documented ToolRegistryError for an unreadable registry entry.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = r'''        for path in sorted(folder.glob("*.json")):
            try:
                data = json.loads(path.read_text(encoding="utf-8-sig"))
            except (OSError, json.JSONDecodeError) as exc:
                raise ToolRegistryError(f"{path.name}: {exc}") from exc
'''

NEW_BLOCK = r'''        for path in sorted(folder.glob("*.json")):
            try:
                data = json.loads(path.read_text(encoding="utf-8-sig"))
            except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise ToolRegistryError(f"{path.name}: {exc}") from exc
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/tool_registry.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"anchor not unique: tool_registry.from_dir count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("tool_registry.from_dir decode error fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
