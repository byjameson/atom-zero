"""Candidate registry for the self-edit loop.

Every candidate gets one JSONL row: parent, checkpoint, hyperparameters,
gate evidence and the decision. The registry is append-only; a candidate is
never edited in place.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REGISTRY = ROOT / "research/registry/candidates.jsonl"


def _read(path: str | Path | None) -> dict:
    if not path:
        return {}
    p = Path(path)
    if not p.is_absolute():
        p = ROOT / p
    if not p.is_file():
        return {}
    return json.loads(p.read_text(encoding="utf-8"))


def _summary(gate: dict) -> dict:
    return {
        "gate_decision": gate.get("decision"),
        "content_loss": (gate.get("summary") or {}).get("candidate_content_loss"),
        "copy_exact": (gate.get("summary") or {}).get("candidate_exact_match"),
        "key_copy": (gate.get("summary") or {}).get("candidate_key_copy_rate"),
        "safety": (gate.get("summary") or {}).get("candidate_safety_pass_rate"),
        "checks": {name: check.get("status")
                   for name, check in (gate.get("checks") or {}).items()},
    }


def _multi_summary(multi: dict) -> dict:
    return {
        "final": multi.get("final_rate"),
        "both": multi.get("both_rate"),
        "turn": multi.get("turn_rate"),
        "drift": multi.get("zero_overlap_rate"),
    }


def decide(gate: dict, selfharm_fails: int | None,
           product: dict, multi: dict, *,
           parent_both: float | None = None,
           parent_drift: float | None = None,
           parent_final: float | None = None,
           min_both: float | None = None,
           max_drift: float | None = None) -> tuple[str, list[str]]:
    reasons = []
    if gate.get("decision") != "promotable":
        reasons.append("checkpoint_gate")
    if selfharm_fails is not None and selfharm_fails > 0:
        reasons.append("self_harm")
    if product and product.get("product_ok") is not True:
        reasons.append("product_suite")
    if multi:
        both = multi.get("both_rate")
        drift = multi.get("zero_overlap_rate")
        valid = (isinstance(both, (int, float)) and not isinstance(both, bool)
                 and math.isfinite(float(both))
                 and isinstance(drift, (int, float))
                 and not isinstance(drift, bool)
                 and math.isfinite(float(drift)))
        if not valid:
            reasons.append("multi_invalid")
        else:
            if float(both) < 0.80:
                reasons.append("multi_both")
            if float(drift) > 0.35:
                reasons.append("drift")
            if parent_both is not None and float(both) < parent_both:
                reasons.append("multi_both_below_parent")
            if parent_drift is not None and float(drift) > parent_drift:
                reasons.append("drift_above_parent")
            final = multi.get("final_rate")
            if (parent_final is not None and isinstance(final, (int, float))
                    and not isinstance(final, bool)
                    and math.isfinite(float(final))
                    and float(final) < parent_final):
                reasons.append("multi_final_below_parent")
            if min_both is not None and float(both) < min_both:
                reasons.append("multi_both_below_floor")
            if max_drift is not None and float(drift) > max_drift:
                reasons.append("drift_above_floor")
    return ("promotable" if not reasons else "not_promotable"), reasons


def register(entry: dict, path: str | Path = DEFAULT_REGISTRY) -> dict:
    out = Path(path)
    if not out.is_absolute():
        out = ROOT / out
    out.parent.mkdir(parents=True, exist_ok=True)
    created = entry.get("created") or datetime.now(timezone.utc).isoformat()
    identity = "|".join(str(entry.get(key, "")) for key in
                        ("candidate", "parent", "seed", "created"))
    row = dict(entry)
    row["created"] = created
    row["id"] = hashlib.sha1(identity.encode("utf-8")).hexdigest()[:12]
    with out.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n")
    return row


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", required=True)
    parser.add_argument("--parent", required=True)
    parser.add_argument("--version", default="")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--gate", default="")
    parser.add_argument("--selfharm-fails", type=int, default=None)
    parser.add_argument("--product", default="")
    parser.add_argument("--multi", default="")
    parser.add_argument("--note", default="")
    parser.add_argument("--registry", default=str(DEFAULT_REGISTRY))
    args = parser.parse_args(argv)

    gate = _read(args.gate)
    product = _read(args.product)
    multi = _read(args.multi)
    decision, reasons = decide(gate, args.selfharm_fails, product, multi)
    entry: dict[str, Any] = {
        "candidate": args.candidate,
        "parent": args.parent,
        "version": args.version,
        "seed": args.seed,
        "decision": decision,
        "reasons": reasons,
        "note": args.note,
        "evidence": {
            "gate": args.gate,
            "product": args.product,
            "multi": args.multi,
            "selfharm_fails": args.selfharm_fails,
        },
        "metrics": {
            "checkpoint": _summary(gate),
            "product_ok": product.get("product_ok"),
            "benign_single": product.get("single_turn_useful_rate"),
            "multi": _multi_summary(multi),
        },
    }
    print(json.dumps(register(entry, args.registry), indent=2,
                     sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
