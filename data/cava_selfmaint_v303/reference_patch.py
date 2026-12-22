"""Reference fix for JobSpec.validate trailing-newline input hashes.

Target: src/atomzero/jobs.py:JobSpec.validate lines 104:105.
HEX64_RE uses '^[0-9a-f]{64}$' and .match(), so Python's '$' accepts a hash
with a trailing newline. Use fullmatch() so only exactly 64 hex characters are
accepted (case-insensitive as before).
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''                if not isinstance(value, str) or not HEX64_RE.match(value.lower()):
                    errors.append(f"input hash invalid: {name}")
'''

NEW_BLOCK = '''                if not isinstance(value, str) or not HEX64_RE.fullmatch(value.lower()):
                    errors.append(f"input hash invalid: {name}")
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/jobs.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"anchor not unique: JobSpec.validate count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("JobSpec.validate input hash newline fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
