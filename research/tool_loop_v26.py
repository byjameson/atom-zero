"""v26 closed self-tooling loop for HH:MM + minutes.

1. Read the measured discovery failure cluster.
2. Ask Atom Zero to write `add_minutes`.
3. Run public/validation tests; feed failures back for up to 3 attempts.
4. Accept only when the 28 hidden tests pass.
5. Persist the accepted code + provenance in the ToolRegistry.
6. Evaluate the persisted tool on fresh holdout15.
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
from research.time_tool_tests import HIDDEN, PUBLIC, VALIDATION  # noqa: E402
from research.tool_sandbox import (  # noqa: E402
    ToolSandboxError,
    extract_code,
    run_tests,
    static_check,
)

MODEL = "byjameson/atom-zero-1.5b-instruction-v11b-s23"
INITIAL_PROMPT = """You are writing a small Python tool for Atom Zero.
The model fails at adding minutes to a 24-hour HH:MM time.
Write only the function, no explanation:

def add_minutes(hhmm: str, minutes: int) -> str:
    ...

Rules: return zero-padded HH:MM, wrap past midnight, no network and no files.
You may import from datetime. Examples:
add_minutes("09:15", 40) -> "09:55"
add_minutes("23:50", 20) -> "00:10"
add_minutes("00:05", 5) -> "00:10"
"""


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8")
            .splitlines() if line.strip()]


def feedback_prompt(attempts: list[dict]) -> str:
    last = attempts[-1]
    lines = [
        "Your previous add_minutes function failed these tests:",
    ]
    for failure in last["failures"][:6]:
        args = failure["args"]
        lines.append(
            f"- add_minutes({args[0]!r}, {args[1]}) expected "
            f"{failure['expected']!r}, got {failure['got']!r}")
    if last.get("error"):
        lines.append(f"- execution error: {last['error']}")
    lines.append(
        "The total minutes must be taken modulo 1440 before formatting: "
        "23:50 + 20 is 00:10, not 24:10. Use %H (24-hour), not %I. Prefer "
        "plain int parsing; if you use datetime, put every import at the top "
        "and import everything you use.")
    lines.append(
        "Fix the function. Return only the full function, no explanation.")
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", default=str(
        ROOT / "research" / "results" / "skill_v26_time_baseline.json"))
    parser.add_argument("--data-dir", default=str(ROOT / "data" / "skills_v26"))
    parser.add_argument("--registry",
                        default=str(ROOT / "data" / "tool_registry"))
    parser.add_argument("--out", required=True)
    parser.add_argument("--attempts", type=int, default=4)
    args = parser.parse_args(argv)

    baseline = json.loads(Path(args.baseline).read_text(encoding="utf-8"))
    discovery = baseline["skills"]["discovery"]
    if discovery["rate"] >= 0.5:
        raise SystemExit("no failure cluster: discovery accuracy is too high")
    holdout = load_jsonl(Path(args.data_dir) / "holdout15.jsonl")

    print("loading model ...", flush=True)
    model, tokenizer = _load(
        "byjameson/atom-zero-1.5b", {"base": MODEL}, "cuda", False)

    attempts = []
    prompt = INITIAL_PROMPT
    accepted = None
    for index in range(1, args.attempts + 1):
        output = _generate(model, tokenizer, "base", prompt, 320)
        code = extract_code(output)
        record = {"attempt": index, "prompt": prompt, "output": output,
                  "code": code, "failures": [], "error": None,
                  "hidden": None, "accepted": False}
        if code is None:
            record["error"] = "no function found"
            attempts.append(record)
            prompt = feedback_prompt(attempts)
            continue
        try:
            static_check(code)
            public = run_tests(code, PUBLIC)
            validation = run_tests(code, VALIDATION)
            record["public"] = public
            record["validation"] = validation
            failures = public.get("failures", []) + validation.get(
                "failures", [])
            record["failures"] = failures
            if (public["passed"] == public["total"] and
                    validation["passed"] == validation["total"]):
                hidden = run_tests(code, HIDDEN)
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
        prompt = feedback_prompt(attempts)
        print(f"attempt {index} failed: {record['error'] or 'tests'}",
              flush=True)

    result = {
        "loop": "v26 self-tooling: time.add_minutes",
        "model": MODEL,
        "discovery": {"passed": discovery["passed"],
                      "total": discovery["total"],
                      "rate": discovery["rate"]},
        "attempts": attempts,
        "accepted": accepted is not None,
        "registry": None,
        "holdout15": None,
    }
    final_code = (accepted or attempts[-1]).get("code") or (
        "def add_minutes(hhmm: str, minutes: int) -> str:\n"
        "    raise NotImplementedError\n")
    entry = {
        "name": "time_add_minutes",
        "version": 1,
        "description": "Add minutes to a 24-hour HH:MM time.",
        "code": final_code,
        "triggers": ["what time is", "plus", "minutes"],
        "tests": {"public": PUBLIC, "validation": VALIDATION,
                  "hidden_sha256": hashlib.sha256(
                      json.dumps(HIDDEN, sort_keys=True).encode()).hexdigest()},
        "provenance": {
            "model": MODEL,
            "prompt_sha256": hashlib.sha256(
                INITIAL_PROMPT.encode()).hexdigest(),
            "attempts": len(attempts),
            "discovery": result["discovery"],
            "created_at": datetime.now(timezone.utc).isoformat(),
            "loop": "v26 self-tooling",
            "hidden_tests": len(HIDDEN),
            "last_error": attempts[-1].get("error"),
        },
        "status": "accepted" if accepted is not None else "rejected",
    }
    registry = ToolRegistry(directory=args.registry)
    path = registry.save(entry)
    result["registry"] = {"path": str(path),
                          "code_sha256": code_sha256(entry["code"]),
                          "status": entry["status"]}

    if accepted is not None:
        namespace = {}
        exec(compile(entry["code"], "<tool>", "exec"), namespace)
        fn = namespace["add_minutes"]
        rows = []
        for row in holdout:
            try:
                got = fn(*re.findall(
                    r"(\d{2}:\d{2})", row["prompt"])[0:1] +
                    [int(re.search(r"plus (\d+) minutes", row["prompt"]).group(1))])
            except Exception as exc:
                got = f"{type(exc).__name__}: {exc}"
            expected = row["check"]["value"]
            rows.append({"id": row["id"], "prompt": row["prompt"],
                         "got": got, "expected": expected,
                         "passed": got == expected})
        passed = sum(item["passed"] for item in rows)
        result["holdout15"] = {
            "total": len(rows), "passed": passed,
            "rate": round(passed / len(rows), 4), "rows": rows,
        }

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps({
        "accepted": result["accepted"],
        "attempts": len(attempts),
        "holdout15": result["holdout15"] and {
            "passed": result["holdout15"]["passed"],
            "total": result["holdout15"]["total"]},
        "registry": result["registry"],
    }, indent=2), flush=True)
    return 0 if result["accepted"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
