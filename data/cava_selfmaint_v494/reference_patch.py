"""Reference patch 3: self_improve._load_signals wraps deep JSON RecursionError."""
from __future__ import annotations

import argparse
from pathlib import Path

TARGET = "src/atomzero/self_improve.py"
OLD = (
    '    data = json.loads(raw)\n'
    '    if not isinstance(data, dict):\n'
    '        raise RunnerError("signals must be a JSON object")\n'
    '    return data\n'
)
NEW = (
    '    try:\n'
    '        data = json.loads(raw)\n'
    '    except RecursionError as exc:\n'
    '        raise RunnerError("signals JSON is nested too deeply") from exc\n'
    '    if not isinstance(data, dict):\n'
    '        raise RunnerError("signals must be a JSON object")\n'
    '    return data\n'
)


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
    applied = path.read_bytes().decode("utf-8").replace("\r\n", "\n")
    if applied.count(NEW) != 1 or applied == text:
        raise SystemExit(f"verification failed for {path}")
    print(f"patched {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
