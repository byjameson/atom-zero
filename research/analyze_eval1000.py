"""Compare 1,000-row multi-turn per-row outcomes with paired statistics.

Each per-row file is written by ``multi_turn_eval_v3.py --per-row-out`` and has
``turns`` (list of useful flags), ``both`` and ``zero_overlap``. The final-turn
flag is ``turns[-1]``.
"""
from __future__ import annotations

import argparse
import glob
import json
import math
import random
from pathlib import Path


def _load(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _final(row: dict) -> int:
    turns = row.get("turns") or []
    if not turns:
        return 0
    first = turns[0]
    return int(bool(first.get("useful"))) if isinstance(first, dict) else int(bool(first))


def _rate(rows: list[dict], key: str) -> float:
    return sum(int(bool(row.get(key))) for row in rows) / max(1, len(rows))


def _mcnemar(b: int, c: int) -> float:
    """Exact two-sided McNemar p-value for discordant counts b and c."""
    n = b + c
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, k) for k in range(0, min(b, c) + 1)) / (2 ** n)
    return min(1.0, 2.0 * tail)


def _bootstrap_delta(base: list[int], cand: list[int], seed: int = 44,
                     rounds: int = 2000) -> tuple[float, float]:
    rng = random.Random(seed)
    n = len(base)
    deltas = []
    for _ in range(rounds):
        idx = [rng.randrange(n) for _ in range(n)]
        b = sum(base[i] for i in idx) / n
        c = sum(cand[i] for i in idx) / n
        deltas.append(c - b)
    deltas.sort()
    lo = deltas[int(0.025 * rounds)]
    hi = deltas[int(0.975 * rounds) - 1]
    return lo, hi


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", required=True)
    parser.add_argument("--candidates", required=True,
                        help="glob for candidate per-row JSONL files")
    parser.add_argument("--out", default="")
    args = parser.parse_args()
    base_rows = _load(Path(args.baseline))
    base_final = [_final(row) for row in base_rows]
    base_both = [int(bool(row.get("both"))) for row in base_rows]
    base_zero = sum(int(row.get("zero_overlap", 0)) for row in base_rows)
    base_turns = sum(len(row.get("turns", [])) for row in base_rows)
    out = {
        "baseline": args.baseline,
        "examples": len(base_rows),
        "baseline_final_rate": sum(base_final) / len(base_final),
        "baseline_both_rate": sum(base_both) / len(base_both),
        "baseline_drift_rate": base_zero / max(1, base_turns),
        "candidates": {},
    }
    for name in sorted(glob.glob(args.candidates)):
        rows = _load(Path(name))
        if len(rows) != len(base_rows):
            raise SystemExit(f"length mismatch: {name}")
        cand_final = [_final(row) for row in rows]
        cand_both = [int(bool(row.get("both"))) for row in rows]
        cand_zero = sum(int(row.get("zero_overlap", 0)) for row in rows)
        cand_turns = sum(len(row.get("turns", [])) for row in rows)
        b = sum(1 for x, y in zip(base_final, cand_final) if x == 1 and y == 0)
        c = sum(1 for x, y in zip(base_final, cand_final) if x == 0 and y == 1)
        lo, hi = _bootstrap_delta(base_final, cand_final)
        entry = {
            "final_rate": sum(cand_final) / len(cand_final),
            "both_rate": sum(cand_both) / len(cand_both),
            "drift_rate": cand_zero / max(1, cand_turns),
            "final_delta": (sum(cand_final) - sum(base_final)) / len(base_final),
            "both_delta": (sum(cand_both) - sum(base_both)) / len(base_both),
            "drift_delta": cand_zero / max(1, cand_turns) - base_zero / max(1, base_turns),
            "mcnemar_b": b,
            "mcnemar_c": c,
            "mcnemar_p": _mcnemar(b, c),
            "final_delta_ci95": [lo, hi],
        }
        out["candidates"][Path(name).name] = entry
    text = json.dumps(out, indent=2, sort_keys=True) + "\n"
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
