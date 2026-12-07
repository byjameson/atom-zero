"""Run MBPP tests against generated code inside a disposable sandbox.

The generator runs on the host GPU and writes records with ``task`` and
``generated`` (see ``research/eval_code_sft_fixed.py``). This runner is meant
for the VMware Ubuntu CPU VM: each task is executed in a child process with a
timeout, so a crash or infinite loop cannot take down the harness. The VM is
disposable; do not run model-generated code on the Windows host.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

FENCE = re.compile(r"```(?:python|py)?\s*\n(.*?)```", re.DOTALL | re.IGNORECASE)


def code_of(text: str) -> str:
    fences = FENCE.findall(text or "")
    return max(fences, key=len).strip() if fences else (text or "").strip()


def task_id(task: str) -> str:
    match = re.search(r"(\d+)$", task or "")
    return match.group(1) if match else ""


def run_one(code: str, tests: dict, timeout: float) -> tuple[bool, str]:
    setup = str(tests.get("test_setup_code") or "")
    checks = tests.get("test_list") or []
    source = "\n".join([setup, code, *[str(x) for x in checks]])
    with tempfile.NamedTemporaryFile(
            "w", suffix=".py", delete=False, encoding="utf-8") as handle:
        handle.write(source)
        path = handle.name
    try:
        proc = subprocess.run(
            [sys.executable, "-I", path], capture_output=True, text=True,
            timeout=timeout)
        ok = proc.returncode == 0
        detail = "" if ok else (proc.stderr or proc.stdout)[-400:]
        return ok, detail
    except subprocess.TimeoutExpired:
        return False, "timeout"
    finally:
        Path(path).unlink(missing_ok=True)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--generations", required=True)
    parser.add_argument("--tests", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--timeout", type=float, default=5.0)
    args = parser.parse_args(argv)

    payload = json.loads(Path(args.generations).read_text(encoding="utf-8"))
    tests = json.loads(Path(args.tests).read_text(encoding="utf-8"))
    records = payload.get("records", payload if isinstance(payload, list) else [])
    rows = []
    passed = compile_ok = 0
    for record in records:
        tid = task_id(str(record.get("task") or ""))
        code = code_of(str(record.get("generated") or ""))
        if not tid or tid not in tests:
            rows.append({"task": record.get("task"), "status": "no_tests"})
            continue
        try:
            compile(code, "<generated>", "exec")
            compile_ok += 1
        except SyntaxError as exc:
            rows.append({"task": record.get("task"), "status": "syntax",
                         "detail": str(exc)[:200]})
            continue
        ok, detail = run_one(code, tests[tid], args.timeout)
        passed += int(ok)
        rows.append({"task": record.get("task"),
                     "status": "pass" if ok else "fail",
                     "detail": detail})
    result = {
        "examples": len(records),
        "passed": passed,
        "compile_ok": compile_ok,
        "max_new": payload.get("max_new"),
        "checkpoint": payload.get("checkpoint"),
        "rows": rows,
    }
    Path(args.out).write_text(
        json.dumps(result, indent=1, ensure_ascii=False) + "\n",
        encoding="utf-8")
    print(f"passed {passed}/{len(records)} compile_ok {compile_ok}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
