"""Reference fix for scoreboard.record_run timestamp normalization.

Target: src/atomzero/scoreboard.py:record_run lines 196:205.
_stamp accepts valid ISO strings with surrounding whitespace or a lowercase
``z`` suffix and returns the original string unchanged. record_run stored that
raw value in ``at``, so the appended record could fail its own verify_runs
check (``at must be an ISO-8601 timestamp``). The fix strips surrounding
whitespace and normalizes a lowercase ``z`` suffix to ``Z`` when recording,
while preserving canonical timestamps and all other validation.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = r'''    record = {
        "version": VERSION,
        "at": _stamp(now),
        "commit": commit,
        **values,
        "note_id": (
            hashlib.sha256(trimmed.encode("utf-8")).hexdigest()[:16]
            if trimmed else ""),
    }
    runs.append(record)
'''

NEW_BLOCK = r'''    stamp = _stamp(now).strip()
    if stamp.endswith("z"):
        stamp = stamp[:-1] + "Z"
    record = {
        "version": VERSION,
        "at": stamp,
        "commit": commit,
        **values,
        "note_id": (
            hashlib.sha256(trimmed.encode("utf-8")).hexdigest()[:16]
            if trimmed else ""),
    }
    runs.append(record)
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/scoreboard.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"anchor not unique: record_run count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("scoreboard.record_run timestamp normalization fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
