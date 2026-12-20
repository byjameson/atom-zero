"""Reference fix for skills._validate_recipe non-string name validation.

Target: src/atomzero/skills.py:_validate_recipe (top-level function),
complete function lines 343:358 at HEAD aef6c5be / 22666cfa.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    name = str(data.get("name", "")).strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", name):
        raise SkillError(
            f"{path.name}: recipe name must match [A-Za-z0-9_-]{{1,64}}")
'''

NEW_BLOCK = '''    raw_name = data.get("name")
    if not isinstance(raw_name, str):
        raise SkillError(f"{path.name}: recipe name must be a string")
    name = raw_name.strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", name):
        raise SkillError(
            f"{path.name}: recipe name must match [A-Za-z0-9_-]{{1,64}}")
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/skills.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: _validate_recipe name")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: _validate_recipe name")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("skills _validate_recipe non-string name fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
