"""Reference fix for jobs._safe_relative_name Windows reserved device names.

Target: src/atomzero/jobs.py:_safe_relative_name (top-level function),
complete function lines 50:62 at HEAD 170ff509 / 4312cbaf.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''def _safe_relative_name(value: object) -> bool:
    """True for a non-empty POSIX-style relative path inside the workdir."""
    if not isinstance(value, str) or not value or "\\x00" in value:
        return False
    if value.startswith(("/", "\\\\")) or "\\\\" in value or ":" in value:
        return False
    for part in value.split("/"):
        if not part or part in (".", ".."):
            return False
        # Windows strips trailing dots and spaces, so ".. " aliases "..".
        if part != part.rstrip(" ."):
            return False
    return True
'''

NEW_BLOCK = '''def _safe_relative_name(value: object) -> bool:
    """True for a non-empty POSIX-style relative path inside the workdir."""
    if not isinstance(value, str) or not value or "\\x00" in value:
        return False
    if value.startswith(("/", "\\\\")) or "\\\\" in value or ":" in value:
        return False
    reserved = {
        "con", "prn", "aux", "nul",
        "com1", "com2", "com3", "com4", "com5",
        "com6", "com7", "com8", "com9",
        "lpt1", "lpt2", "lpt3", "lpt4", "lpt5",
        "lpt6", "lpt7", "lpt8", "lpt9",
    }
    for part in value.split("/"):
        if not part or part in (".", ".."):
            return False
        # Windows strips trailing dots and spaces, so ".. " aliases "..".
        if part != part.rstrip(" ."):
            return False
        stem = part.split(".", 1)[0].rstrip(" ").lower()
        if stem in reserved:
            return False
    return True
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/jobs.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: _safe_relative_name")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: _safe_relative_name")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("jobs _safe_relative_name reserved device fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
