"""Reference fix for improvement.verify_ledger accepting float version 1.0.

Target: src/atomzero/improvement.py:verify_ledger (top-level function),
complete version-check statements on 1-based lines 899:901 at HEAD 9d1c8dbb.

``verify_ledger`` checks ``isinstance(version, bool) or version != VERSION``.
Because ``1.0 == 1`` in Python and ``1.0`` is not a bool, a ledger entry with
JSON float ``"version": 1.0`` passes validation even though the schema version
is integer ``1``; ``summarize_ledger`` then also accepts it. Require an actual
non-bool integer equal to ``VERSION`` while preserving valid entries and all
other error reporting.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''        version = entry.get("version")
        if isinstance(version, bool) or version != VERSION:
            errors.append(f"{where}: version must be {VERSION}")
'''

NEW_BLOCK = '''        version = entry.get("version")
        if (isinstance(version, bool) or not isinstance(version, int)
                or version != VERSION):
            errors.append(f"{where}: version must be {VERSION}")
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/improvement.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: verify_ledger version")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: verify_ledger version")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("improvement verify_ledger strict integer version fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
