"""Reference fix for the v38 SkillRegistry nested-trigger issue."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = '''        return [{key: value for key, value in skill.items()
                 if not key.startswith("_")}
                for skill in self.skills]
'''

NEW = '''        return [json.loads(json.dumps(
            {key: value for key, value in skill.items()
             if not key.startswith("_")}))
            for skill in self.skills]
'''


def apply(repo: Path) -> None:
    path = repo / "src" / "atomzero" / "skills.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: SkillRegistry.list")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("v38 reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
