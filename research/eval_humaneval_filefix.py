"""Evaluate the code LoRA on new HumanEval tasks in file-fix form.

HumanEval is disjoint from the MBPP data used for training. Each task is
converted to the file-fix shape: a starter file with a stub body plus the
official test function. Generated code is executed with pytest.

    python research/eval_humaneval_filefix.py --limit 60
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = (Path.home() / ".cache" / "huggingface" / "hub" /
        "models--byjameson--atom-zero-1.5b" / "snapshots" /
        "16cb2da76c3761d5235161a99a573f4d557bae86")
ADAPTER = ROOT / "tmp" / "code_lora_v2_s23" / "adapter"
CODE_BLOCK = re.compile(r"```(?:python)?\s*(.*?)```", re.DOTALL)


def extract_code(text: str) -> str:
    match = CODE_BLOCK.search(text or "")
    return (match.group(1) if match else (text or "")).strip()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=60)
    parser.add_argument("--offset", type=int, default=0)
    parser.add_argument("--adapter", default=str(ADAPTER))
    parser.add_argument("--save-dir", default="")
    parser.add_argument("--max-new", type=int, default=512)
    parser.add_argument("--out", default="research/results/humaneval_filefix_s23.json")
    args = parser.parse_args(argv)

    import torch
    from datasets import load_dataset
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer

    rows = load_dataset("openai/openai_humaneval", split="test")
    stop = min(args.offset + args.limit, len(rows))
    rows = rows.select(range(args.offset, stop))
    out_path = Path(args.out)
    completed = {}
    if out_path.is_file():
        try:
            previous = json.loads(out_path.read_text(encoding="utf-8"))
            completed = {row["task_id"]: row
                         for row in previous.get("results", [])}
            print("resume: already completed", len(completed), flush=True)
        except (OSError, json.JSONDecodeError):
            completed = {}
    tokenizer = AutoTokenizer.from_pretrained(BASE)
    model = AutoModelForCausalLM.from_pretrained(
        BASE, torch_dtype=torch.float16, low_cpu_mem_usage=True)
    model = PeftModel.from_pretrained(model, args.adapter)
    model.to("cuda").eval()

    results = []
    for index, row in enumerate(rows):
        if row["task_id"] in completed:
            results.append(completed[row["task_id"]])
            print("skip", row["task_id"], flush=True)
            continue
        entry = row["entry_point"]
        starter = row["prompt"].rstrip() + "\n    raise NotImplementedError\n"
        test_code = (row["test"].rstrip()
                     + f"\n\n\ndef test_solution():\n    check({entry})\n")
        prompt = (f"Fix this Python file so the tests pass. Return only the "
                  f"complete fixed file in one Python code block.\n\n"
                  f"File: solution.py\n{starter}\n\nTests:\n{test_code}\n\n"
                  f"Test failure:\nNotImplementedError")
        inputs = tokenizer.apply_chat_template(
            [{"role": "user", "content": prompt}],
            add_generation_prompt=True, return_tensors="pt",
            return_dict=True).to(model.device)
        started = time.perf_counter()
        with torch.inference_mode():
            output = model.generate(
                **inputs, max_new_tokens=args.max_new, do_sample=False,
                pad_token_id=tokenizer.eos_token_id)
        elapsed = time.perf_counter() - started
        text = tokenizer.decode(
            output[0][inputs["input_ids"].shape[1]:],
            skip_special_tokens=True)
        code = extract_code(text)
        success = False
        error = ""
        with tempfile.TemporaryDirectory(prefix="humaneval-") as tmp:
            path = Path(tmp)
            (path / "solution.py").write_text(code + "\n", encoding="utf-8")
            (path / "test_solution.py").write_text(
                "from solution import *\n\n" + test_code + "\n",
                encoding="utf-8")
            try:
                run = subprocess.run(
                    [sys.executable, "-m", "pytest", "-q", "test_solution.py"],
                    cwd=path, capture_output=True, text=True, timeout=30)
                success = run.returncode == 0
                if not success:
                    error = (run.stdout + run.stderr)[-600:]
            except subprocess.TimeoutExpired:
                error = "timeout"
        if success and args.save_dir:
            save = Path(args.save_dir)
            save.mkdir(parents=True, exist_ok=True)
            (save / f"{row['task_id'].replace('/', '_')}.py").write_text(
                code + "\n", encoding="utf-8")
        result = {
            "task_id": row["task_id"], "entry_point": entry,
            "success": success, "elapsed_s": round(elapsed, 2),
            "generated_bytes": len(code), "error": error,
        }
        results.append(result)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        partial = {
            "benchmark": "humaneval-filefix-v1",
            "model": "byjameson/atom-zero-1.5b + adapter",
            "limit": len(results), "max_new": args.max_new,
            "passed": sum(1 for row in results if row["success"]),
            "examples": len(results),
            "results": results,
        }
        out_path.write_text(
            json.dumps(partial, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8")
        print(row["task_id"], success, round(elapsed, 1),
              "bytes", len(code), flush=True)

    passed = sum(1 for row in results if row["success"])
    report = {
        "benchmark": "humaneval-filefix-v1",
        "model": "byjameson/atom-zero-1.5b + adapter",
        "limit": len(results), "max_new": args.max_new,
        "passed": passed, "examples": len(results),
        "pass_rate": round(passed / max(len(results), 1), 3),
        "results": results,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    print(json.dumps({k: report[k] for k in (
        "benchmark", "limit", "passed", "examples", "pass_rate")},
        indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
