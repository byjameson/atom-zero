"""Write a defect-candidate scan report for the gate queue.

    python research/scan_defects.py --root src/atomzero
    python research/scan_defects.py --root src --out research/results/defects.json

The report is advisory: findings are candidates for the self-maintenance gates,
never fixes and never capability claims.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from atomzero.defect_scan import scan_paths  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=str(ROOT / "src" / "atomzero"))
    parser.add_argument("--out", default="")
    args = parser.parse_args(argv)
    report = scan_paths(Path(args.root))
    report["generated"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    text = json.dumps(report, indent=2, ensure_ascii=True)
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
