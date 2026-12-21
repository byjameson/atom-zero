"""Reference fix for verifier_pipeline.generate_candidates samples validation.

Target: src/atomzero/verifier_pipeline.py:generate_candidates
(lines 167:168 at HEAD 430cf257).
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    if samples < 0:
        raise ValueError("samples must be >= 0")
'''

NEW_BLOCK = '''    if (isinstance(samples, bool) or not isinstance(samples, int)
            or samples < 0):
        raise ValueError("samples must be a non-negative integer")
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/verifier_pipeline.py"
    text = path.read_text(encoding="utf-8-sig")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: verifier samples guard")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: verifier samples guard")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("verifier_pipeline samples integer validation fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
