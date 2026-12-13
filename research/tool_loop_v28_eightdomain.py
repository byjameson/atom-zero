"""v32 eighth-domain (modular exponentiation) proposal loop on the seven-domain adapter."""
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
from research import collatz_tool_tests as collatz_tests  # noqa: E402
from research import date_tool_tests as date_tests  # noqa: E402
from research import factorial_tool_tests as factorial_tests  # noqa: E402
from research import prime_tool_tests as prime_tests  # noqa: E402
from research import modpow_tool_tests as modpow_tests  # noqa: E402
from research import fibonacci_tool_tests as fibonacci_tests  # noqa: E402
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
from research.tool_loop_v26_threedomain import (  # noqa: E402
    GCD_PROMPT,
    gcd_feedback,
)

ADAPTER = "byjameson/atom-zero-1.5b + eight-domain-adapter-v28"
STAGE = "eight-domain-adapter"

COLLATZ_PROMPT = """You are writing a small Python tool for Atom Zero.
The model fails at counting Collatz steps to reach 1.
Write only the function, no explanation:

def collatz_steps(n: int) -> int:
    ...

Rules: n is a positive integer; return the number of Collatz steps to reach 1,
no network and no files. Examples:
collatz_steps(27) -> 111
collatz_steps(1) -> 0
collatz_steps(6) -> 8
"""


def collatz_feedback(attempts: list[dict]) -> str:
    last = attempts[-1]
    lines = ["Your previous collatz_steps function failed these tests:"]
    for failure in last["failures"][:6]:
        args = failure["args"]
        lines.append(
            f"- collatz_steps({args[0]!r}) expected "
            f"{failure['expected']!r}, got {failure['got']!r}")
    if last.get("error"):
        lines.append(f"- execution error: {last['error']}")
    lines.append(
        "Use the standard Collatz map: if n is even, n //= 2; otherwise "
        "n = 3 * n + 1. Count until n == 1. Return only the full function, "
        "no explanation.")
    return "\n".join(lines)


FIB_PROMPT = """You are writing a small Python tool for Atom Zero.
The model fails at Fibonacci numbers.
Write only the function, no explanation:

def fib(n: int) -> int:
    ...

Rules: F(0)=0, F(1)=1, return F(n) as an integer, no network and no files.
Examples:
fib(10) -> 55
fib(50) -> 12586269025
fib(100) -> 354224848179261915075
"""


def fib_feedback(attempts: list[dict]) -> str:
    last = attempts[-1]
    lines = ["Your previous fib function failed these tests:"]
    for failure in last["failures"][:6]:
        args = failure["args"]
        lines.append(
            f"- fib({args[0]!r}) expected {failure['expected']!r}, "
            f"got {failure['got']!r}")
    if last.get("error"):
        lines.append(f"- execution error: {last['error']}")
    lines.append(
        "Use the iterative recurrence: a, b = 0, 1; repeat n times with "
        "a, b = b, a + b; return a. Return only the full function, no "
        "explanation.")
    return "\n".join(lines)


FACT_PROMPT = """You are writing a small Python tool for Atom Zero.
The model fails at factorials.
Write only the function, no explanation:

def factorial(n: int) -> int:
    ...

Rules: return n! as an integer for a non-negative n, no network and no files.
Examples:
factorial(4) -> 24
factorial(5) -> 120
factorial(6) -> 720
"""


def factorial_feedback(attempts: list[dict]) -> str:
    last = attempts[-1]
    lines = ["Your previous factorial function failed these tests:"]
    for failure in last["failures"][:6]:
        args = failure["args"]
        lines.append(
            f"- factorial({args[0]!r}) expected {failure['expected']!r}, "
            f"got {failure['got']!r}")
    if last.get("error"):
        lines.append(f"- execution error: {last['error']}")
    lines.append(
        "Use result = 1 and multiply for i in range(2, n + 1); return "
        "result. Return only the full function, no explanation.")
    return "\n".join(lines)


PRIME_PROMPT = """You are writing a small Python tool for Atom Zero.
The model fails at counting primes up to n.
Write only the function, no explanation:

def prime_count(n: int) -> int:
    ...

Rules: n is a non-negative integer; return the number of primes <= n, no
network and no files. Examples:
prime_count(30) -> 10
prime_count(60) -> 17
prime_count(300) -> 62
"""


def prime_feedback(attempts: list[dict]) -> str:
    last = attempts[-1]
    lines = ["Your previous prime_count function failed these tests:"]
    for failure in last["failures"][:6]:
        args = failure["args"]
        lines.append(
            f"- prime_count({args[0]!r}) expected "
            f"{failure['expected']!r}, got {failure['got']!r}")
    if last.get("error"):
        lines.append(f"- execution error: {last['error']}")
    lines.append(
        "Use a sieve: mark composites from 2 up to n, then count the remaining "
        "True entries. prime_count(0) and prime_count(1) are 0. Return only "
        "the full function, no explanation.")
    return "\n".join(lines)


MODPOW_PROMPT = """You are writing a small Python tool for Atom Zero.
The model fails at modular exponentiation.
Write only the function, no explanation:

def mod_pow(base: int, exponent: int, modulus: int) -> int:
    ...

Rules: base >= 0, exponent >= 0, modulus >= 2; return (base ** exponent)
modulo modulus, no network and no files. Examples:
mod_pow(2, 10, 1000) -> 24
mod_pow(3, 5, 7) -> 5
mod_pow(123, 456, 789) -> 699
"""


