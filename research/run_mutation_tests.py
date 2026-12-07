"""Run mutation bundles in the VM and emit repair SFT rows.

Input is the JSON produced by ``research/build_mutation_repairs.py``. Each
entry holds a compiling-but-wrong variant, the canonical solution and the
MBPP tests. The runner executes the variant, keeps the ones that fail, and
writes ``(buggy + tests + failure) -> canonical`` JSONL for fine-tuning.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path


def run_one(buggy: str, tests: dict, timeout: float) -> tuple[bool, str]:
    setup = str(tests.get("test_setup_code") or "")
    checks = tests.get("test_list") or []
    source = "\n".join([setup, buggy, *[str(x) for x in checks]])
    with tempfile.NamedTemporaryFile(
            "w", suffix=".py", delete=False, encoding="utf-8") as handle:
        handle.write(source)
        path = handle.name
    try:
        proc = subprocess.run(
            [sys.executable, "-I", path], capture_output=True, text=True,
            timeout=timeout)
        if proc.returncode == 0:
            return True, ""
        detail = (proc.stderr or proc.stdout or "").strip()
        detail = detail.replace(path, "buggy.py")
        return False, detail[-900:]
    except subprocess.TimeoutExpired:
        return False, "timeout"
    finally:
        Path(path).unlink(missing_ok=True)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--timeout", type=float, default=5.0)
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args(argv)

    bundle = json.loads(Path(args.bundle).read_text(encoding="utf-8"))
    if args.limit:
        bundle = bundle[: args.limit]
    rows = []
    for item in bundle:
        tests = item["tests"]
        ok, error = run_one(item["buggy"], tests, args.timeout)
        if ok:
            continue
        checks = "\n".join(str(x) for x in tests.get("test_list") or [])
        user = (
            "Fix this Python file so the tests pass. Return only the "
            "complete fixed file in one Python code block.\n\n"
            f"File: buggy.py\n{item['buggy']}\n\n"
            f"Tests:\n{checks or 'not available'}\n\n"
            f"Test failure:\n{error}"
        )
        rows.append({"user": user, "assistant": item["canonical"],
                     "task": item["task"], "mutation": item.get("mutation")})
    Path(args.out).write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n",
        encoding="utf-8")
    print("repair rows", len(rows), "from", len(bundle))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
