"""v27 third-domain (GCD) proposal loop on the multi-tool adapter.

One adapter is loaded once and asked to write add_minutes, weekday_of and gcd.
Entries are written to a scratch registry; promotion happens only after the
three-domain gate passes.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "src"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from atomzero.tool_registry import ToolRegistry, code_sha256  # noqa: E402
from atomzero.verifier_pipeline import _load  # noqa: E402
from research import date_tool_tests as date_tests  # noqa: E402
from research import gcd_tool_tests as gcd_tests  # noqa: E402
from research import time_tool_tests as time_tests  # noqa: E402
from research.adapter_hash import adapter_bundle_sha256  # noqa: E402
from research.tool_loop_v26 import feedback_prompt as time_feedback  # noqa: E402
from research.tool_loop_v26 import INITIAL_PROMPT as time_prompt  # noqa: E402
from research.tool_loop_v26_dates import (  # noqa: E402
    INITIAL_PROMPT as date_prompt,
    feedback_prompt as date_feedback,
)
from research.tool_loop_v26_multitool import (  # noqa: E402
    evaluate_holdout,
    file_sha256,
    load_jsonl,
    propose,
)

ADAPTER = "byjameson/atom-zero-1.5b + three-domain-adapter-v26"
STAGE = "three-domain-adapter"

GCD_PROMPT = """You are writing a small Python tool for Atom Zero.
The model fails at the greatest common divisor of two positive integers.
Write only the function, no explanation:

def gcd(a: int, b: int) -> int:
    ...

