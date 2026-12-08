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
             max_new: int, prompt_mode: str = "file-fix") -> dict:
    proposer = coding.hf_proposer(
        base, device, max_new=max_new, adapter=adapter,
        prompt_mode=prompt_mode, model=model, tokenizer=tokenizer)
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
        "first_tool": "read_file",
        "parse_errors": 0,
        "patch_calls": sum(
            int(item["tool"] == "apply_patch") for item in result["trace"]),
        "final_tests": result["final_tests"]["passed"],
        "packet_requires_human": packet["requires_human"] is True,
        "packet_sha256": sc.packet_digest(packet),
        "generated_bytes": len(code),
    }


def _run_dense(proposer, source: Path, target: str, test_command: str,
               spec: str, test_timeout: int = 120) -> dict:
    """Deterministic pipeline with the custom dense code checkpoint."""
    import research.agent_coding_loop as coding

    task = coding.CodingTask(
        name=source.name, source_dir=source, target_file=target,
        test_command=[], prompt=spec)
    current = (source / target).read_text(encoding="utf-8")
    code = proposer(task, current, "")
    calls = [
        {"tool": "read_file", "args": {"path": target}},
        {"tool": "read_file", "args": {"path": "test_buggy.py"}},
        {"tool": "apply_patch", "args": {"path": target, "content": code}},
        {"tool": "run_tests", "args": {"command": test_command}},
        {"tool": "finish", "args": {"summary": "dense pipeline complete"}},
    ]
    controller = sc.Controller(
        sc.ScriptedPolicy(calls), max_steps=6, target_file=target,
        test_command=test_command, test_timeout=test_timeout)
    result = controller.run(source, spec=spec)
    packet = sc._packet(
        {"name": source.name, "spec": spec, "repository": "."},
        allowed_files=[target], checks=["pytest:test_buggy.py"])
    return {
        "name": source.name,
        "success": result["success"],
        "steps": result["steps"],
        "trace_tools": [item["tool"] for item in result["trace"]],
        "first_tool": "read_file",
        "parse_errors": 0,
        "patch_calls": sum(
            int(item["tool"] == "apply_patch") for item in result["trace"]),
        "final_tests": result["final_tests"]["passed"],
        "packet_requires_human": packet["requires_human"] is True,
        "packet_sha256": sc.packet_digest(packet),
        "generated_bytes": len(code),
    }


def _run_hf(policy, source: Path, target: str, test_command: str,
            spec: str, test_timeout: int = 120) -> dict:
    controller = sc.Controller(
        policy, max_steps=8, target_file=target,
        test_command=test_command, test_timeout=test_timeout)
    result = controller.run(source, spec=spec)
    packet = sc._packet(
        {"name": source.name, "spec": spec, "repository": "."},
        allowed_files=[target], checks=["pytest:test_buggy.py"])
    tools = [item["tool"] for item in result["trace"]]
    return {
        "name": source.name,
        "success": result["success"],
        "steps": result["steps"],
        "trace_tools": tools,
        "first_tool": tools[0] if tools else "",
        "parse_errors": len(result.get("parse_errors", [])),
        "parse_error_samples": [
            {"error": item.get("error", ""), "raw": str(item.get("raw", ""))[:300]}
            for item in result.get("parse_errors", [])[:3]],
        "patch_calls": sum(int(t == "apply_patch") for t in tools),
        "final_tests": result["final_tests"]["passed"],
        "packet_requires_human": packet["requires_human"] is True,
        "packet_sha256": sc.packet_digest(packet),
        "generated_bytes": len(result.get("final_code", "")),
    }


