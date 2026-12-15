"""Reference fix for the v20 weekly-review now-anchor issue."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = '''    cutoff = datetime.now() - timedelta(days=days)
    cutoff_ts = time.time() - days * 86400
'''

NEW = '''    if isinstance(now, datetime):
        anchor = now.replace(tzinfo=None)
    else:
        text = str(now or "").strip()
        try:
            anchor = datetime.fromisoformat(text.replace("Z", "+00:00"))
            anchor = anchor.astimezone().replace(tzinfo=None)
        except (TypeError, ValueError):
            anchor = datetime.now()
    cutoff = anchor - timedelta(days=days)
    cutoff_ts = cutoff.timestamp()
'''


def apply(repo: Path) -> None:
    path = repo / "src" / "atomzero" / "briefing.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: weekly review cutoff")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("v20 reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