Rules: return the exact positive GCD, no network and no files. Examples:
gcd(84, 132) -> 12
gcd(17, 5) -> 1
gcd(270, 192) -> 6
"""


def gcd_feedback(attempts: list[dict]) -> str:
    last = attempts[-1]
    lines = ["Your previous gcd function failed these tests:"]
    for failure in last["failures"][:6]:
        args = failure["args"]
        lines.append(
            f"- gcd({args[0]!r}, {args[1]!r}) expected "
            f"{failure['expected']!r}, got {failure['got']!r}")
    if last.get("error"):
        lines.append(f"- execution error: {last['error']}")
    lines.append(
        "Use Euclid's algorithm: while b: a, b = b, a % b; return a. "
        "Return only the full function, no explanation.")
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--adapter", default=str(
        ROOT / "tmp" / "threedomain_adapter_v26" / "adapter"))
    parser.add_argument("--data-dir", default=str(ROOT / "data" / "skills_v26"))
    parser.add_argument("--registry", default=str(
        ROOT / "data" / "tool_registry_threedomain"))
    parser.add_argument("--out", required=True)
    parser.add_argument("--attempts", type=int, default=4)
    args = parser.parse_args(argv)

    data = Path(args.data_dir)
    holdouts = {
        "time": load_jsonl(data / "holdout19.jsonl"),
        "date": load_jsonl(data / "holdout20.jsonl"),
        "gcd": load_jsonl(data / "holdout21.jsonl"),
    }
    train_mix = ROOT / "data" / "tool_adapter_v26_threedomain" / "train_mix.jsonl"
    specs = [
        {
            "domain": "time", "function": "add_minutes",
            "registry_name": "tri_time_add_minutes",
            "description": "Add minutes to a 24-hour HH:MM time.",
            "triggers": ["what time is", "plus", "minutes"],
            "initial_prompt": time_prompt, "feedback": time_feedback,
            "public": time_tests.PUBLIC,
            "validation": time_tests.VALIDATION,
            "hidden": time_tests.HIDDEN,
            "holdout": "holdout19", "holdout_rows": holdouts["time"],
            "holdout_path": data / "holdout19.jsonl",
            "attempts": args.attempts,
        },
        {
            "domain": "date", "function": "weekday_of",
            "registry_name": "tri_date_weekday",
            "description": "Name the weekday of a YYYY-MM-DD date.",
            "triggers": ["what day of the week", "weekday", "date"],
            "initial_prompt": date_prompt, "feedback": date_feedback,
            "public": date_tests.PUBLIC,
            "validation": date_tests.VALIDATION,
            "hidden": date_tests.HIDDEN,
            "holdout": "holdout20", "holdout_rows": holdouts["date"],
            "holdout_path": data / "holdout20.jsonl",
            "attempts": args.attempts,
        },
        {
            "domain": "gcd", "function": "gcd",
            "registry_name": "tri_gcd_integer",
            "description": "Greatest common divisor of two positive integers.",
            "triggers": ["greatest common divisor", "gcd"],
            "initial_prompt": GCD_PROMPT, "feedback": gcd_feedback,
            "public": gcd_tests.PUBLIC,
            "validation": gcd_tests.VALIDATION,
            "hidden": gcd_tests.HIDDEN,
            "holdout": "holdout21", "holdout_rows": holdouts["gcd"],
            "holdout_path": data / "holdout21.jsonl",
            "attempts": args.attempts,
        },
    ]

    print("loading three-domain adapter ...", flush=True)
    adapter_sha = adapter_bundle_sha256(Path(args.adapter))
    model, tokenizer = _load(
        "byjameson/atom-zero-1.5b", {"base": args.adapter}, "cuda", False)

    registry = ToolRegistry.from_dir(args.registry)
    result = {
        "loop": "v27 three-domain adapter proposal",
        "stage": STAGE,
        "adapter": ADAPTER,
        "adapter_sha256": adapter_sha,
        "train_mix_sha256": file_sha256(train_mix),
        "domains": {},
        "all_accepted": True,
        "registry": {},
    }
    for spec in specs:
        record = propose(model, tokenizer, spec)
        holdout = evaluate_holdout(record, spec["holdout_rows"])
        accepted = record["accepted_record"]
        if holdout is not None and holdout["passed"] != holdout["total"]:
            record["accepted"] = False
            result["all_accepted"] = False
        final_code = (accepted or record["attempts"][-1]).get("code") or (
            f"def {spec['function']}(*args, **kwargs):\n"
            "    raise NotImplementedError\n")
        status = "accepted" if record["accepted"] else "rejected"
        entry = {
            "name": spec["registry_name"],
            "version": 1,
            "description": spec["description"],
            "code": final_code,
            "triggers": spec["triggers"],
            "tests": {
                "public": spec["public"],
                "validation": spec["validation"],
                "hidden_sha256": code_sha256(json.dumps(
                    spec["hidden"], sort_keys=True)),
            },
            "provenance": {
                "stage": STAGE,
                "adapter": ADAPTER,
                "adapter_sha256": adapter_sha,
                "domain": spec["domain"],
                "function": spec["function"],
                "prompt_sha256": hashlib.sha256(
                    spec["initial_prompt"].encode()).hexdigest(),
                "accepted_prompt_sha256": (
                    hashlib.sha256(accepted["prompt"].encode()).hexdigest()
                    if accepted is not None else None),
                "attempts": len(record["attempts"]),
                "holdout": spec["holdout"],
                "holdout_sha256": file_sha256(spec["holdout_path"]),
                "train_mix_sha256": file_sha256(train_mix),
                "hidden_tests": len(spec["hidden"]),
                "created_at": datetime.now(timezone.utc).isoformat(),
                "last_error": record["attempts"][-1].get("error"),
            },
            "status": status,
        }
        path = registry.save(entry)
        result["registry"][spec["domain"]] = {
            "path": str(path), "status": status,
            "code_sha256": code_sha256(final_code),
        }
        result["domains"][spec["domain"]] = {
            "function": spec["function"],
            "accepted": record["accepted"],
            "attempts": len(record["attempts"]),
            "prompt": spec["initial_prompt"],
            "accepted_prompt": accepted["prompt"] if accepted else None,
            "code": final_code,
            "public": accepted.get("public") if accepted else None,
            "validation": accepted.get("validation") if accepted else None,
            "hidden": accepted.get("hidden") if accepted else None,
            "holdout": holdout,
        }
        if not record["accepted"]:
            result["all_accepted"] = False

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps({
        "all_accepted": result["all_accepted"],
        "domains": {name: {
            "accepted": item["accepted"],
            "attempts": item["attempts"],
            "hidden": item["hidden"],
            "holdout": None if item["holdout"] is None else {
                "passed": item["holdout"]["passed"],
                "total": item["holdout"]["total"]},
        } for name, item in result["domains"].items()},
        "registry": result["registry"],
    }, indent=2), flush=True)
    return 0 if result["all_accepted"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
