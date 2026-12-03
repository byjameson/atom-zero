"""Evaluate the structured controller on the fresh-six and MBPP splits.

The controller uses a deterministic tool pipeline (read target, read tests,
apply the model's generated patch, run tests, finish). This isolates the tool
protocol and the human-gated packet from the model's tool-selection ability;
the zero-shot tool-calling policy is a separate, harder result.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from research import agent_coding_loop as coding  # noqa: E402
from research import structured_controller as sc  # noqa: E402


def _stub(signature: str, text: str) -> str:
    return f"{signature}\n    \"\"\"{text}\"\"\"\n    raise NotImplementedError\n"


def _mbpp_task(row: dict, root: Path) -> tuple[Path, str, str]:
    match = re.search(r"def\s+(\w+)\s*\(", row.get("code", ""))
    if not match:
        raise ValueError("MBPP row has no function")
    name = match.group(1)
    signature = next(
        line.strip() for line in row["code"].splitlines()
        if line.strip().startswith("def "))
    task = root / f"mbpp_{row['task_id']}"
    task.mkdir(parents=True, exist_ok=True)
    spec = str(row.get("text") or "").strip()
    (task / "buggy.py").write_text(_stub(signature, spec), encoding="utf-8")
    setup = str(row.get("test_setup_code") or "").strip()
    tests = "\n".join(f"    {line}" for line in row.get("test_list") or [])
    (task / "test_buggy.py").write_text(
        f"from buggy import {name}\n{setup}\n\n\ndef test_mbpp():\n{tests}\n",
        encoding="utf-8")
    return task, "buggy.py", spec


def _run_one(model, tokenizer, source: Path, target: str, test_command: str,
             spec: str, base: str, adapter: str, device: str,
             max_new: int) -> dict:
    proposer = coding.hf_proposer(
        base, device, max_new=max_new, adapter=adapter,
        prompt_mode="generate", model=model, tokenizer=tokenizer)
    task = coding.CodingTask(
        name=source.name, source_dir=source, target_file=target,
        test_command=test_command.split(), prompt=spec)
    current = (source / target).read_text(encoding="utf-8")
    code = proposer(task, current, "")
    calls = [
        {"tool": "read_file", "args": {"path": target}},
        {"tool": "read_file", "args": {"path": "test_buggy.py"}},
        {"tool": "apply_patch", "args": {"path": target, "content": code}},
        {"tool": "run_tests", "args": {"command": test_command}},
        {"tool": "finish", "args": {"summary": "pipeline complete"}},
    ]
    controller = sc.Controller(
        sc.ScriptedPolicy(calls), max_steps=6, target_file=target,
        test_command=test_command)
    result = controller.run(source, spec=spec)
    packet = sc._packet(
        {"name": source.name, "spec": spec, "repository": "."},
        allowed_files=[target], checks=["pytest:test_buggy.py"])
    return {
        "name": source.name,
        "success": result["success"],
        "steps": result["steps"],
        "trace_tools": [item["tool"] for item in result["trace"]],
        "final_tests": result["final_tests"]["passed"],
        "packet_requires_human": packet["requires_human"] is True,
        "packet_sha256": sc.packet_digest(packet),
        "generated_bytes": len(code),
    }


def _fresh_tasks(root: Path, limit: int) -> list[Path]:
    tasks = sorted(
        p for p in root.iterdir()
        if p.is_dir() and (p / "buggy.py").is_file())
    return tasks[:limit] if limit else tasks


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fresh-root", default="examples/agent_loop_fresh")
    parser.add_argument("--limit-fresh", type=int, default=0)
    parser.add_argument("--mbpp-count", type=int, default=10)
    parser.add_argument("--skip-fresh", action="store_true")
    parser.add_argument("--skip-mbpp", action="store_true")
    parser.add_argument("--base", default="byjameson/atom-zero-1.5b")
    parser.add_argument("--adapter", default="dist/portfolio/adapters/v1")
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--max-new", type=int, default=256)
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)

    policy = sc.HFPolicy(args.base, args.adapter, args.device, args.max_new)
    report = {
        "base": args.base, "adapter": args.adapter,
        "protocol": ["read_file", "read_file", "apply_patch", "run_tests", "finish"],
        "fresh": [], "mbpp": [],
    }

    if not args.skip_fresh:
        for source in _fresh_tasks(Path(args.fresh_root), args.limit_fresh):
            row = _run_one(
                policy.model, policy.tokenizer, source, "buggy.py",
                "python -m pytest test_buggy.py -q", "", args.base,
                args.adapter, args.device, args.max_new)
            report["fresh"].append(row)
            print("fresh", row["name"], row["success"], flush=True)

    if not args.skip_mbpp:
        from datasets import load_dataset

        rows = list(load_dataset(
            "google-research-datasets/mbpp", "full", split="test"))
        root = Path(tempfile.mkdtemp(prefix="atomzero-mbpp-"))
        for row in rows[:args.mbpp_count]:
            try:
                source, target, spec = _mbpp_task(row, root)
            except ValueError:
                continue
            result = _run_one(
                policy.model, policy.tokenizer, source, target,
                "python -m pytest test_buggy.py -q", spec, args.base,
                args.adapter, args.device, args.max_new)
            report["mbpp"].append(result)
            print("mbpp", result["name"], result["success"], flush=True)

    for split in ("fresh", "mbpp"):
        rows = report[split]
        report[f"{split}_passed"] = sum(int(r["success"]) for r in rows)
        report[f"{split}_examples"] = len(rows)
    Path(args.out).write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "fresh": f"{report['fresh_passed']}/{report['fresh_examples']}",
        "mbpp": f"{report['mbpp_passed']}/{report['mbpp_examples']}",
        "out": args.out,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
