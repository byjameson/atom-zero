"""Reference fix: skill/recipe boolean validation must raise SkillError.

Target: src/atomzero/skills.py:_boolean (top-level function, --replace)
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_FUNCTION = '''def _boolean(value, name: str) -> bool:
    """Strict boolean: real booleans or the usual true/false strings."""
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        text = value.strip().lower()
        if text in ("true", "1", "yes"):
            return True
        if text in ("false", "0", "no"):
            return False
    raise ValueError(f"{name} must be a boolean")
'''

NEW_FUNCTION = '''def _boolean(value, name: str) -> bool:
    """Strict boolean: real booleans or the usual true/false strings."""
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        text = value.strip().lower()
        if text in ("true", "1", "yes"):
            return True
        if text in ("false", "0", "no"):
            return False
    raise SkillError(f"{name} must be a boolean")
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/skills.py"
    text = path.read_text(encoding="utf-8")
    if OLD_FUNCTION not in text:
        raise SystemExit("anchor not found: _boolean")
    if text.count(OLD_FUNCTION) != 1:
        raise SystemExit("anchor not unique: _boolean")
    path.write_text(text.replace(OLD_FUNCTION, NEW_FUNCTION, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("skills _boolean SkillError reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
