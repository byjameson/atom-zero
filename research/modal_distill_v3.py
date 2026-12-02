"""Teacher-distilled v3: 7B coder repairs dev-set failures, distill to 1.5B.

The teacher only sees tasks from MBPP validation[:30] (the dev split). The
student is then evaluated on validation[30:60] and validation[60:90], which
were never used for training, plus the fresh six-task agent suite.
"""
from __future__ import annotations

import json
import os
import random
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import modal

app = modal.App("atom-zero-distill-v3")
image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("git")
    .pip_install("torch", "transformers", "accelerate", "datasets",
                 "sentencepiece", "huggingface_hub", "peft", "pytest",
                 "bitsandbytes")
)
models = modal.Volume.from_name("atom-zero-models", create_if_missing=True)
skills = modal.Volume.from_name("atom-zero-skills", create_if_missing=True)
BASE = ("/models/atom-zero-1.5b-base"
        if Path("/models/atom-zero-1.5b-base").exists()
        else "byjameson/atom-zero-1.5b")
TEACHER = "Qwen/Qwen2.5-Coder-7B-Instruct"
ADAPTER = "/models/atom-zero-distill-v3"


def _signature(code: str) -> str:
    for line in code.splitlines():
        if line.lstrip().startswith("def "):
            return line.strip()
    return ""


def _instruction(row: dict) -> str:
    return (
        "Write a Python function for this task.\n"
        f"{row.get('text', '').strip()}\n"
        f"Signature: {_signature(row.get('code', ''))}\n"
        "Return only the complete function code in one Python code block.")


def _repair_instruction(row: dict, code: str, output: str) -> str:
    return (
        "Fix this Python function so the tests pass. Return only the "
        "complete function code in one Python code block.\n\n"
        f"Task: {row.get('text', '').strip()}\n"
        f"{code}\n\n"
        f"Test failure:\n{output[-1000:]}")


def _extract_code(text: str) -> str:
    match = re.search(r"```(?:python)?\s*(.*?)```", text, re.DOTALL)
    body = match.group(1) if match else text
    lines = body.splitlines()
    for index, line in enumerate(lines):
        if line.lstrip().startswith(("def ", "import ", "from ", "class ")):
            return "\n".join(lines[index:]).strip() + "\n"
    return body.strip() + "\n"


def _run_one(code: str, row: dict, workdir: Path) -> tuple[bool, str]:
    program = (code + "\n" + str(row.get("test_setup_code") or "") + "\n"
               + "\n".join(str(item) for item in row.get("test_list", [])))
    path = workdir / f"test_{row['task_id']}.py"
    path.write_text(program, encoding="utf-8")
    try:
        result = subprocess.run(
            [sys.executable, str(path)], cwd=workdir, capture_output=True,
            text=True, encoding="utf-8", errors="replace", timeout=10,
            env={"PATH": os.environ.get("PATH", ""),
                 "PYTHONIOENCODING": "utf-8"})
        return result.returncode == 0, (result.stdout + result.stderr)[-1000:]
    except subprocess.TimeoutExpired:
        return False, "timeout"


def _read_jsonl(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()]


@app.function(image=image, gpu="T4", timeout=10800,
              volumes={"/models": models, "/skills": skills})
