"""Run the final product gate with the eight-domain stage/v9 requirements."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "src"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from research.product_route_gate import main  # noqa: E402


if __name__ == "__main__":
    raise SystemExit(main([
        "--out", str(ROOT / "research" / "results"
                     / "product_route_gate_eightdomain_final.json"),
        "--require-stage", "eight-domain-adapter",
        "--require-version", "9",
    ]))
