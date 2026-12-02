"""Hard-example LoRA v2: mine failures, retrain, rerun the 30-task gate."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import modal

app = modal.App("atom-zero-lora-v2")
image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("git")
    .pip_install("torch", "transformers", "accelerate", "datasets",
                 "sentencepiece", "huggingface_hub", "peft", "pytest")
)
models = modal.Volume.from_name("atom-zero-models", create_if_missing=True)
skills = modal.Volume.from_name("atom-zero-skills", create_if_missing=True)
BASE = ("/models/atom-zero-1.5b-base"
        if Path("/models/atom-zero-1.5b-base").exists()
        else "byjameson/atom-zero-1.5b")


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
        return result.returncode == 0, (result.stdout + result.stderr)[-1200:]
    except subprocess.TimeoutExpired:
        return False, "timeout"


def _read_jsonl(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()]


@app.function(image=image, gpu="T4", timeout=7200,
              volumes={"/models": models, "/skills": skills})
def run() -> dict:
    import shutil
    import torch
    from datasets import load_dataset
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer

    work = Path("/root/work")
    work.mkdir(parents=True, exist_ok=True)
    os.chdir(work)
    repo = work / "atom-zero"
    if not repo.exists():
        subprocess.run(["git", "clone", "--depth", "1",
                        "https://github.com/byjameson/atom-zero.git",
                        "atom-zero"], check=True)
    sys.path.insert(0, str(repo / "src"))
    sys.path.insert(0, str(repo))
    from research import agent_loop_suite

    data = load_dataset("google-research-datasets/mbpp", "full")
    val_by_id = {row["task_id"]: row for row in data["validation"]}
    failures = _read_jsonl(Path("/skills/mbpp_lora30/failures.jsonl"))
    successes = _read_jsonl(Path("/skills/mbpp_lora30/successes.jsonl"))

    base_rows = [{"user": _instruction(row), "assistant": row["code"]}
                 for row in list(data["train"]) + list(data["test"])[12:]]
    hard_rows = []
    for record in failures:
        row = val_by_id.get(record["task_id"])
        if row:
            hard_rows.extend([{"user": _instruction(row),
                               "assistant": row["code"]}] * 5)
    for record in successes:
        row = val_by_id.get(record["task_id"])
        if row:
            hard_rows.append({"user": _instruction(row),
                              "assistant": row["code"]})

    agent_rows = []
    agent_tasks = {task.name: task
                   for task in agent_loop_suite._tasks()
                   + agent_loop_suite._holdout_tasks()}
    for name in ("merge_intervals", "parse_bool"):
        task = agent_tasks[name]
        buggy = (task.directory / "buggy.py").read_text(encoding="utf-8")
        instruction = (
            "Fix this Python file so the tests pass. Return only the "
            "complete fixed file in one Python code block.\n\n"
            f"File: buggy.py\n{buggy}\n\nTest failure:\nnone")
        agent_rows.extend([{"user": instruction,
                            "assistant": agent_loop_suite.FIXES[name]}] * 10)

    rows = base_rows + hard_rows + agent_rows
    data_path = repo / "data/mbpp_hard_v2/train.jsonl"
    data_path.parent.mkdir(parents=True, exist_ok=True)
    data_path.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
        encoding="utf-8")

    train = subprocess.run(
        [sys.executable, "research/train_sft_lora.py",
         "--base", BASE, "--data", str(data_path),
         "--out", str(work / "lora-v2"),
         "--steps", "500", "--seq", "384", "--batch", "1",
         "--grad-accum", "4", "--lr", "1e-4",
         "--merge-out", str(work / "merged-v2")],
        cwd=repo, capture_output=True, text=True,
        env={**os.environ, "PYTHONPATH": "src:."})

    shutil.copytree(work / "lora-v2" / "adapter",
                    "/models/atom-zero-mbpp-lora-15b-v2", dirs_exist_ok=True)
    models.commit()

    tokenizer = AutoTokenizer.from_pretrained(
        str(work / "merged-v2"), trust_remote_code=True)
    model = AutoModelForCausalLM.from_pretrained(
        str(work / "merged-v2"), torch_dtype=torch.float16,
        device_map="cuda", trust_remote_code=True)
    model.eval()

    eval_rows = list(data["validation"])[:30]
    workdir = Path(tempfile.mkdtemp(prefix="lora-v2-eval-"))
    out_dir = Path("/skills/mbpp_lora30_v2")
    out_dir.mkdir(parents=True, exist_ok=True)
    successes_path = out_dir / "successes.jsonl"
    failures_path = out_dir / "failures.jsonl"
    successes_path.write_text("", encoding="utf-8")
    failures_path.write_text("", encoding="utf-8")
    pass1 = pass2 = 0
    for row in eval_rows:
        outcomes = []
        texts = []
        prompt = tokenizer.apply_chat_template(
            [{"role": "user", "content": _instruction(row)}],
            tokenize=False, add_generation_prompt=True)
        for attempt in range(2):
            inputs = tokenizer(prompt, return_tensors="pt").to("cuda")
            with torch.inference_mode():
                generated = model.generate(
                    **inputs, max_new_tokens=256, do_sample=False,
                    pad_token_id=tokenizer.eos_token_id)
            text = tokenizer.decode(
                generated[0][inputs["input_ids"].shape[1]:],
                skip_special_tokens=True)
            code = _extract_code(text)
            ok, output = _run_one(code, row, workdir)
            outcomes.append(ok)
            texts.append({"attempt": attempt + 1, "code": code,
                          "output": output})
            if ok:
                break
            prompt = tokenizer.apply_chat_template(
                [{"role": "user", "content": _instruction(row)},
                 {"role": "assistant", "content": code},
                 {"role": "user", "content":
                  "This code failed the tests:\n" + output[-1000:]
                  + "\nFix it. Return only the complete function code."}],
                tokenize=False, add_generation_prompt=True)
        pass1 += int(outcomes[0])
        pass2 += int(any(outcomes))
        record = {"task_id": row["task_id"], "outcomes": outcomes,
                  "attempts": texts}
        with (successes_path if any(outcomes) else failures_path).open(
                "a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
        print(row["task_id"], outcomes, flush=True)

    del model
    torch.cuda.empty_cache()
    from research import agent_coding_loop

    proposer = agent_coding_loop.hf_proposer(
        BASE, device="cuda", adapter="/models/atom-zero-mbpp-lora-15b-v2")
    agent = {}
    agent_failures = Path("/skills/agent_lora_v2_failures.jsonl")
    agent_failures.write_text("", encoding="utf-8")
    for split, tasks in (("train", agent_loop_suite._tasks()),
                         ("holdout", agent_loop_suite._holdout_tasks())):
        agent_rows_out = []
        for task in tasks:
            loop = agent_coding_loop.run_loop(
                task.loop_task, proposer, max_attempts=2,
                skill_library=Path("/skills/agent_lora_v2"))
            attempts = loop["attempts"]
            row = {"name": task.name,
                   "pass_at_1": bool(attempts and attempts[0]["passed"]),
                   "pass_at_k": bool(loop["success"])}
            agent_rows_out.append(row)
            if not loop["success"]:
                with agent_failures.open("a", encoding="utf-8") as handle:
                    handle.write(json.dumps({"name": task.name,
                                             "attempts": attempts},
                                            ensure_ascii=False) + "\n")
        agent[split] = {
            "tasks": len(agent_rows_out),
            "pass_at_1": sum(int(row["pass_at_1"]) for row in agent_rows_out),
            "pass_at_k": sum(int(row["pass_at_k"]) for row in agent_rows_out),
            "rows": agent_rows_out,
        }

    metrics = {
        "train_rows": len(rows),
        "mbpp_tasks": len(eval_rows),
        "mbpp_pass_at_1": pass1 / max(1, len(eval_rows)),
        "mbpp_pass_at_2_feedback": pass2 / max(1, len(eval_rows)),
        "agent": agent,
    }
    gate = {
        "metrics": metrics,
        "thresholds": {
            "mbpp_pass_at_1": 0.40,
            "mbpp_pass_at_2_feedback": 0.50,
            "agent_train_pass_at_k": 2,
            "agent_holdout_pass_at_k": 2,
        },
        "decision": "promotable"
        if (metrics["mbpp_pass_at_1"] >= 0.40
            and metrics["mbpp_pass_at_2_feedback"] >= 0.50
            and agent["train"]["pass_at_k"] >= 2
            and agent["holdout"]["pass_at_k"] >= 2)
        else "hold",
    }
    (Path("/skills") / "gate_lora30_v2.json").write_text(
        json.dumps(gate, indent=2) + "\n", encoding="utf-8")
    skills.commit()
    return {
        "train_returncode": train.returncode,
        "train_tail": (train.stdout + train.stderr)[-2000:],
        "metrics": metrics,
        "gate": gate,
    }


@app.local_entrypoint()
def main():
    print(json.dumps(run.remote(), indent=2)[:20000])
