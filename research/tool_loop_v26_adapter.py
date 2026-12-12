"""v26 Atom Zero tool-adapter proposal loop.

The student adapter is initialized from s23 and trained on correct small-tool
code. It must write `add_minutes` itself; the sandbox/hidden tests and registry
decide acceptance. Teacher-assisted and rejected entries are kept as history.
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
from research.tool_loop_v26 import INITIAL_PROMPT, feedback_prompt  # noqa: E402
from research.tool_sandbox import (  # noqa: E402
    ToolSandboxError,
    extract_code,
    run_tests,
    static_check,
)

ADAPTER = "byjameson/atom-zero-1.5b + tool-adapter-v26"
STAGE = "tool-adapter"


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8")
            .splitlines() if line.strip()]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--adapter", default=str(
        ROOT / "tmp" / "tool_adapter_v26" / "adapter"))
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
    holdout = load_jsonl(Path(args.data_dir) / "holdout17.jsonl")

    print("loading adapter ...", flush=True)
    model, tokenizer = _load(
        "byjameson/atom-zero-1.5b", {"base": args.adapter}, "cuda", False)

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
            record["failures"] = (public.get("failures", [])
                                  + validation.get("failures", []))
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
        "loop": "v26 Atom Zero tool-adapter proposal",
        "stage": STAGE,
        "adapter": ADAPTER,
        "discovery": {"passed": discovery["passed"],
                      "total": discovery["total"],
                      "rate": discovery["rate"]},
        "attempts": attempts,
        "accepted": accepted is not None,
        "registry": None,
        "holdout17": None,
    }

    registry = ToolRegistry.from_dir(args.registry)
    current = registry.get("time_add_minutes")
    if current is not None and current.get("provenance", {}).get(
            "stage") == "teacher-assisted":
        teacher = dict(current)
        teacher["name"] = "time_add_minutes_teacher"
        teacher.pop("path", None)
        teacher["provenance"] = dict(teacher.get("provenance") or {})
        teacher["provenance"]["superseded_by"] = "tool-adapter"
        registry.save(teacher)

    final_code = (accepted or attempts[-1]).get("code") or (
        "def add_minutes(hhmm: str, minutes: int) -> str:\n"
        "    raise NotImplementedError\n")
    entry = {
        "name": "time_add_minutes",
        "version": 2,
        "description": "Add minutes to a 24-hour HH:MM time (tool adapter).",
        "code": final_code,
        "triggers": ["what time is", "plus", "minutes"],
        "tests": {"public": PUBLIC, "validation": VALIDATION,
                  "hidden_sha256": hashlib.sha256(
                      json.dumps(HIDDEN, sort_keys=True).encode()).hexdigest()},
        "provenance": {
            "stage": STAGE,
            "adapter": ADAPTER,
            "prompt_sha256": hashlib.sha256(
                INITIAL_PROMPT.encode()).hexdigest(),
            "attempts": len(attempts),
            "discovery": result["discovery"],
            "created_at": datetime.now(timezone.utc).isoformat(),
            "loop": "v26",
            "hidden_tests": len(HIDDEN),
            "last_error": attempts[-1].get("error"),
        },
        "status": "accepted" if accepted is not None else "rejected",
    }
    path = registry.save(entry)
    result["registry"] = {"path": str(path),
                          "status": entry["status"],
                          "code_sha256": code_sha256(entry["code"])}

    if accepted is not None:
        namespace = {}
        exec(compile(entry["code"], "<tool>", "exec"), namespace)
        fn = namespace["add_minutes"]
        rows = []
        for row in holdout:
            time_value = re.findall(r"(\d{2}:\d{2})", row["prompt"])[0]
            minutes = int(re.search(r"plus (\d+) minutes",
                                    row["prompt"]).group(1))
            try:
                got = fn(time_value, minutes)
            except Exception as exc:
                got = f"{type(exc).__name__}: {exc}"
            expected = row["check"]["value"]
            rows.append({"id": row["id"], "prompt": row["prompt"],
                         "got": got, "expected": expected,
                         "passed": got == expected})
        passed = sum(item["passed"] for item in rows)
        result["holdout17"] = {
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
        "holdout17": result["holdout17"] and {
            "passed": result["holdout17"]["passed"],
            "total": result["holdout17"]["total"]},
        "registry": result["registry"],
    }, indent=2), flush=True)
    return 0 if result["accepted"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
