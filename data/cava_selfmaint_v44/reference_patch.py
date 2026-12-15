"""Reference fix for the v44 registry constructor aliasing issue."""
from __future__ import annotations

import argparse
from pathlib import Path

SKILLS_OLD = "        self.skills = skills or []\n"
SKILLS_NEW = "        self.skills = copy.deepcopy(skills) if skills else []\n"
RECIPES_OLD = "        self.recipes = recipes or []\n"
RECIPES_NEW = ("        self.recipes = copy.deepcopy(recipes) if recipes "
               "else []\n")
TOOLS_OLD = "        self.tools = tools or []\n"
TOOLS_NEW = "        self.tools = copy.deepcopy(tools) if tools else []\n"


def _replace(text: str, old: str, new: str, label: str) -> str:
    if old not in text:
        raise SystemExit(f"anchor not found: {label}")
    return text.replace(old, new, 1)


def apply(repo: Path) -> None:
    skills = repo / "src" / "atomzero" / "skills.py"
    text = skills.read_text(encoding="utf-8")
    text = _replace(text, SKILLS_OLD, SKILLS_NEW, "SkillRegistry.__init__")
    text = _replace(text, RECIPES_OLD, RECIPES_NEW,
                    "ChainRecipeRegistry.__init__")
    skills.write_text(text, encoding="utf-8")
    tools = repo / "src" / "atomzero" / "tool_registry.py"
    text = tools.read_text(encoding="utf-8")
    text = _replace(text, TOOLS_OLD, TOOLS_NEW, "ToolRegistry.__init__")
    tools.write_text(text, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("v44 reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
