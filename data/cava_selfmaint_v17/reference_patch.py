"""Reference fix for the v17 scoreboard chronological ordering issue."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = '    ordered = sorted(runs, key=lambda item: (item["at"], item["commit"]))\n'

NEW = '''    def _time_key(value):
        text = str(value).strip()
        try:
            parsed = text[:-1] + "+00:00" if text.endswith(("Z", "z")) else text
            moment = datetime.fromisoformat(parsed)
            if moment.tzinfo is None:
                moment = moment.replace(tzinfo=timezone.utc)
        except ValueError:
            return (1, 0.0, text)
        return (0, moment.timestamp(), "")

    ordered = sorted(
        runs, key=lambda item: (_time_key(item["at"]), item["commit"]))
'''


def apply(repo: Path) -> None:
    path = repo / "src" / "atomzero" / "scoreboard.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: summarize_runs ordering")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("v17 reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
