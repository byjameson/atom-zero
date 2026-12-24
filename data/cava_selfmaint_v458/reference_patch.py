"""Reference patch 3: propose_plan wraps deep provider JSON RecursionError."""
from __future__ import annotations

import argparse
from pathlib import Path

TARGET = "src/atomzero/tool_planner.py"
OLD = """    value = _extract_json(raw)
    if isinstance(value, dict):
        if set(value) != {"steps"}:
            raise ToolPlanError("provider plan must contain only 'steps'")
        value = value["steps"]
    return validate_plan(value)
"""
NEW = """    try:
        value = _extract_json(raw)
    except RecursionError as exc:
        raise ToolPlanError(
            "provider returned JSON nested too deeply") from exc
    if isinstance(value, dict):
        if set(value) != {"steps"}:
            raise ToolPlanError("provider plan must contain only 'steps'")
        value = value["steps"]
    return validate_plan(value)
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
    if applied.count(NEW) != 1 or applied.count(OLD) != 0:
        raise SystemExit(f"verification failed for {path}")
    print(f"patched {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
