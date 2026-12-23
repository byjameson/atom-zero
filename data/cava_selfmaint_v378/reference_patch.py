"""Reference patch 3: handle OverflowError per spec in coverage_report."""
from __future__ import annotations

import argparse
from pathlib import Path

TARGET = "src/atomzero/aisc_coverage.py"
OLD = '''        try:
            definition = load_spec(path)
            entries.append(spec_coverage(definition, project_root))
        except (OSError, ValueError, TypeError, KeyError) as exc:
'''
NEW = '''        try:
            definition = load_spec(path)
            entries.append(spec_coverage(definition, project_root))
        except (OSError, ValueError, TypeError, KeyError, OverflowError) as exc:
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
