"""Check whether a planned Vast job fits the current credit.

The project has no automatic top-up; every rental must leave a reserve for
checkpoint download/destroy time. This is a guard, not a guarantee: the offer
price can change.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
from pathlib import Path

KEY_FILE = Path.home() / "Desktop" / "vastai.txt"


def affordable(dph: float, hours: float, credit: float,
               reserve: float = 1.0) -> dict:
    cost = round(dph * hours, 4)
    remaining = round(credit - cost, 4)
    return {
        "dph": dph,
        "hours": hours,
        "cost": cost,
        "credit": credit,
        "reserve": reserve,
        "remaining": remaining,
        "ok": remaining >= reserve,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dph", type=float, required=True)
    parser.add_argument("--hours", type=float, required=True)
    parser.add_argument("--reserve", type=float, default=1.0)
    parser.add_argument("--key-file", default=str(KEY_FILE))
    args = parser.parse_args()

    key = Path(args.key_file).read_text(encoding="utf-8").splitlines()[0].strip()
    raw = subprocess.check_output(
        ["vastai", "show", "user", "--raw"], text=True,
        env={**os.environ, "VAST_API_KEY": key})
    credit = float(json.loads(raw).get("credit", 0) or 0)
    verdict = affordable(args.dph, args.hours, credit, args.reserve)
    print(json.dumps(verdict, indent=2))
    return 0 if verdict["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
