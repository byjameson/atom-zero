"""Unbiased pass@k for a Hugging Face code model on buggy Python tasks.

Each task directory contains a buggy file and a test file. The model gets one
independent generation per sample; tests decide pass/fail. pass@k is the
unbiased estimator 1 - C(n-c, k) / C(n, k), not feedback retries.

Usage:
  python research/agent_pass_at_k.py --tasks-root examples/agent_loop_fresh \
    --base byjameson/atom-zero-1.5b --adapter dist/portfolio/adapters/v1 \
    --samples 4 --k 1 2 4 --device cuda \
    --out research/results/pass_at_k_rle.json --limit 1
"""
from __future__ import annotations

import argparse
import json
import math
import shlex
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from atomzero import sandbox  # noqa: E402
from research import agent_coding_loop as loop  # noqa: E402


def _pass_at_k(n: int, c: int, k: int) -> float | None:
    if k > n:
        return None
    if n - c < k:
        return 1.0
    return 1.0 - math.comb(n - c, k) / math.comb(n, k)


def _load(base: str, adapter: str, device: str):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(base, trust_remote_code=True)
    dtype = torch.float32 if device == "cpu" else torch.float16
    model = AutoModelForCausalLM.from_pretrained(
        base, torch_dtype=dtype, low_cpu_mem_usage=True,
        trust_remote_code=True)
    if adapter:
        from peft import PeftModel

        model = PeftModel.from_pretrained(model, adapter)
    model.to(device).eval()
    return model, tokenizer


def _prompt(task: loop.CodingTask, current: str, tokenizer) -> str:
    doc, signature = loop._task_spec(task, current)
    instruction = (
        "Write a Python function for this task.\n"
        f"{doc}\n"
        f"Signature: {signature}\n"
        "Return only the complete function code in one Python code block.")
    return tokenizer.apply_chat_template(
        [{"role": "user", "content": instruction}],
        tokenize=False, add_generation_prompt=True)


def _generate(model, tokenizer, prompt: str, device: str, *,
              max_new: int, temperature: float, seed: int) -> str:
    import torch

    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
    inputs = tokenizer(prompt, return_tensors="pt").to(device)
    kwargs = {
        "max_new_tokens": max_new,
        "repetition_penalty": 1.05,
        "pad_token_id": tokenizer.eos_token_id,
    }
    if temperature > 0:
        kwargs.update(do_sample=True, temperature=temperature, top_p=0.95)
    else:
        kwargs.update(do_sample=False)
    with torch.inference_mode():
        output = model.generate(**inputs, **kwargs)
    text = tokenizer.decode(
        output[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True)
    return loop._extract_code(text)


def _run_one(source: Path, target: str, test_command: str, code: str) -> dict:
    workspace = Path(tempfile.mkdtemp(prefix="atomzero-passk-"))
    try:
        shutil.copytree(source, workspace, dirs_exist_ok=True)
        (workspace / target).write_text(code, encoding="utf-8")
        result = sandbox.run_tests(
            workspace, command=shlex.split(test_command), timeout=120)
        return {
            "passed": result["returncode"] == 0,
            "tests_passed": result.get("tests_passed", 0),
            "tests_failed": result.get("tests_failed", 0),
            "output": (result.get("stdout_tail", "")
                       + result.get("stderr_tail", ""))[-2000:],
        }
    finally:
        shutil.rmtree(workspace, ignore_errors=True)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tasks-root", required=True)
    parser.add_argument("--tasks", nargs="*", default=[])
    parser.add_argument("--target-file", default="buggy.py")
    parser.add_argument("--test-command", default="python -m pytest test_buggy.py -q")
    parser.add_argument("--base", default="byjameson/atom-zero-1.5b")
    parser.add_argument("--adapter", default="")
    parser.add_argument("--samples", type=int, default=4)
    parser.add_argument("--k", type=int, nargs="+", default=[1, 2, 4])
    parser.add_argument("--temperature", type=float, default=0.7)
    parser.add_argument("--max-new", type=int, default=256)
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--seed", type=int, default=44)
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)

    root = Path(args.tasks_root).resolve()
    names = args.tasks or sorted(
        p.name for p in root.iterdir()
        if p.is_dir() and (p / args.target_file).is_file())
    if args.limit:
        names = names[:args.limit]
    if not names:
        raise SystemExit("no tasks found")

    model, tokenizer = _load(args.base, args.adapter, args.device)
    report = {
        "base": args.base,
        "adapter": args.adapter,
        "samples": args.samples,
        "temperature": args.temperature,
        "tasks": {},
    }
    for name in names:
        source = root / name
        current = (source / args.target_file).read_text(encoding="utf-8")
        task = loop.CodingTask(
            name=name, source_dir=source, target_file=args.target_file,
            test_command=shlex.split(args.test_command), prompt="")
        prompt = _prompt(task, current, tokenizer)
        rows = []
        for sample in range(args.samples):
            code = _generate(
                model, tokenizer, prompt, args.device,
                max_new=args.max_new, temperature=args.temperature,
                seed=args.seed + sample)
            result = _run_one(
                source, args.target_file, args.test_command, code)
            rows.append({"sample": sample, "code": code[:4000], **result})
        passes = sum(int(row["passed"]) for row in rows)
        report["tasks"][name] = {
            "samples": args.samples,
            "passes": passes,
            "rows": rows,
        }
        print(f"{name}: {passes}/{args.samples}", flush=True)

    for k in args.k:
        values = [
            value for task in report["tasks"].values()
            if (value := _pass_at_k(task["samples"], task["passes"], k))
            is not None
        ]
        report[f"pass@{k}"] = sum(values) / len(values) if values else None

    Path(args.out).write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(
        {f"pass@{k}": report[f"pass@{k}"] for k in args.k}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
