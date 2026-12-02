"""LoRA fine-tune the 1.5B bridge on MBPP and run the feedback loop."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import modal

app = modal.App("atom-zero-mbpp-lora-15b")
image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("git")
    .pip_install("torch", "transformers", "accelerate", "datasets",
                 "sentencepiece", "huggingface_hub", "peft", "pytest")
)
volume = modal.Volume.from_name("atom-zero-models", create_if_missing=True)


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


@app.function(image=image, gpu="T4", timeout=7200,
              volumes={"/models": volume})
def run() -> dict:
    import torch
    from datasets import load_dataset
    from transformers import AutoModelForCausalLM, AutoTokenizer

    work = Path("/root/work")
    work.mkdir(parents=True, exist_ok=True)
    os.chdir(work)
    subprocess.run(
        ["git", "clone", "--depth", "1",
         "https://github.com/byjameson/atom-zero.git", "atom-zero"],
        check=True)
    repo = work / "atom-zero"

    data = load_dataset("google-research-datasets/mbpp", "full")
    eval_rows = list(data["test"])[:12]
    train_rows = list(data["train"]) + list(data["test"])[12:]
    rows = [{"user": _instruction(row), "assistant": row["code"]}
            for row in train_rows]
    data_path = repo / "data/mbpp_sft/train.jsonl"
    data_path.parent.mkdir(parents=True, exist_ok=True)
    data_path.write_text(
        "".join(json.dumps(item, ensure_ascii=False) + "\n" for item in rows),
        encoding="utf-8")

    train = subprocess.run(
        [sys.executable, "research/train_sft_lora.py",
         "--base", "byjameson/atom-zero-1.5b",
         "--data", str(data_path),
         "--out", str(work / "mbpp-lora"),
         "--steps", "300", "--seq", "384", "--batch", "1",
         "--grad-accum", "4", "--lr", "1e-4",
         "--merge-out", str(work / "mbpp-1.5b")],
        cwd=repo, capture_output=True, text=True,
        env={**os.environ, "PYTHONPATH": "src:."})

    import shutil
    shutil.copytree(work / "mbpp-lora" / "adapter",
                    "/models/atom-zero-mbpp-lora-15b", dirs_exist_ok=True)
    volume.commit()

    model_name = str(work / "mbpp-1.5b")
    tokenizer = AutoTokenizer.from_pretrained(model_name, trust_remote_code=True)
    model = AutoModelForCausalLM.from_pretrained(
        model_name, torch_dtype=torch.float16, device_map="cuda",
        trust_remote_code=True)
    model.eval()

    workdir = Path(tempfile.mkdtemp(prefix="mbpplora15-"))
    pass1 = pass2 = 0
    results = []
    for row in eval_rows:
        outcomes = []
        texts = []
        prompt = tokenizer.apply_chat_template(
            [{"role": "user", "content": _instruction(row)}],
            tokenize=False, add_generation_prompt=True)
        for attempt in range(2):
            inputs = tokenizer(prompt, return_tensors="pt").to("cuda")
            with torch.inference_mode():
                out = model.generate(
                    **inputs, max_new_tokens=256, do_sample=False,
                    pad_token_id=tokenizer.eos_token_id)
            text = tokenizer.decode(
                out[0][inputs["input_ids"].shape[1]:],
                skip_special_tokens=True)
            code = _extract_code(text)
            ok, output = _run_one(code, row, workdir)
            outcomes.append(ok)
            texts.append({"attempt": attempt + 1, "raw": text[:1000],
                          "code": code[:1000], "output": output[:600]})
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
        results.append({"task_id": row["task_id"], "outcomes": outcomes,
                        "attempts": texts})
        print(row["task_id"], outcomes, flush=True)

    del model
    torch.cuda.empty_cache()
    sys.path.insert(0, str(repo / "src"))
    sys.path.insert(0, str(repo))
    from research import agent_coding_loop, agent_loop_suite

    proposer = agent_coding_loop.hf_proposer(model_name, device="cuda")
    agent = {}
    for split, tasks in (("train", agent_loop_suite._tasks()),
                         ("holdout", agent_loop_suite._holdout_tasks())):
        agent_rows = []
        for task in tasks:
            loop = agent_coding_loop.run_loop(
                task.loop_task, proposer, max_attempts=2)
            attempts = loop["attempts"]
            agent_rows.append({
                "name": task.name,
                "pass_at_1": bool(attempts and attempts[0]["passed"]),
                "pass_at_k": bool(loop["success"]),
            })
        agent[split] = {
            "tasks": len(agent_rows),
            "pass_at_1": sum(int(row["pass_at_1"]) for row in agent_rows),
            "pass_at_k": sum(int(row["pass_at_k"]) for row in agent_rows),
            "rows": agent_rows,
        }

    return {
        "train_returncode": train.returncode,
        "train_tail": (train.stdout + train.stderr)[-2500:],
        "train_rows": len(rows),
        "eval_rows": len(eval_rows),
        "pass_at_1": pass1 / max(1, len(eval_rows)),
        "pass_at_2_feedback": pass2 / max(1, len(eval_rows)),
        "passes": [pass1, pass2],
        "results": results,
        "agent": agent,
    }


@app.local_entrypoint()
def main():
    print(json.dumps(run.remote(), indent=2)[:20000])
