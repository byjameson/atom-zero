"""Reference fix for the v35 ChainRecipeRegistry aliasing issue."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_LIST = '''        return [{
            "name": recipe["name"],
            "description": recipe["description"],
            "steps": recipe["steps"],
            "carry_context": recipe["carry_context"],
            "path": recipe["path"],
        } for recipe in self.recipes]
'''

NEW_LIST = '''        return [{
            "name": recipe["name"],
            "description": recipe["description"],
            "steps": json.loads(json.dumps(recipe["steps"])),
            "carry_context": recipe["carry_context"],
            "path": recipe["path"],
        } for recipe in self.recipes]
'''

OLD_GET = '''            if recipe["name"] == name:
                return recipe
'''

NEW_GET = '''            if recipe["name"] == name:
                return json.loads(json.dumps(recipe))
'''


def _replace(text: str, old: str, new: str, label: str) -> str:
    if old not in text:
        raise SystemExit(f"anchor not found: {label}")
    return text.replace(old, new, 1)


def apply(repo: Path) -> None:
    path = repo / "src" / "atomzero" / "skills.py"
    text = path.read_text(encoding="utf-8")
    text = _replace(text, OLD_LIST, NEW_LIST, "ChainRecipeRegistry.list")
    text = _replace(text, OLD_GET, NEW_GET, "ChainRecipeRegistry.get")
    path.write_text(text, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("v35 reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
