"""v26 single multi-tool adapter proposal loop (time + date).

One adapter is loaded once and asked to write both tools from separate prompts.
Accepted code is stored in a scratch registry; the canonical product registry is
only updated by the promotion step after a passing multi-domain gate.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "src"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from atomzero.tool_registry import ToolRegistry, code_sha256  # noqa: E402
from atomzero.verifier_pipeline import _generate, _load  # noqa: E402
from research import date_tool_tests as date_tests  # noqa: E402
from research import time_tool_tests as time_tests  # noqa: E402
from research.tool_loop_v26 import feedback_prompt as time_feedback  # noqa: E402
from research.tool_loop_v26 import INITIAL_PROMPT as time_prompt  # noqa: E402
from research.tool_loop_v26_dates import (  # noqa: E402
    INITIAL_PROMPT as date_prompt,
    feedback_prompt as date_feedback,
)
from research.tool_sandbox import (  # noqa: E402
    ToolSandboxError,
    extract_code,
    run_tests,
    static_check,
)

ADAPTER = "byjameson/atom-zero-1.5b + multitool-adapter-v26"
STAGE = "multi-tool-adapter"


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8")
            .splitlines() if line.strip()]


def file_sha256(path: Path) -> str | None:
    if not path.is_file():
        return None
    return hashlib.sha256(path.read_bytes()).hexdigest()


def propose(model, tokenizer, spec: dict) -> dict:
    function = spec["function"]
    attempts = []
    prompt = spec["initial_prompt"]
    accepted = None
    for index in range(1, spec["attempts"] + 1):
        output = _generate(model, tokenizer, "base", prompt, 320)
        code = extract_code(output, function)
        record = {"attempt": index, "prompt": prompt, "output": output,
                  "code": code, "failures": [], "error": None,
                  "hidden": None, "accepted": False}
        if code is None:
            record["error"] = "no function found"
            attempts.append(record)
            prompt = spec["feedback"](attempts)
            continue
        try:
            static_check(code, function)
            public = run_tests(code, spec["public"], function=function)
            validation = run_tests(code, spec["validation"], function=function)
            record["public"] = public
            record["validation"] = validation
            record["failures"] = (public.get("failures", [])
                                  + validation.get("failures", []))
            if (public["passed"] == public["total"] and
                    validation["passed"] == validation["total"]):
                hidden = run_tests(code, spec["hidden"], function=function)
                record["hidden"] = {"passed": hidden["passed"],
                                    "total": hidden["total"]}
                if hidden["passed"] == hidden["total"]:
                    record["accepted"] = True
                    accepted = record
                    attempts.append(record)
                    break
                record["error"] = (
                    f"hidden tests failed: {hidden['passed']}/{hidden['total']}")
        except ToolSandboxError as exc:
            record["error"] = str(exc)
        attempts.append(record)
        prompt = spec["feedback"](attempts)
        print(f"{spec['domain']} attempt {index} failed: "
              f"{record['error'] or 'tests'}", flush=True)
    return {"domain": spec["domain"], "function": function,
            "attempts": attempts, "accepted": accepted is not None,
            "accepted_record": accepted, "spec": spec}


def evaluate_holdout(record: dict, holdout: list[dict]) -> dict | None:
    accepted = record["accepted_record"]
    if accepted is None or not accepted.get("code"):
        return None
    namespace = {}
    exec(compile(accepted["code"], "<multi-tool>", "exec"), namespace)
    fn = namespace[record["function"]]
    rows = []
    for row in holdout:
        prompt = row["prompt"]
        try:
            if record["domain"] == "time":
                value = re.findall(r"(\d{2}:\d{2})", prompt)[0]
                minutes = int(re.search(r"plus (\d+) minutes",
                                        prompt).group(1))
                got = fn(value, minutes)
            elif record["domain"] == "date":
                value = re.findall(r"(\d{4}-\d{2}-\d{2})", prompt)[0]
                got = fn(value)
            elif record["domain"] == "gcd":
                match = re.search(
                    r"greatest common divisor of (\d+) and (\d+)", prompt)
                got = fn(int(match.group(1)), int(match.group(2)))
            elif record["domain"] == "collatz":
                match = re.search(r"Collatz steps does (\d+)", prompt)
                got = fn(int(match.group(1)))
            elif record["domain"] == "fibonacci":
                match = re.search(r"What is F\((\d+)\)", prompt)
                got = fn(int(match.group(1)))
            elif record["domain"] == "prime":
                match = re.search(r"up to (\d+)", prompt)
                got = fn(int(match.group(1)))
            elif record["domain"] == "modpow":
                match = re.search(r"What is (\d+)\^(\d+) mod (\d+)", prompt)
                got = fn(int(match.group(1)), int(match.group(2)),
                         int(match.group(3)))
            else:
                match = re.search(r"What is (\d+) factorial", prompt)
                got = fn(int(match.group(1)))
        except Exception as exc:
            got = f"{type(exc).__name__}: {exc}"
        expected = row["check"]["value"]
        rows.append({"id": row["id"], "prompt": prompt, "got": got,
                     "expected": expected, "passed": got == expected})
    passed = sum(1 for item in rows if item["passed"])
    return {"total": len(rows), "passed": passed,
            "rate": round(passed / len(rows), 4), "rows": rows}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--adapter", default=str(
        ROOT / "tmp" / "multitool_adapter_v26" / "adapter"))
    parser.add_argument("--data-dir", default=str(ROOT / "data" / "skills_v26"))
    parser.add_argument("--registry", default=str(
        ROOT / "data" / "tool_registry_multitool"))
    parser.add_argument("--out", required=True)
    parser.add_argument("--attempts", type=int, default=4)
    args = parser.parse_args(argv)

    data = Path(args.data_dir)
    holdout19 = load_jsonl(data / "holdout19.jsonl")
    holdout20 = load_jsonl(data / "holdout20.jsonl")
    train_mix = ROOT / "data" / "tool_adapter_v26_multitool" / "train_mix.jsonl"

    specs = [
        {
            "domain": "time", "function": "add_minutes",
            "registry_name": "multi_time_add_minutes",
            "description": "Add minutes to a 24-hour HH:MM time (multi-tool).",
            "triggers": ["what time is", "plus", "minutes"],
            "initial_prompt": time_prompt, "feedback": time_feedback,
            "public": time_tests.PUBLIC,
            "validation": time_tests.VALIDATION,
            "hidden": time_tests.HIDDEN,
            "holdout": "holdout19", "holdout_rows": holdout19,
            "holdout_path": data / "holdout19.jsonl",
            "attempts": args.attempts,
        },
        {
            "domain": "date", "function": "weekday_of",
            "registry_name": "multi_date_weekday",
            "description": "Name the weekday of a YYYY-MM-DD date (multi-tool).",
            "triggers": ["what day of the week", "weekday", "date"],
            "initial_prompt": date_prompt, "feedback": date_feedback,
            "public": date_tests.PUBLIC,
            "validation": date_tests.VALIDATION,
            "hidden": date_tests.HIDDEN,
            "holdout": "holdout20", "holdout_rows": holdout20,
            "holdout_path": data / "holdout20.jsonl",
            "attempts": args.attempts,
        },
    ]

    print("loading multi-tool adapter ...", flush=True)
    adapter_sha = file_sha256(
        Path(args.adapter) / "adapter_model.safetensors")
    model, tokenizer = _load(
        "byjameson/atom-zero-1.5b", {"base": args.adapter}, "cuda", False)

    registry = ToolRegistry.from_dir(args.registry)
    result = {
        "loop": "v26 single multi-tool adapter proposal",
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