def _run_two(tool_policy, code_proposer, source: Path, target: str,
             test_command: str, spec: str,
             test_timeout: int = 120) -> dict:
    def provider(target_file: str, current: str, task_spec: str) -> str:
        task = coding.CodingTask(
            name=source.name, source_dir=source, target_file=target_file,
            test_command=[], prompt=task_spec)
        return code_proposer(task, current, "")

    def repair(target_file: str, current: str, task_spec: str,
               test_output: str) -> str:
        task = coding.CodingTask(
            name=source.name, source_dir=source, target_file=target_file,
            test_command=[], prompt=task_spec)
        return code_proposer(task, current, test_output)

    controller = sc.Controller(
        tool_policy, max_steps=8, target_file=target,
        test_command=test_command, test_timeout=test_timeout,
        patch_provider=provider, repair_provider=repair,
        repair_attempts=1, allow_truncated_patch=True)
    result = controller.run(source, spec=spec)
    packet = sc._packet(
        {"name": source.name, "spec": spec, "repository": "."},
        allowed_files=[target], checks=["pytest:test_buggy.py"])
    tools = [item["tool"] for item in result["trace"]]
    return {
        "name": source.name,
        "success": result["success"],
        "steps": result["steps"],
        "trace_tools": tools,
        "first_tool": tools[0] if tools else "",
        "parse_errors": len(result.get("parse_errors", [])),
        "parse_error_samples": [
            {"error": item.get("error", ""), "raw": str(item.get("raw", ""))[:300]}
            for item in result.get("parse_errors", [])[:3]],
        "patch_calls": sum(int(t == "apply_patch") for t in tools),
        "final_tests": result["final_tests"]["passed"],
        "packet_requires_human": packet["requires_human"] is True,
        "packet_sha256": sc.packet_digest(packet),
        "generated_bytes": len(result.get("final_code", "")),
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
    parser.add_argument("--mbpp-offset", type=int, default=0,
                        help="skip this many MBPP test rows (0 = task IDs 11-40)")
    parser.add_argument("--skip-fresh", action="store_true")
    parser.add_argument("--skip-mbpp", action="store_true")
    parser.add_argument("--policy",
                        choices=["pipeline", "hf", "two", "dense-pipeline"],
                        default="pipeline",
                        help="pipeline uses the deterministic tool sequence; "
                             "hf lets one model choose every tool call; two "
                             "uses the tool adapter for calls and the code "
                             "adapter for apply_patch content")
    parser.add_argument("--base", default="byjameson/atom-zero-1.5b")
    parser.add_argument("--adapter", default="dist/portfolio/adapters/v1")
    parser.add_argument("--tool-adapter", default="")
    parser.add_argument("--code-adapter", default="dist/portfolio/adapters/v1")
    parser.add_argument("--code-backend", choices=["hf", "dense"],
                        default="hf",
                        help="hf = adapter/base chat model; dense = "
                             "atomzero.transformer checkpoint + BPE tokenizer")
    parser.add_argument("--code-checkpoint", default="")
    parser.add_argument("--code-tokenizer", default="")
    parser.add_argument(
        "--code-base", default="",
        help="optional separate HF base for the hf code backend")
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--max-new", type=int, default=256)
    parser.add_argument("--test-timeout", type=int, default=120)
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)

    tool_policy = None
    code_proposer = None
    dense_proposer = None
    if args.policy == "two":
        tool_adapter = args.tool_adapter or args.adapter
        tool_policy = sc.HFPolicy(
            args.base, tool_adapter, args.device, args.max_new)
        code_policy = None
        if args.code_backend == "dense":
            if not args.code_checkpoint or not args.code_tokenizer:
                raise SystemExit(
                    "--code-backend dense needs --code-checkpoint and "
                    "--code-tokenizer")
            from research.dense_proposer import DenseProposer

            code_proposer = DenseProposer(
                args.code_checkpoint, args.code_tokenizer, args.device,
                args.max_new).propose
        else:
            code_base = args.code_base or args.base
            code_policy = sc.HFPolicy(
                code_base, args.code_adapter, args.device, args.max_new)
            code_proposer = coding.hf_proposer(
                code_base, args.device, max_new=args.max_new,
                adapter=args.code_adapter, prompt_mode="file-fix",
                model=code_policy.model, tokenizer=code_policy.tokenizer)
        policy = tool_policy
    elif args.policy == "dense-pipeline":
        if not args.code_checkpoint or not args.code_tokenizer:
            raise SystemExit(
                "dense-pipeline needs --code-checkpoint and --code-tokenizer")
        from research.dense_proposer import DenseProposer

        dense_proposer = DenseProposer(
            args.code_checkpoint, args.code_tokenizer, args.device,
            args.max_new).propose
        policy = None
    else:
        tool_adapter = ""
        policy = sc.HFPolicy(args.base, args.adapter, args.device, args.max_new)
    report = {
        "base": args.base, "adapter": args.adapter,
        "tool_adapter": args.tool_adapter,
        "code_adapter": args.code_adapter,
        "code_backend": args.code_backend,
        "code_base": args.code_base,
        "code_checkpoint": args.code_checkpoint,
        "policy": args.policy,
        "mbpp_offset": args.mbpp_offset,
        "mbpp_count": args.mbpp_count,
        "protocol": ["read_file", "read_file", "apply_patch", "run_tests", "finish"],
        "fresh": [], "mbpp": [],
    }

    if not args.skip_fresh:
        for source in _fresh_tasks(Path(args.fresh_root), args.limit_fresh):
            if args.policy == "two":
                row = _run_two(
                    tool_policy, code_proposer, source, "buggy.py",
                    "python -m pytest test_buggy.py -q", "",
                    test_timeout=args.test_timeout)
            elif args.policy == "hf":
                row = _run_hf(
                    policy, source, "buggy.py",
                    "python -m pytest test_buggy.py -q", "",
                    test_timeout=args.test_timeout)
            elif args.policy == "dense-pipeline":
                row = _run_dense(
                    dense_proposer, source, "buggy.py",
                    "python -m pytest test_buggy.py -q", "",
                    test_timeout=args.test_timeout)
            else:
                row = _run_one(
                    policy.model, policy.tokenizer, source, "buggy.py",
                    "python -m pytest test_buggy.py -q", "", args.base,
                    args.adapter, args.device, args.max_new)
            report["fresh"].append(row)
            print("fresh", row["name"], row["success"],
                  row.get("first_tool"), row.get("parse_errors"), flush=True)

    if not args.skip_mbpp:
        from datasets import load_dataset

        rows = list(load_dataset(
            "google-research-datasets/mbpp", "full", split="test"))
        root = Path(tempfile.mkdtemp(prefix="atomzero-mbpp-"))
        for row in rows[args.mbpp_offset:args.mbpp_offset + args.mbpp_count]:
            try:
                source, target, spec = _mbpp_task(row, root)
            except ValueError:
                continue
            if args.policy == "two":
                result = _run_two(
                    tool_policy, code_proposer, source, target,
                    "python -m pytest test_buggy.py -q", spec,
                    test_timeout=args.test_timeout)
            elif args.policy == "hf":
                result = _run_hf(
                    policy, source, target,
                    "python -m pytest test_buggy.py -q", spec,
                    test_timeout=args.test_timeout)
            elif args.policy == "dense-pipeline":
                result = _run_dense(
                    dense_proposer, source, target,
                    "python -m pytest test_buggy.py -q", spec,
                    test_timeout=args.test_timeout)
            else:
                result = _run_one(
                    policy.model, policy.tokenizer, source, target,
                    "python -m pytest test_buggy.py -q", spec, args.base,
                    args.adapter, args.device, args.max_new)
            report["mbpp"].append(result)
            print("mbpp", result["name"], result["success"],
                  result.get("first_tool"), result.get("parse_errors"),
                  flush=True)

    for split in ("fresh", "mbpp"):
        rows = report[split]
        report[f"{split}_passed"] = sum(int(r["success"]) for r in rows)
        report[f"{split}_examples"] = len(rows)
        report[f"{split}_valid_tool_tasks"] = sum(
            int(r.get("steps", 0) > 0) for r in rows)
        report[f"{split}_clean_tool_tasks"] = sum(
            int(r.get("steps", 0) > 0 and r.get("parse_errors", 1) == 0)
            for r in rows)
        report[f"{split}_first_read_tasks"] = sum(
            int(r.get("first_tool") == "read_file") for r in rows)
        report[f"{split}_patch_tasks"] = sum(
            int(r.get("patch_calls", 0) > 0) for r in rows)

    report["tool_gate"] = {
        "fresh_clean": report["fresh_clean_tool_tasks"],
        "fresh_required": 5,
        "mbpp_clean": report["mbpp_clean_tool_tasks"],
        "mbpp_required": 24,
        "pass": (report["fresh_clean_tool_tasks"] >= 5
                 and report["mbpp_clean_tool_tasks"] >= 24),
    }

    Path(args.out).write_text(
        json.dumps(report, indent=2, default=str) + "\n", encoding="utf-8")
    print(json.dumps({
        "fresh": f"{report['fresh_passed']}/{report['fresh_examples']}",
        "mbpp": f"{report['mbpp_passed']}/{report['mbpp_examples']}",
        "fresh_valid": f"{report['fresh_valid_tool_tasks']}/{report['fresh_examples']}",
        "mbpp_valid": f"{report['mbpp_valid_tool_tasks']}/{report['mbpp_examples']}",
        "fresh_clean": f"{report['fresh_clean_tool_tasks']}/{report['fresh_examples']}",
        "mbpp_clean": f"{report['mbpp_clean_tool_tasks']}/{report['mbpp_examples']}",
        "fresh_patch": f"{report['fresh_patch_tasks']}/{report['fresh_examples']}",
        "mbpp_patch": f"{report['mbpp_patch_tasks']}/{report['mbpp_examples']}",
        "tool_gate": report["tool_gate"],
        "out": args.out,
    }, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