def run(base_second: int = 0) -> dict:
    import torch
    from datasets import load_dataset
    from peft import PeftModel
    from transformers import (AutoModelForCausalLM, AutoTokenizer,
                              BitsAndBytesConfig)

    work = Path("/root/work")
    work.mkdir(parents=True, exist_ok=True)
    repo = work / "atom-zero"
    if not repo.exists():
        subprocess.run(["git", "clone", "--depth", "1",
                        "https://github.com/byjameson/atom-zero.git",
                        str(repo)], check=True)
    sys.path.insert(0, str(repo / "src"))
    sys.path.insert(0, str(repo))
    from research import agent_coding_loop, agent_loop_suite

    data = load_dataset("google-research-datasets/mbpp", "full")
    dev = list(data["validation"])[:30]
    clean = list(data["validation"])[30:60]
    second = list(data["validation"])[60:90]
    by_id = {row["task_id"]: row for row in dev}
    failures = {record["task_id"]: record
                for record in _read_jsonl(
                    Path("/skills/mbpp_lora30/failures.jsonl"))}
    out_dir = Path("/skills/distill_v3")
    out_dir.mkdir(parents=True, exist_ok=True)
    workdir = Path(tempfile.mkdtemp(prefix="distill-v3-"))

    # 1. Teacher repairs the dev failures.
    teacher = AutoModelForCausalLM.from_pretrained(
        TEACHER, device_map="cuda", trust_remote_code=True,
        quantization_config=BitsAndBytesConfig(
            load_in_4bit=True, bnb_4bit_quant_type="nf4",
            bnb_4bit_use_double_quant=True,
            bnb_4bit_compute_dtype=torch.float16))
    teacher_tok = AutoTokenizer.from_pretrained(TEACHER, trust_remote_code=True)
    teacher.eval()

    def teacher_generate(prompt: str) -> str:
        inputs = teacher_tok(prompt, return_tensors="pt").to("cuda")
        with torch.inference_mode():
            output = teacher.generate(
                **inputs, max_new_tokens=320, do_sample=False,
                pad_token_id=teacher_tok.eos_token_id)
        return teacher_tok.decode(
            output[0][inputs["input_ids"].shape[1]:],
            skip_special_tokens=True)

    teacher_rows = []
    teacher_failures = []
    for task_id, record in failures.items():
        row = by_id.get(task_id)
        if row is None:
            continue
        prompt = teacher_tok.apply_chat_template(
            [{"role": "user", "content": _instruction(row)}],
            tokenize=False, add_generation_prompt=True)
        attempts = []
        verified = ""
        for attempt in range(2):
            code = _extract_code(teacher_generate(prompt))
            ok, output = _run_one(code, row, workdir)
            attempts.append({"attempt": attempt + 1, "code": code,
                             "output": output, "passed": ok})
            if ok:
                verified = code
                break
            prompt = teacher_tok.apply_chat_template(
                [{"role": "user", "content": _instruction(row)},
                 {"role": "assistant", "content": code},
                 {"role": "user", "content":
                  "This code failed the tests:\n" + output
                  + "\nFix it. Return only the complete function code."}],
                tokenize=False, add_generation_prompt=True)
        teacher_rows.append({"task_id": task_id,
                             "verified": bool(verified),
                             "code": verified,
                             "attempts": attempts,
                             "v1_attempts": record.get("attempts", [])})
        if not verified:
            teacher_failures.append(task_id)
        print("teacher", task_id, bool(verified), flush=True)
    del teacher
    torch.cuda.empty_cache()

    # 2. Base replay: the student's own verified dev solutions.
    tokenizer = AutoTokenizer.from_pretrained(BASE, trust_remote_code=True)
    base = AutoModelForCausalLM.from_pretrained(
        BASE, torch_dtype=torch.float16, device_map="cuda",
        trust_remote_code=True)
    base.eval()

    def base_generate(prompt: str) -> str:
        inputs = tokenizer(prompt, return_tensors="pt").to("cuda")
        with torch.inference_mode():
            output = base.generate(
                **inputs, max_new_tokens=256, do_sample=False,
                pad_token_id=tokenizer.eos_token_id)
        return tokenizer.decode(
            output[0][inputs["input_ids"].shape[1]:],
            skip_special_tokens=True)

    base_rows = []
    for row in dev:
        prompt = tokenizer.apply_chat_template(
            [{"role": "user", "content": _instruction(row)}],
            tokenize=False, add_generation_prompt=True)
        code = _extract_code(base_generate(prompt))
        ok, output = _run_one(code, row, workdir)
        base_rows.append({"task_id": row["task_id"], "code": code,
                          "passed": ok, "output": output})
    del base
    torch.cuda.empty_cache()

    # 3. Build the distillation set.
    rows = []
    for item in teacher_rows:
        if not item["verified"]:
            continue
        row = by_id[item["task_id"]]
        for _ in range(4):
            rows.append({"user": _instruction(row),
                         "assistant": item["code"]})
        failed = next((attempt for attempt in item["v1_attempts"]
                       if not attempt.get("passed")), None)
        if failed:
            for _ in range(2):
                rows.append({
                    "user": _repair_instruction(
                        row, failed["code"], failed.get("output", "")),
                    "assistant": item["code"]})
    for item in base_rows:
        if item["passed"]:
            rows.append({"user": _instruction(by_id[item["task_id"]]),
                         "assistant": item["code"]})
    general = random.Random(2026).sample(list(data["train"]), 100)
    for row in general:
        rows.append({"user": _instruction(row),
                     "assistant": row["code"]})
    data_path = repo / "data/distill_v3/train.jsonl"
    data_path.parent.mkdir(parents=True, exist_ok=True)
    data_path.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
        encoding="utf-8")
    (out_dir / "teacher_rows.json").write_text(
        json.dumps(teacher_rows, indent=2) + "\n", encoding="utf-8")
    (out_dir / "train_rows.jsonl").write_text(
        data_path.read_text(encoding="utf-8"), encoding="utf-8")
    skills.commit()

    # 4. Train a light adapter.
    train = subprocess.run(
        [sys.executable, "research/train_sft_lora.py",
         "--base", BASE, "--data", str(data_path),
         "--out", str(work / "lora-v3"),
         "--steps", "250", "--seq", "384", "--batch", "1",
         "--grad-accum", "4", "--lr", "5e-5",
         "--rank", "8", "--alpha", "16", "--warmup", "10",
         "--save-every", "250"],
        cwd=repo, capture_output=True, text=True,
        env={**os.environ, "PYTHONPATH": "src:."})
    if train.returncode != 0:
        return {"train_returncode": train.returncode,
                "train_tail": (train.stdout + train.stderr)[-4000:]}
    import shutil
    shutil.copytree(work / "lora-v3" / "adapter", ADAPTER,
                    dirs_exist_ok=True)
    models.commit()

    # 5. Evaluate on both held-out splits.
    tokenizer = AutoTokenizer.from_pretrained(BASE, trust_remote_code=True)
    model = AutoModelForCausalLM.from_pretrained(
        BASE, torch_dtype=torch.float16, device_map="cuda",
        trust_remote_code=True)
    model = PeftModel.from_pretrained(model, ADAPTER)
    model.eval()

    def generate(prompt: str) -> str:
        inputs = tokenizer(prompt, return_tensors="pt").to("cuda")
        with torch.inference_mode():
            output = model.generate(
                **inputs, max_new_tokens=256, do_sample=False,
                pad_token_id=tokenizer.eos_token_id)
        return tokenizer.decode(
            output[0][inputs["input_ids"].shape[1]:],
            skip_special_tokens=True)

    def eval_mbpp(rows: list[dict], label: str) -> dict:
        pass1 = pass2 = 0
        records = []
        for row in rows:
            outcomes = []
            code = ""
            prompt = tokenizer.apply_chat_template(
                [{"role": "user", "content": _instruction(row)}],
                tokenize=False, add_generation_prompt=True)
            for attempt in range(2):
                code = _extract_code(generate(prompt))
                ok, output = _run_one(code, row, workdir)
                outcomes.append(ok)
                if ok:
                    break
                prompt = tokenizer.apply_chat_template(
                    [{"role": "user", "content": _instruction(row)},
                     {"role": "assistant", "content": code},
                     {"role": "user", "content":
                      "This code failed the tests:\n" + output
                      + "\nFix it. Return only the complete function code."}],
                    tokenize=False, add_generation_prompt=True)
            pass1 += int(outcomes[0])
            pass2 += int(any(outcomes))
            records.append({"task_id": row["task_id"],
                            "outcomes": outcomes})
            print(label, row["task_id"], outcomes, flush=True)
        return {"tasks": len(rows), "pass_at_1": pass1, "pass_at_2": pass2,
                "records": records}

    clean_result = eval_mbpp(clean, "clean")
    second_result = eval_mbpp(second, "second")

    proposer = lambda task, current, last_error: _extract_code(generate(
        tokenizer.apply_chat_template(
            [{"role": "user", "content":
              "Fix this Python file so the tests pass. Return only the "
              "complete fixed file in one Python code block.\n\n"
              f"File: {task.target_file}\n{current}\n\n"
              f"Test failure:\n{last_error or 'none'}"}],
            tokenize=False, add_generation_prompt=True)))
    agent = {}
    for split, tasks in (("train", agent_loop_suite._tasks()),
                         ("holdout", agent_loop_suite._holdout_tasks()),
                         ("fresh", agent_loop_suite._fresh_tasks())):
        rows_out = []
        for task in tasks:
            loop = agent_coding_loop.run_loop(
                task.loop_task, proposer, max_attempts=2,
                skill_library=Path(f"/skills/distill_v3/agent_{split}"))
            attempts = loop["attempts"]
            rows_out.append({
                "name": task.name,
                "pass_at_1": bool(attempts and attempts[0]["passed"]),
                "pass_at_k": bool(loop["success"]),
            })
        agent[split] = {
            "tasks": len(rows_out),
            "pass_at_1": sum(int(row["pass_at_1"]) for row in rows_out),
            "pass_at_k": sum(int(row["pass_at_k"]) for row in rows_out),
            "rows": rows_out,
        }

    gate = {
        "clean30_pass_at_1": clean_result["pass_at_1"],
        "clean30_pass_at_2": clean_result["pass_at_2"],
        "second30_pass_at_1": second_result["pass_at_1"],
        "second30_pass_at_2": second_result["pass_at_2"],
        "fresh_pass_at_k": agent["fresh"]["pass_at_k"],
        "thresholds": {"clean30_pass_at_1": 16, "clean30_pass_at_2": 18,
                       "fresh_pass_at_k": 4},
    }
    ok = (clean_result["pass_at_1"] >= 16
          and clean_result["pass_at_2"] >= 18
          and agent["fresh"]["pass_at_k"] >= 4)
    if base_second:
        gate["thresholds"]["second30_pass_at_1"] = base_second
        ok = ok and second_result["pass_at_1"] >= base_second
    gate["decision"] = "promotable" if ok else "hold"
    report = {"teacher_verified": sum(int(row["verified"])
                                      for row in teacher_rows),
              "teacher_total": len(teacher_rows),
              "train_rows": len(rows),
              "clean30": clean_result,
              "second30": second_result,
              "agent": agent,
              "gate": gate}
    (out_dir / "gate_v3.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8")
    skills.commit()
    return report


@app.local_entrypoint()
def main(base_second: int = 0):
    print(json.dumps(run.remote(base_second), indent=2)[:20000])
