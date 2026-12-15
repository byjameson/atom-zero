"""Reference fix for the v43 SkillRegistry.match aliasing issue."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = "        return best\n"
NEW = "        import copy\n\n        return copy.deepcopy(best)\n"


def apply(repo: Path) -> None:
    path = repo / "src" / "atomzero" / "skills.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: SkillRegistry.match return")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("v43 reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
