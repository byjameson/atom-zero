"""Reference fix for skills.ChainRecipeRegistry.from_skills_dir decode errors.

Target: src/atomzero/skills.py:ChainRecipeRegistry.from_skills_dir lines 381:385.
The recipe loader catches OSError and JSONDecodeError but not UnicodeDecodeError,
so a non-UTF-8 recipe JSON file leaks a raw UnicodeDecodeError instead of the
documented SkillError (the sibling SkillRegistry.from_dir already catches it).
The fix adds UnicodeDecodeError to the except tuple.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = r'''        for path in sorted(folder.glob("*.json")):
            try:
                data = json.loads(path.read_text(encoding="utf-8-sig"))
            except (OSError, json.JSONDecodeError) as exc:
                raise SkillError(f"{path.name}: {exc}") from exc
            recipe = _validate_recipe(data, path)
'''

NEW_BLOCK = r'''        for path in sorted(folder.glob("*.json")):
            try:
                data = json.loads(path.read_text(encoding="utf-8-sig"))
            except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise SkillError(f"{path.name}: {exc}") from exc
            recipe = _validate_recipe(data, path)
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/skills.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"anchor not unique: ChainRecipeRegistry.from_skills_dir count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("skills.ChainRecipeRegistry.from_skills_dir decode fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
