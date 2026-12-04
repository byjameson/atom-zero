"""True pass@k for the two-model controller.

The tool-SFT model chooses tools greedily; the code model samples K independent
patches per task. Each sample runs the full controller (read, patch, test,
optional repair) and tests decide pass/fail. pass@k is the unbiased estimator
1 - C(n-c, k) / C(n, k) over independent samples, not feedback retries.

Splits:
  fresh  examples/agent_loop_fresh (six tasks)
  mbpp   MBPP test rows 0-29 (task IDs 11-40), disjoint from the tool-SFT 41-70
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from research import agent_coding_loop as coding  # noqa: E402
from research import controller_eval as ce  # noqa: E402
from research import structured_controller as sc  # noqa: E402


def pass_at_k(n: int, c: int, k: int) -> float | None:
    if k > n:
        return None
    if n - c < k:
        return 1.0
    return 1.0 - math.comb(n - c, k) / math.comb(n, k)


def _fresh_tasks(args) -> list[tuple[Path, str, str]]:
    root = Path(args.fresh_root)
    tasks = sorted(
        p for p in root.iterdir()
        if p.is_dir() and (p / "buggy.py").is_file())
    if args.tasks:
        wanted = set(args.tasks)
        tasks = [p for p in tasks if p.name in wanted]
    if args.limit:
        tasks = tasks[:args.limit]
    return [(p, "buggy.py", "") for p in tasks]


def _mbpp_tasks(args) -> list[tuple[Path, str, str]]:
    from datasets import load_dataset

    rows = list(load_dataset(
        "google-research-datasets/mbpp", "full", split="test"))
    rows = rows[args.mbpp_offset:args.mbpp_offset + args.mbpp_count]
    root = Path(tempfile.mkdtemp(prefix="atomzero-passk-mbpp-"))
    tasks = []
    for row in rows:
        try:
            source, target, spec = ce._mbpp_task(row, root)
        except ValueError:
            continue
        tasks.append((source, target, spec))
    if args.tasks:
        wanted = set(args.tasks)
        tasks = [t for t in tasks if t[0].name in wanted]
    return tasks


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=["fresh", "mbpp"], default="fresh")
    parser.add_argument("--fresh-root", default="examples/agent_loop_fresh")
    parser.add_argument("--mbpp-count", type=int, default=30)
    parser.add_argument("--mbpp-offset", type=int, default=0)
    parser.add_argument("--tasks", nargs="*", default=[])
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--samples", type=int, default=4)
    parser.add_argument("--k", type=int, nargs="+", default=[1, 2, 4])
    parser.add_argument("--temperature", type=float, default=0.8)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--base", default="byjameson/atom-zero-1.5b")
    parser.add_argument("--tool-adapter", default="checkpoints/tool-lora-v1/adapter")
    parser.add_argument("--code-adapter", default="dist/portfolio/adapters/v1")
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--max-new", type=int, default=256)
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)

    tasks = _fresh_tasks(args) if args.split == "fresh" else _mbpp_tasks(args)
    if not tasks:
        raise SystemExit("no tasks found")

    tool_policy = sc.HFPolicy(
        args.base, args.tool_adapter, args.device, args.max_new)
    code_policy = sc.HFPolicy(
        args.base, args.code_adapter, args.device, args.max_new)
    test_command = "python -m pytest test_buggy.py -q"

    rows = []
    for source, target, spec in tasks:
        flags = []
        for sample in range(args.samples):
            proposer = coding.hf_proposer(
                args.base, args.device, max_new=args.max_new,
                adapter=args.code_adapter, prompt_mode="generate",
                model=code_policy.model, tokenizer=code_policy.tokenizer,
                temperature=args.temperature, seed=args.seed + sample)
            result = ce._run_two(
                tool_policy, proposer, source, target, test_command, spec)
            flags.append(bool(result["success"]))
        c = sum(flags)
        rows.append({"name": source.name, "flags": flags, "passes": c})
        print(json.dumps({"task": source.name, "flags": flags}), flush=True)

    keys = [k for k in args.k if k <= args.samples]
    report = {
        "split": args.split,
        "base": args.base,
        "tool_adapter": args.tool_adapter,
        "code_adapter": args.code_adapter,
        "samples": args.samples,
        "temperature": args.temperature,
        "tasks": [r["name"] for r in rows],
        "per_task": rows,
        "pass_at_k": {
            str(k): (
                sum(pass_at_k(args.samples, r["passes"], k) or 0.0
                    for r in rows) / len(rows)
            )
            for k in keys
        },
        "task_success_at_1": (
            sum(1 for r in rows if r["flags"][0]) / len(rows)),
        "any_success": (
            sum(1 for r in rows if r["passes"] > 0) / len(rows)),
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"summary": report["pass_at_k"],
                      "any_success": report["any_success"]}), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
