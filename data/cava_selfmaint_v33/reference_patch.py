"""Reference fix for the v33 ToolRegistry internal-entry leak (two regions)."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_LIST = '''        return [{key: value for key, value in item.items()
                 if key != "path"} for item in self.tools]
'''

NEW_LIST = '''        return [json.loads(json.dumps(
            {key: value for key, value in item.items() if key != "path"}))
            for item in self.tools]
'''

OLD_GET = '''            if item["name"] == name:
                return item
        return None
'''

NEW_GET = '''            if item["name"] == name:
                return json.loads(json.dumps(item))
        return None
'''


def _replace(text: str, old: str, new: str, label: str) -> str:
    if old not in text:
        raise SystemExit(f"anchor not found: {label}")
    return text.replace(old, new, 1)


def apply(repo: Path) -> None:
    path = repo / "src" / "atomzero" / "tool_registry.py"
    text = path.read_text(encoding="utf-8")
    text = _replace(text, OLD_LIST, NEW_LIST, "ToolRegistry.list")
    text = _replace(text, OLD_GET, NEW_GET, "ToolRegistry.get")
    path.write_text(text, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("v33 reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
