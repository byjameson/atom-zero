"""Build tool-use SFT rows from verified fresh and MBPP trajectories.

Each row is a chat conversation ending in one assistant JSON tool call. The
trainer masks everything before that call, so the model learns
read_file -> apply_patch -> run_tests -> finish from real observations.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from research import controller_eval as ce  # noqa: E402
from research import structured_controller as sc  # noqa: E402


def _initial(name: str, target: str, test: str, files: list[str],
             spec: str) -> str:
    return (
        f"Task directory: {name}\n"
        f"Target file: {target}\n"
        f"Test file: {test}\n"
        f"Files: {', '.join(files)}\n"
        f"Spec:\n{spec}\n\n"
        "Start by reading the target file and the tests.")


def trajectory(source: Path, target: str, test: str, code: str,
               spec: str = "") -> list[dict]:
    workspace = Path(tempfile.mkdtemp(prefix="atomzero-sft-"))
    try:
        shutil.copytree(source, workspace, dirs_exist_ok=True)
        session = sc.ToolSession(workspace, target)
        files = sorted(p.name for p in workspace.iterdir() if p.is_file())
        messages = [
            {"role": "system", "content": sc.TOOL_SYSTEM},
            {"role": "user", "content": _initial(
                source.name, target, test, files, spec)},
        ]
        calls = [
            {"tool": "read_file", "args": {"path": target}},
            {"tool": "read_file", "args": {"path": test}},
            {"tool": "apply_patch", "args": {"path": target, "content": code}},
            {"tool": "run_tests", "args": {
                "command": "python -m pytest test_buggy.py -q"}},
            {"tool": "finish", "args": {"summary": "tests pass"}},
        ]
        rows = []
        last_tests = None
        for call in calls:
            rows.append({"messages": messages + [
                {"role": "assistant", "content": json.dumps(call)}]})
            result = session.execute(call)
            if call["tool"] == "run_tests":
                last_tests = result
            messages.extend([
                {"role": "assistant", "content": json.dumps(call)},
                {"role": "user", "content": "Observation:\n" + json.dumps(
                    result, ensure_ascii=False)[:6000]},
            ])
        if not last_tests or not last_tests["passed"]:
            return []
        return rows
    finally:
        shutil.rmtree(workspace, ignore_errors=True)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="data/tool_use_sft/train.jsonl")
    parser.add_argument("--fresh-root", default="examples/agent_loop_fresh")
    parser.add_argument("--fresh-limit", type=int, default=0)
    parser.add_argument("--mbpp-start-id", type=int, default=101,
                        help="first MBPP task_id for training (41-70 is "
                             "disjoint from the 11-40 evaluation)")
    parser.add_argument("--mbpp-count", type=int, default=30)
    parser.add_argument("--skip-mbpp", action="store_true")
    parser.add_argument("--skip-fresh", action="store_true")
    args = parser.parse_args(argv)

    rows = []
    if not args.skip_fresh:
        fresh = ce._fresh_tasks(Path(args.fresh_root), args.fresh_limit)
        for source in fresh:
            patch = Path(f"tmp/controller_{source.name}.py")
            if not patch.is_file():
                print("skip fresh (no verified patch):", source.name)
                continue
            code = patch.read_text(encoding="utf-8")
            rows.extend(trajectory(source, "buggy.py", "test_buggy.py", code))
            print("fresh", source.name, len(rows))

    if not args.skip_mbpp:
        from datasets import load_dataset

        data = list(load_dataset(
            "google-research-datasets/mbpp", "full", split="test"))
        selected = [row for row in data
                    if int(row["task_id"]) >= args.mbpp_start_id]
        root = Path(tempfile.mkdtemp(prefix="atomzero-mbpp-sft-"))
        for row in selected[:args.mbpp_count]:
            try:
                source, target, spec = ce._mbpp_task(row, root)
            except ValueError:
                continue
            code = row["code"].strip() + "\n"
            rows.extend(trajectory(source, target, "test_buggy.py", code, spec))
            print("mbpp", row["task_id"], len(rows))

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows)
                   + "\n", encoding="utf-8")
    print(json.dumps({"rows": len(rows), "out": str(out),
                      "tasks": len(rows) // 5}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
