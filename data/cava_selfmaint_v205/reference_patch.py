"""Reference fix for skills._validate_skill non-string name coercion.

Target: src/atomzero/skills.py:_validate_skill (top-level function),
complete name-validation region on 1-based line 53 at HEAD 9d1c8dbb.

``_validate_skill`` coerces ``data.get("name", "")`` with ``str()`` before
trimming and matching ``[A-Za-z0-9_-]{1,64}``.  JSON non-string values such as
``null``, ``123``, ``-5``, ``true`` and ``false`` become ``"None"``, ``"123"``,
``"-5"``, ``"True"`` and ``"False"`` and are silently accepted as valid skill
names.  Require the raw value to be a string and raise ``SkillError`` otherwise
while preserving string trimming and all other validation.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    if not isinstance(data, dict):
        raise SkillError(f"{path.name}: skill must be a JSON object")
    name = str(data.get("name", "")).strip()
'''

NEW_BLOCK = '''    if not isinstance(data, dict):
        raise SkillError(f"{path.name}: skill must be a JSON object")
    raw_name = data.get("name")
    if not isinstance(raw_name, str):
        raise SkillError(f"{path.name}: name must be a string")
    name = raw_name.strip()
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/skills.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: _validate_skill name")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: _validate_skill name")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("skills _validate_skill name type validation fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
