"""Reference patch 3: use _format_timestamp in escalation.summarize_growth."""
from __future__ import annotations

import argparse
from pathlib import Path

TARGET = "src/atomzero/escalation.py"
OLD = '''        try:
            moment = datetime.fromisoformat(
                str(event["at"]).replace("Z", "+00:00"))
            if moment.tzinfo is None:
                moment = moment.replace(tzinfo=timezone.utc)
            stamp = _format_timestamp(event["at"])
            key = (0, moment.timestamp(), "")
'''
NEW = '''        try:
            stamp = _format_timestamp(event["at"])
            moment = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
            key = (0, moment.timestamp(), "")
'''


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    path = Path(args.repo) / TARGET
    raw = path.read_bytes().decode("utf-8")
    newline = "\r\n" if "\r\n" in raw else "\n"
    text = raw.replace("\r\n", "\n")
    count = text.count(OLD)
    if count != 1:
        raise SystemExit(f"anchor occurs {count} times in {path}, expected 1")
    out = text.replace(OLD, NEW, 1)
    if newline != "\n":
        out = out.replace("\n", newline)
    path.write_bytes(out.encode("utf-8"))
    print(f"patched {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
