"""Reference fix for escalation._event_fields integer version validation.

Target: src/atomzero/escalation.py:_event_fields (top-level function),
selected lines 356:358 at HEAD 6a25fecd / dc52d505.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    version = data.get("version")
    if isinstance(version, bool) or version != VERSION:
        raise ValueError(f"{where}.version must be {VERSION}")
'''

NEW_BLOCK = '''    version = data.get("version")
    if (isinstance(version, bool) or not isinstance(version, int)
            or version != VERSION):
        raise ValueError(f"{where}.version must be {VERSION}")
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/escalation.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: _event_fields version")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: _event_fields version")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("escalation _event_fields integer version fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
