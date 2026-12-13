"""Verify v37 code tasks and shell fixtures, then write a JSON record."""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
V37 = ROOT / "data" / "terminal_tool_v37"


def run(cmd, cwd=None, timeout=60):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=timeout)


def pytest_case(task_dir: Path, source: str) -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        shutil.copyfile(task_dir / source, work / "buggy.py")
        shutil.copyfile(task_dir / "test_buggy.py", work / "test_buggy.py")
        result = run(["python", "-m", "pytest", "test_buggy.py", "-q"], work)
        lines = [line for line in result.stdout.splitlines() if line.strip()]
        return {
            "source": source,
            "exit_code": result.returncode,
            "tail": lines[-1] if lines else "",
        }


def shell_case(task_dir: Path, probe: str) -> dict:
    host = "byjameson@192.168.121.128"
    ssh = ["ssh", "-o", "BatchMode=yes", "-o",
           "StrictHostKeyChecking=no", host]
    scp = ["scp", "-q", "-o", "BatchMode=yes", "-o",
           "StrictHostKeyChecking=no"]
    remote = f"/tmp/v37_verify_{task_dir.name}"
    run(ssh + [f"rm -rf {remote} && mkdir -p {remote}"])
    upload = run(scp + [str(task_dir / "setup.sh"),
                        f"{host}:{remote}/setup.sh"])
    if upload.returncode != 0:
        return {"setup_exit": None, "error": upload.stderr}
    result = run(ssh + [
        f"cd {remote} && bash setup.sh && {probe}"])
    return {
        "setup_exit": 0 if result.returncode == 0 else result.returncode,
        "probe": probe,
        "output": result.stdout.strip(),
        "ok": result.returncode == 0,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",
                        default=str(V37 / "verification.json"))
    args = parser.parse_args(argv)

    code = []
    for task_dir in sorted((V37 / "tasks").iterdir()):
        if task_dir.is_dir():
            code.append({
                "task": task_dir.name,
                "split": "teacher",
                "buggy": pytest_case(task_dir, "buggy.py"),
                "fixed": pytest_case(task_dir, "fixed.py"),
            })
    for task_dir in sorted(
            (V37 / "validation_tasks" / "code").iterdir()):
        if task_dir.is_dir():
            code.append({
                "task": task_dir.name,
                "split": "validation",
                "buggy": pytest_case(task_dir, "buggy.py"),
                "fixed": pytest_case(task_dir, "fixed.py"),
            })

    shell = [
        {"task": "git-branch",
         "probe": "git branch --show-current",
         "result": shell_case(
             V37 / "validation_tasks" / "shell" / "git-branch",
             "git branch --show-current")},
        {"task": "sort-by-size",
         "probe": "ls -lS | awk 'NR>1{print $NF}' | head -3",
         "result": shell_case(
             V37 / "validation_tasks" / "shell" / "sort-by-size",
             "ls -lS | awk 'NR>1{print $NF}' | head -3")},
    ]

    payload = {"code": code, "shell": shell}
    ok = all(item["buggy"]["exit_code"] != 0 and
             item["fixed"]["exit_code"] == 0 for item in code)
    ok = ok and all(item["result"].get("ok") for item in shell)
    payload["all_ok"] = ok
    Path(args.out).write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    print(json.dumps(payload, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
