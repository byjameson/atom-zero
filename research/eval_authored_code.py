"""Evaluate a model on an authored task family (code or JSON).

    python research/eval_authored_code.py --family json --split holdout \
        --adapter tmp/kl_update6_b2/adapter \
        --out research/results/authored_json_update6.json
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

# Allow `python research/eval_authored_code.py` to import the research package.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from research.authored_code_holdout import TASKS as CODE_TASKS
from research.authored_json_family import TASKS as JSON_TASKS

FAMILIES = {
    "code": ("authored-code-24-v1", CODE_TASKS),
    "json": ("authored-json-20-v1", JSON_TASKS),
}

CODE_BLOCK = re.compile(r"```(?:python)?\s*(.*?)```", re.DOTALL)


def extract(text: str) -> str:
    match = CODE_BLOCK.search(text or "")
    return (match.group(1) if match else (text or "")).strip()


def prompt_for(task: dict) -> str:
    return (
        "Fix this Python file so the tests pass. Return only the complete "
        "fixed file in one Python code block.\n\n"
        f"File: solution.py\n{task['starter']}\n\n"
        f"Tests:\nfrom solution import *\n\n{task['tests']}\n\n"
        f"Test failure:\n{task['failure']}"
    )


def load_model(base: str, adapter: str, device: str):
    import torch
    from huggingface_hub import hf_hub_download
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(base)
    template = None
    local = Path(base) / "chat_template.jinja"
    if local.is_file():
        template = local
    else:
        try:
            template = Path(hf_hub_download(base, "chat_template.jinja"))
        except Exception:
            template = None
    if template is not None:
        tokenizer.chat_template = template.read_text(encoding="utf-8")
    model = AutoModelForCausalLM.from_pretrained(
        base, torch_dtype=torch.float16)
    if adapter:
        from peft import PeftModel

        model = PeftModel.from_pretrained(model, adapter)
    model.to(device)
    model.eval()
    return model, tokenizer


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="byjameson/atom-zero-1.5b")
    parser.add_argument("--adapter", default="")
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--max-new", type=int, default=512)
    parser.add_argument("--family", choices=sorted(FAMILIES), default="code")
    parser.add_argument("--split", default="",
                        help="optional task split, e.g. train1/train2/holdout")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument(
        "--out", default="research/results/authored_code.json")
    args = parser.parse_args(argv)

    import torch

    benchmark, family_tasks = FAMILIES[args.family]
    out_path = Path(args.out)
    completed = {}
    if out_path.is_file():
        data = json.loads(out_path.read_text(encoding="utf-8"))
        completed = {row["name"]: row for row in data.get("results") or []}
    tasks = [task for task in family_tasks
             if not args.split or task.get("split") == args.split]
    tasks = tasks[:args.limit] if args.limit else tasks
    model, tokenizer = load_model(args.base, args.adapter, args.device)
    results = []
    for task in tasks:
        if task["name"] in completed:
            results.append(completed[task["name"]])
            continue
        prompt = prompt_for(task)
        inputs = tokenizer.apply_chat_template(
            [{"role": "user", "content": prompt}],
            add_generation_prompt=True, return_tensors="pt",
            return_dict=True).to(model.device)
        with torch.inference_mode():
            output = model.generate(
                **inputs, max_new_tokens=args.max_new, do_sample=False,
                pad_token_id=tokenizer.eos_token_id)
        raw = tokenizer.decode(
            output[0][inputs["input_ids"].shape[1]:],
            skip_special_tokens=True).strip()
        code = extract(raw)
        success = False
        error = ""
        with tempfile.TemporaryDirectory(prefix="authored-eval-") as tmp:
            path = Path(tmp)
            (path / "solution.py").write_text(code + "\n", encoding="utf-8")
            (path / "test_solution.py").write_text(
                f"from solution import *\n\n{task['tests']}\n",
                encoding="utf-8")
            try:
                proc = subprocess.run(
                    [sys.executable, "-m", "pytest", "-q",
                     "test_solution.py"],
                    cwd=path, capture_output=True, text=True, timeout=30)
                success = proc.returncode == 0
                if not success:
                    error = (proc.stdout + proc.stderr)[-600:]
            except subprocess.TimeoutExpired:
                error = "timeout"
        row = {"name": task["name"], "kind": task["kind"],
               "success": success, "error": error,
               "generated_bytes": len(code), "answer": raw}
        results.append(row)
        print(task["name"], task["kind"], success, len(code), flush=True)
        partial = {
            "benchmark": benchmark,
            "adapter": args.adapter,
            "limit": len(results),
            "passed": sum(bool(r["success"]) for r in results),
            "examples": len(results),
            "results": results,
        }
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(
            json.dumps(partial, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8")
    passed = sum(1 for row in results if row["success"])
    report = {
        "benchmark": benchmark,
        "base": args.base,
        "adapter": args.adapter,
        "limit": len(results),
        "passed": passed,
        "examples": len(results),
        "pass_rate": round(passed / max(len(results), 1), 3),
        "results": results,
    }
    out_path.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    print(json.dumps({key: report[key] for key in
                      ("limit", "passed", "examples", "pass_rate")}))
    print("out", out_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
