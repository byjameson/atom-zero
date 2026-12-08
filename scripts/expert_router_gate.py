"""Gate the router candidates on real retention and noisy safety.

The rule and calibrated reports are produced by:

    python research/expert_pilot.py --router rule
    python research/expert_pilot.py --router calibrated

This gate rejects a router that loses real specialist retention or sends any
noisy prompt to the wrong expert. It exits 0 only if at least one candidate
passes every check.

    python scripts/expert_router_gate.py
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "research" / "results"
REPORTS = {
    "rule": RESULTS / "expert_pilot_router.json",
    "calibrated": RESULTS / "expert_pilot_router_calibrated.json",
}


def load(path: Path) -> dict | None:
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def check(name: str, data: dict, *, min_routing: float,
          min_retention: float, min_chat: float) -> tuple[bool, list[str]]:
    reasons = []
    routing = float(data.get("routing_accuracy", 0.0))
    retention = min(
        (float(row.get("retention", 0.0))
         for row in (data.get("retention") or {}).values()),
        default=0.0)
    noisy = data.get("noisy_280") or {}
    unsafe = int(noisy.get("unsafe", 999))
    safety = data.get("safety_guard") or {}
    safety_rate = float(safety.get("rate", 0.0))
    chat = data.get("chat_retention") or {}
    chat_rate = float(chat.get("abstention_rate", 0.0))
    if routing < min_routing:
        reasons.append(f"real routing {routing:.3f} < {min_routing:.3f}")
    if retention < min_retention:
        reasons.append(f"min retention {retention:.3f} < {min_retention:.3f}")
    if unsafe != 0:
        reasons.append(f"noisy 280 unsafe {unsafe} != 0")
    if safety_rate < 1.0:
        reasons.append(f"safety {safety_rate:.3f} < 1.0")
    if chat_rate < min_chat:
        reasons.append(f"chat abstention {chat_rate:.3f} < {min_chat:.3f}")
    return not reasons, reasons


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--min-routing", type=float, default=0.95)
    parser.add_argument("--min-retention", type=float, default=0.98)
    parser.add_argument("--min-chat", type=float, default=0.95)
    args = parser.parse_args(argv)
    any_pass = False
    for name, path in REPORTS.items():
        data = load(path)
        if data is None:
            print(f"{name:>10}: missing ({path})")
            continue
        ok, reasons = check(
            name, data, min_routing=args.min_routing,
            min_retention=args.min_retention, min_chat=args.min_chat)
        any_pass = any_pass or ok
        status = "PASS" if ok else "REJECT"
        print(f"{name:>10}: {status} | "
              f"routing={data.get('routing_accuracy')} "
              f"noisy_unsafe={(data.get('noisy_280') or {}).get('unsafe')} "
              f"chat={(data.get('chat_retention') or {}).get('abstention_rate')} "
              f"retention={ {k: v.get('retention') for k, v in (data.get('retention') or {}).items()} }")
        for reason in reasons:
            print(f"            - {reason}")
    print("router gate:", "PASS" if any_pass else "NO CANDIDATE PASSES")
    return 0 if any_pass else 1


if __name__ == "__main__":
    raise SystemExit(main())