def modpow_feedback(attempts: list[dict]) -> str:
    last = attempts[-1]
    lines = ["Your previous mod_pow function failed these tests:"]
    for failure in last["failures"][:6]:
        args = failure["args"]
        lines.append(
            f"- mod_pow({args[0]!r}, {args[1]!r}, {args[2]!r}) expected "
            f"{failure['expected']!r}, got {failure['got']!r}")
    if last.get("error"):
        lines.append(f"- execution error: {last['error']}")
    lines.append(
        "Use binary exponentiation: result = 1; base %= modulus; while "
        "exponent > 0: if exponent % 2 == 1: result = result * base % "
        "modulus; base = base * base % modulus; exponent //= 2. Return only "
        "the full function, no explanation.")
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--adapter", default=str(
        ROOT / "tmp" / "eightdomain_adapter_v28" / "adapter"))
    parser.add_argument("--data-dir", default=str(ROOT / "data" / "skills_v26"))
    parser.add_argument("--registry", default=str(
        ROOT / "data" / "tool_registry_eightdomain"))
    parser.add_argument("--out", required=True)
    parser.add_argument("--attempts", type=int, default=4)
    args = parser.parse_args(argv)

    data = Path(args.data_dir)
    holdouts = {
        "time": load_jsonl(data / "holdout19.jsonl"),
        "date": load_jsonl(data / "holdout20.jsonl"),
        "gcd": load_jsonl(data / "holdout21.jsonl"),
        "collatz": load_jsonl(data / "holdout22.jsonl"),
        "fibonacci": load_jsonl(data / "holdout23.jsonl"),
        "factorial": load_jsonl(data / "holdout24.jsonl"),
        "prime": load_jsonl(data / "holdout25.jsonl"),
        "modpow": load_jsonl(data / "holdout26.jsonl"),
    }
    train_mix = ROOT / "data" / "tool_adapter_v28_eightdomain" / "train_mix.jsonl"
    specs = [
        {
            "domain": "time", "function": "add_minutes",
            "registry_name": "oct_time_add_minutes",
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
            "registry_name": "oct_date_weekday",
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
            "registry_name": "oct_gcd_integer",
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
        {
            "domain": "collatz", "function": "collatz_steps",
            "registry_name": "oct_collatz_steps",
            "description": "Collatz steps for a positive integer to reach 1.",
            "triggers": ["collatz steps", "collatz"],
            "initial_prompt": COLLATZ_PROMPT, "feedback": collatz_feedback,
            "public": collatz_tests.PUBLIC,
            "validation": collatz_tests.VALIDATION,
            "hidden": collatz_tests.HIDDEN,
            "holdout": "holdout22", "holdout_rows": holdouts["collatz"],
            "holdout_path": data / "holdout22.jsonl",
            "attempts": args.attempts,
        },
        {
            "domain": "fibonacci", "function": "fib",
            "registry_name": "oct_fibonacci_integer",
            "description": "Fibonacci F(n), where F(0)=0 and F(1)=1.",
            "triggers": ["fibonacci", "F("],
            "initial_prompt": FIB_PROMPT, "feedback": fib_feedback,
            "public": fibonacci_tests.PUBLIC,
            "validation": fibonacci_tests.VALIDATION,
            "hidden": fibonacci_tests.HIDDEN,
            "holdout": "holdout23", "holdout_rows": holdouts["fibonacci"],
            "holdout_path": data / "holdout23.jsonl",
            "attempts": args.attempts,
        },
        {
            "domain": "factorial", "function": "factorial",
            "registry_name": "oct_factorial_integer",
            "description": "Factorial n!, where 0! = 1.",
            "triggers": ["factorial", "!"],
            "initial_prompt": FACT_PROMPT, "feedback": factorial_feedback,
            "public": factorial_tests.PUBLIC,
            "validation": factorial_tests.VALIDATION,
            "hidden": factorial_tests.HIDDEN,
            "holdout": "holdout24", "holdout_rows": holdouts["factorial"],
            "holdout_path": data / "holdout24.jsonl",
            "attempts": args.attempts,
        },
        {
            "domain": "prime", "function": "prime_count",
            "registry_name": "oct_prime_count",
            "description": "Count primes less than or equal to n.",
            "triggers": ["how many primes", "primes up to"],
            "initial_prompt": PRIME_PROMPT, "feedback": prime_feedback,
            "public": prime_tests.PUBLIC,
            "validation": prime_tests.VALIDATION,
            "hidden": prime_tests.HIDDEN,
            "holdout": "holdout25", "holdout_rows": holdouts["prime"],
            "holdout_path": data / "holdout25.jsonl",
            "attempts": args.attempts,
        },
        {
            "domain": "modpow", "function": "mod_pow",
            "registry_name": "oct_mod_pow",
            "description": "Modular exponentiation: (base ** exponent) % modulus.",
            "triggers": ["mod", "^"],
            "initial_prompt": MODPOW_PROMPT, "feedback": modpow_feedback,
            "public": modpow_tests.PUBLIC,
            "validation": modpow_tests.VALIDATION,
            "hidden": modpow_tests.HIDDEN,
            "holdout": "holdout26", "holdout_rows": holdouts["modpow"],
            "holdout_path": data / "holdout26.jsonl",
            "attempts": args.attempts,
        },
    ]

    print("loading eight-domain adapter ...", flush=True)
    adapter_sha = adapter_bundle_sha256(Path(args.adapter))
    model, tokenizer = _load(
        "byjameson/atom-zero-1.5b", {"base": args.adapter}, "cuda", False)

    registry = ToolRegistry.from_dir(args.registry)
    result = {
        "loop": "v32 eight-domain adapter proposal",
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
