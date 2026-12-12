"""v26 Atom Zero day-of-week tool-adapter proposal loop.

The date adapter is initialized from s23 and trained on correct small-tool
code. It must write `weekday_of` itself; the sandbox/hidden tests and registry
decide acceptance. Holdout18 is never shown during the loop.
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
from research.date_tool_tests import HIDDEN, PUBLIC, VALIDATION  # noqa: E402
from research.tool_sandbox import (  # noqa: E402
    ToolSandboxError,
    extract_code,
    run_tests,
    static_check,
)

ADAPTER = "byjameson/atom-zero-1.5b + date-adapter-v26"
STAGE = "tool-adapter"
FUNCTION = "weekday_of"

INITIAL_PROMPT = """You are writing a small Python tool for Atom Zero.
The model fails at naming the weekday of a YYYY-MM-DD date.
Write only the function, no explanation:

def weekday_of(value: str) -> str:
    ...

Rules: return the full English weekday name (Monday through Sunday) for the
proleptic Gregorian date, no network and no files. You may import from
datetime. Examples:
weekday_of("2026-12-13") -> "Sunday"
weekday_of("2000-01-01") -> "Saturday"
weekday_of("2024-02-29") -> "Thursday"
"""


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8")
            .splitlines() if line.strip()]


def file_sha256(path: Path) -> str | None:
    if not path.is_file():
        return None
    return hashlib.sha256(path.read_bytes()).hexdigest()


def feedback_prompt(attempts: list[dict]) -> str:
    last = attempts[-1]
    lines = ["Your previous weekday_of function failed these tests:"]
    for failure in last["failures"][:6]:
        args = failure["args"]
        lines.append(
            f"- weekday_of({args[0]!r}) expected {failure['expected']!r}, "
            f"got {failure['got']!r}")
    if last.get("error"):
        lines.append(f"- execution error: {last['error']}")
    lines.append(
        "Use the proleptic Gregorian calendar: date.fromisoformat(value) and "
        "the weekday() index into a fixed tuple "
        "(\"Monday\", \"Tuesday\", \"Wednesday\", \"Thursday\", \"Friday\", "
        "\"Saturday\", \"Sunday\"). Put every import at the top and import "
        "everything you use. Do not use locale-dependent strftime %A.")
    lines.append(
        "Fix the function. Return only the full function, no explanation.")
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--adapter", default=str(
        ROOT / "tmp" / "date_adapter_v26" / "adapter"))
    parser.add_argument("--baseline", default=str(
        ROOT / "research" / "results" / "skill_v26_date_baseline.json"))
    parser.add_argument("--data-dir", default=str(ROOT / "data" / "skills_v26"))
    parser.add_argument("--registry",
                        default=str(ROOT / "data" / "tool_registry"))
    parser.add_argument("--out", required=True)
    parser.add_argument("--attempts", type=int, default=4)
    args = parser.parse_args(argv)

    baseline = json.loads(Path(args.baseline).read_text(encoding="utf-8"))
    discovery = {key: baseline[key] for key in ("passed", "total", "rate")}
    if discovery["rate"] >= 0.5:
        raise SystemExit("no failure cluster: discovery accuracy is too high")
    holdout = load_jsonl(Path(args.data_dir) / "holdout18.jsonl")

    print("loading date adapter ...", flush=True)
    model, tokenizer = _load(
        "byjameson/atom-zero-1.5b", {"base": args.adapter}, "cuda", False)

    attempts = []
    prompt = INITIAL_PROMPT
    accepted = None
    for index in range(1, args.attempts + 1):
        output = _generate(model, tokenizer, "base", prompt, 320)
        code = extract_code(output, FUNCTION)
        record = {"attempt": index, "prompt": prompt, "output": output,
                  "code": code, "failures": [], "error": None,
                  "hidden": None, "accepted": False}
        if code is None:
            record["error"] = "no function found"
            attempts.append(record)
            prompt = feedback_prompt(attempts)
            continue
        try:
            static_check(code, FUNCTION)
            public = run_tests(code, PUBLIC, function=FUNCTION)
            validation = run_tests(code, VALIDATION, function=FUNCTION)
            record["public"] = public
            record["validation"] = validation
            record["failures"] = (public.get("failures", [])
                                  + validation.get("failures", []))
            if (public["passed"] == public["total"] and
                    validation["passed"] == validation["total"]):
                hidden = run_tests(code, HIDDEN, function=FUNCTION)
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
        "loop": "v26 Atom Zero day-of-week tool-adapter proposal",
        "stage": STAGE,
        "adapter": ADAPTER,
        "function": FUNCTION,
        "discovery": discovery,
        "attempts": attempts,
        "accepted": accepted is not None,
        "registry": None,
        "holdout18": None,
    }

    final_code = (accepted or attempts[-1]).get("code") or (
        "def weekday_of(value: str) -> str:\n"
        "    raise NotImplementedError\n")
    entry = {
        "name": "date_weekday",
        "version": 1,
        "description": "Name the weekday of a YYYY-MM-DD date (tool adapter).",
        "code": final_code,
        "triggers": ["what day of the week", "weekday", "date"],
        "tests": {"public": PUBLIC, "validation": VALIDATION,
                  "hidden_sha256": hashlib.sha256(
                      json.dumps(HIDDEN, sort_keys=True).encode()).hexdigest()},
        "provenance": {
            "stage": STAGE,
            "adapter": ADAPTER,
            "function": FUNCTION,
            "prompt_sha256": hashlib.sha256(
                INITIAL_PROMPT.encode()).hexdigest(),
            "accepted_prompt_sha256": (
                hashlib.sha256(accepted["prompt"].encode()).hexdigest()
                if accepted is not None else None),
            "attempts": len(attempts),
            "discovery": discovery,
            "discovery_sha256": file_sha256(
                Path(args.data_dir) / "date_discovery.jsonl"),
            "holdout": "holdout18",
            "holdout18_sha256": file_sha256(
                Path(args.data_dir) / "holdout18.jsonl"),
            "train_mix_sha256": file_sha256(
                ROOT / "data" / "tool_adapter_v26_dates" / "train_mix.jsonl"),
            "created_at": datetime.now(timezone.utc).isoformat(),
            "loop": "v26",
            "hidden_tests": len(HIDDEN),
            "last_error": attempts[-1].get("error"),
        },
        "status": "accepted" if accepted is not None else "rejected",
    }
    registry = ToolRegistry.from_dir(args.registry)
    path = registry.save(entry)
    result["registry"] = {"path": str(path),
                          "status": entry["status"],
                          "code_sha256": code_sha256(entry["code"])}

    if accepted is not None:
        namespace = {}
        exec(compile(entry["code"], "<tool>", "exec"), namespace)
        fn = namespace[FUNCTION]
        rows = []
        for row in holdout:
            value = re.findall(r"(\d{4}-\d{2}-\d{2})", row["prompt"])[0]
            try:
                got = fn(value)
            except Exception as exc:
                got = f"{type(exc).__name__}: {exc}"
            expected = row["check"]["value"]
            rows.append({"id": row["id"], "prompt": row["prompt"],
                         "got": got, "expected": expected,
                         "passed": got == expected})
        passed = sum(item["passed"] for item in rows)
        result["holdout18"] = {
            "total": len(rows), "passed": passed,
            "rate": round(passed / len(rows), 4), "rows": rows,
        }
        if passed != len(rows):
            entry["status"] = "rejected"
            entry["provenance"]["last_error"] = (
                f"holdout18 reuse failed: {passed}/{len(rows)}")
            path = registry.save(entry)
            result["accepted"] = False
            result["registry"] = {
                "path": str(path), "status": "rejected",
                "code_sha256": code_sha256(entry["code"]),
            }

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps({
        "accepted": result["accepted"],
        "attempts": len(attempts),
        "holdout18": result["holdout18"] and {
            "passed": result["holdout18"]["passed"],
            "total": result["holdout18"]["total"]},
        "registry": result["registry"],
    }, indent=2), flush=True)
    return 0 if result["accepted"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
