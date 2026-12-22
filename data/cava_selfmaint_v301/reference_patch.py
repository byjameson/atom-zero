"""Reference fix for SkillRegistry.from_dir non-UTF-8 skill files.

Target: src/atomzero/skills.py:SkillRegistry.from_dir lines 118:122.
from_dir reads skill JSON with utf-8-sig but catches only OSError and
json.JSONDecodeError. A non-UTF-8 file raises UnicodeDecodeError instead of
SkillError; add UnicodeDecodeError to the caught invalid-file errors.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''        skills = []
        names = set()
        for path in sorted(folder.glob("*.json")):
            try:
                data = json.loads(path.read_text(encoding="utf-8-sig"))
            except (OSError, json.JSONDecodeError) as exc:
                raise SkillError(f"{path.name}: {exc}") from exc
'''

NEW_BLOCK = '''        skills = []
        names = set()
        for path in sorted(folder.glob("*.json")):
            try:
                data = json.loads(path.read_text(encoding="utf-8-sig"))
            except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise SkillError(f"{path.name}: {exc}") from exc
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/skills.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"anchor not unique: SkillRegistry.from_dir count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("SkillRegistry.from_dir non-UTF-8 error fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
