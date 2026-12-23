"""Reference patch 3: accepted_tools._compile provenance validation."""
from __future__ import annotations

import argparse
from pathlib import Path

TARGET = "src/atomzero/accepted_tools.py"
OLD = '''    return {"name": name, "function": function, "fn": fn,
            "version": raw_version,
            "provenance": dict(item.get("provenance") or {})}
'''
NEW = '''    raw_provenance = item.get("provenance")
    if raw_provenance is None:
        provenance = {}
    elif not isinstance(raw_provenance, dict):
        raise AcceptedToolError(f"{name}: provenance must be an object")
    else:
        provenance = dict(raw_provenance)
    return {"name": name, "function": function, "fn": fn,
            "version": raw_version,
            "provenance": provenance}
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
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
