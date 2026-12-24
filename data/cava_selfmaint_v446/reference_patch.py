"""Reference patch 3: load_jsonl wraps deep JSON RecursionError as ValueError."""
from __future__ import annotations

import argparse
from pathlib import Path

TARGET = "src/atomzero/reliability.py"
OLD = """        try:
            entry = json.loads(line, object_pairs_hook=_reject_duplicate_pairs)
        except (json.JSONDecodeError, ValueError) as exc:
            raise ValueError(f"{target}:{line_no}: invalid JSON: {exc}") from exc
"""
NEW = """        try:
            entry = json.loads(line, object_pairs_hook=_reject_duplicate_pairs)
        except (json.JSONDecodeError, ValueError) as exc:
            raise ValueError(f"{target}:{line_no}: invalid JSON: {exc}") from exc
        except RecursionError as exc:
            raise ValueError(
                f"{target}:{line_no}: invalid JSON: nesting too deep"
            ) from exc
"""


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
    if applied.count(NEW) != 1 or applied.count(
            "        except RecursionError as exc:\n"
            "            raise ValueError(\n"
            "                f\"{target}:{line_no}: invalid JSON: nesting too deep\"\n"
            "            ) from exc\n") != 1:
        raise SystemExit(f"verification failed for {path}")
    print(f"patched {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
