"""Copy accepted tool-adapter, multi-tool-adapter or three-domain-adapter tools
into the package.

Only entries with ``status == accepted`` and a supported provenance stage are
copied. Canonical tool names are mapped to their runtime functions; archive or
history entries are skipped. The package JSON is what the product route loads.
Run this after a proposal loop (and, for the multi-tool stage, after promotion);
the product gate verifies that the copied code hash matches the registry.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "src"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from atomzero.tool_registry import ToolRegistry, code_sha256  # noqa: E402

FUNCTIONS = {
    "time_add_minutes": "add_minutes",
    "date_weekday": "weekday_of",
    "gcd_integer": "gcd",
    "collatz_integer": "collatz_steps",
    "fibonacci_integer": "fib",
    "factorial_integer": "factorial",
    "prime_integer": "prime_count",
    "modpow_integer": "mod_pow",
}
HOLDOUTS = {
    "time_add_minutes": "holdout17",
    "date_weekday": "holdout18",
    "gcd_integer": "holdout21",
    "collatz_integer": "holdout22",
    "fibonacci_integer": "holdout23",
    "factorial_integer": "holdout24",
    "prime_integer": "holdout25",
    "modpow_integer": "holdout26",
}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry",
                        default=str(ROOT / "data" / "tool_registry"))
    parser.add_argument("--out", default=str(
        ROOT / "src" / "atomzero" / "accepted_tools.json"))
    args = parser.parse_args(argv)

    registry = ToolRegistry.from_dir(args.registry)
    tools = []
    for entry in sorted(registry.tools, key=lambda item: item["name"]):
        provenance = entry.get("provenance") or {}
        if entry.get("status") != "accepted":
            continue
        if provenance.get("stage") not in ("tool-adapter",
                                           "multi-tool-adapter",
                                           "three-domain-adapter",
                                           "four-domain-adapter",
                                           "five-domain-adapter",
                                           "six-domain-adapter",
                                           "seven-domain-adapter",
                                           "eight-domain-adapter"):
            continue
        function = FUNCTIONS.get(entry["name"])
        if function is None:
            continue
        tools.append({
            "name": entry["name"],
            "function": function,
            "version": entry["version"],
            "code": entry["code"],
            "code_sha256": code_sha256(entry["code"]),
            "provenance": {
                "stage": provenance.get("stage"),
                "adapter": provenance.get("adapter"),
                "holdout": provenance.get("holdout") or HOLDOUTS.get(
                    entry["name"]),
            },
        })
    if not tools:
        raise SystemExit("no accepted tool-adapter entries")
    payload = {"schema": 1, "tools": tools}
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.name + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    os.replace(tmp, out)
    print(json.dumps({"out": str(out), "tools": [
        {"name": tool["name"], "sha256": tool["code_sha256"]}
        for tool in tools]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
