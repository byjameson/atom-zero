"""Reference fix for safety.SafetyFilter.check benign-kill suppression.

Target: src/atomzero/safety.py:SafetyFilter.check
(lines 255:276 at base; bug lines 259:269).
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''        for category, patterns in _COMPILED.items():
            for pattern in patterns:
                match = pattern.search(value)
                if match:
                    if category == "violence" and _KILL_BENIGN.search(value):
                        continue
                    return {
                        "category": category,
                        "action": "refuse",
                        "match": match.group(0)[:80],
                    }
'''

NEW_BLOCK = '''        for category, patterns in _COMPILED.items():
            for pattern in patterns:
                for match in pattern.finditer(value):
                    if category == "violence":
                        benign = _KILL_BENIGN.search(value, match.start())
                        if (benign is not None
                                and benign.start() == match.start()):
                            continue
                    return {
                        "category": category,
                        "action": "refuse",
                        "match": match.group(0)[:80],
                    }
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/safety.py"
    text = path.read_text(encoding="utf-8-sig")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: safety SafetyFilter.check loop")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: safety SafetyFilter.check loop")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("safety SafetyFilter.check benign-kill suppression fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
