"""Reference fix for scoreboard._stamp invalid/falsy timestamp handling.

Target: src/atomzero/scoreboard.py:_stamp (top-level function),
complete function lines 150:156 at HEAD 170ff509 / 4312cbaf.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''def _stamp(now=None) -> str:
    moment = now or datetime.now(timezone.utc)
    if isinstance(moment, datetime):
        if moment.tzinfo is None:
            moment = moment.replace(tzinfo=timezone.utc)
        return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return str(moment)
'''

NEW_BLOCK = '''def _stamp(now=None) -> str:
    if now is None:
        return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if isinstance(now, datetime):
        moment = now
        if moment.tzinfo is None:
            moment = moment.replace(tzinfo=timezone.utc)
        return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if isinstance(now, str):
        text = now.strip()
        if text:
            candidate = (text[:-1] + "+00:00"
                         if text.endswith(("Z", "z")) else text)
            try:
                datetime.fromisoformat(candidate)
            except ValueError:
                pass
            else:
                return now
    raise ValueError("now must be a datetime or ISO-8601 timestamp")
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/scoreboard.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: _stamp")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: _stamp")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("scoreboard _stamp timestamp validation fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
