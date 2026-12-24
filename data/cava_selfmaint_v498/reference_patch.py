"""Reference patch 3: improvement._payload_from_args reports deep stdin JSON as ValueError."""
from __future__ import annotations

import argparse
from pathlib import Path

TARGET = "src/atomzero/improvement.py"
OLD = (
    '    data = json.loads(raw)\n'
    '    if not isinstance(data, dict):\n'
    '        raise ValueError("stdin payload must be a JSON object")\n'
)
NEW = (
    '    try:\n'
    '        data = json.loads(raw)\n'
    '    except RecursionError as exc:\n'
    '        raise ValueError("JSON input is nested too deeply: stdin") from exc\n'
    '    if not isinstance(data, dict):\n'
    '        raise ValueError("stdin payload must be a JSON object")\n'
)


def apply(repo: Path) -> None:
    target = repo / TARGET
    raw = target.read_text(encoding="utf-8")
    old = OLD
    new = NEW
    if old not in raw:
        raise SystemExit(f"reference patch 3: OLD block not found in {target}")
    target.write_text(raw.replace(old, new, 1), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=".", help="repository root")
    args = parser.parse_args()
    apply(Path(args.repo).resolve())


if __name__ == "__main__":
    main()
