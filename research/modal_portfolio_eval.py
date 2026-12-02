"""Portfolio eval: base + LoRA specialists, execution-verified selection.

For each task every candidate is generated greedily and executed. The
portfolio passes if any candidate passes, so the verifier (the tests) picks
the first working specialist. This measures whether keeping specialists
beats forcing one adapter to be good at everything.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import modal

app = modal.App("atom-zero-portfolio")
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
CANDIDATES = [
    ("base", ""),
    ("lora_v1", "/models/atom-zero-mbpp-lora-15b"),
    ("lora_v2", "/models/atom-zero-mbpp-lora-15b-v2"),
    ("distill_v3", "/models/atom-zero-distill-v3"),
    ("distill_v4_pilot", "/models/atom-zero-selfdistill-v4"),
    ("distill_v4_full", "/models/atom-zero-selfdistill-v4-374"),
]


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
        return result.returncode == 0, (result.stdout + result.stderr)[-800:]
    except subprocess.TimeoutExpired:
        return False, "timeout"


@app.function(image=image, gpu="T4", timeout=7200,
              volumes={"/models": models, "/skills": skills})
def run(start: int = 30) -> dict:
    import torch
    from datasets import load_dataset
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer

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

    rows = list(load_dataset("google-research-datasets/mbpp", "full")["validation"])[start:start + 30]
    fresh_tasks = agent_loop_suite._fresh_tasks()
    mbpp = {row["task_id"]: {} for row in rows}
    fresh = {task.name: {} for task in fresh_tasks}
    workdir = Path(tempfile.mkdtemp(prefix="portfolio-"))

    # Reuse earlier 4m/5m reports for this split. Only missing candidates are
    # evaluated, so adding the full v4 adapter costs one model instead of six.
    done = set()
    for fname in (f"portfolio_eval_4m_{start}_{start + 30}.json",
                  f"portfolio_eval_5m_{start}_{start + 30}.json",
                  f"portfolio_eval_6m_{start}_{start + 30}.json"):
        path = Path("/skills") / fname
        if not path.is_file():
            continue
        try:
            old = json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:
            print("reuse failed", fname, exc, flush=True)
            continue
        old_m = old.get("mbpp_clean30", {}).get("tasks", {})
        old_f = old.get("agent_fresh", {}).get("tasks", {})
        for label, _ in CANDIDATES:
            m_ok = all(
                "passed" in old_m.get(str(row["task_id"]), {}).get(label, {})
                for row in rows)
            f_ok = all(
                "passed" in old_f.get(task.name, {}).get(label, {})
                for task in fresh_tasks)
            if not (m_ok and f_ok):
                continue
            for row in rows:
                mbpp[row["task_id"]][label] = \
                    old_m[str(row["task_id"])][label]
            for task in fresh_tasks:
                fresh[task.name][label] = old_f[task.name][label]
            done.add(label)
        print("reused", fname, sorted(done), flush=True)

    for label, adapter in CANDIDATES:
        if label in done:
            print("skip reused", label, flush=True)
            continue
        if adapter and not Path(adapter).exists():
            for row in rows:
                mbpp[row["task_id"]][label] = {"status": "missing_adapter"}
            for task in fresh_tasks:
                fresh[task.name][label] = {"status": "missing_adapter"}
            continue
        tokenizer = AutoTokenizer.from_pretrained(BASE, trust_remote_code=True)
        model = AutoModelForCausalLM.from_pretrained(
            BASE, torch_dtype=torch.float16, device_map="cuda",
            trust_remote_code=True)
        if adapter:
            model = PeftModel.from_pretrained(model, adapter)
        model.eval()

        def generate(prompt: str, max_new: int = 256) -> str:
            inputs = tokenizer(prompt, return_tensors="pt").to("cuda")
            with torch.inference_mode():
                output = model.generate(
                    **inputs, max_new_tokens=max_new, do_sample=False,
                    pad_token_id=tokenizer.eos_token_id)
            return tokenizer.decode(
                output[0][inputs["input_ids"].shape[1]:],
                skip_special_tokens=True)

        for row in rows:
            prompt = tokenizer.apply_chat_template(
                [{"role": "user", "content": _instruction(row)}],
                tokenize=False, add_generation_prompt=True)
            code = _extract_code(generate(prompt))
            ok, output = _run_one(code, row, workdir)
            mbpp[row["task_id"]][label] = {
                "passed": ok, "code": code, "output": output}
            print("mbpp", label, row["task_id"], ok, flush=True)

        def proposer(task, current, last_error):
            instruction = (
                "Fix this Python file so the tests pass. Return only the "
                "complete fixed file in one Python code block.\n\n"
                f"File: {task.target_file}\n{current}\n\n"
                f"Test failure:\n{last_error or 'none'}")
            prompt = tokenizer.apply_chat_template(
                [{"role": "user", "content": instruction}],
                tokenize=False, add_generation_prompt=True)
            return _extract_code(generate(prompt))

        for task in fresh_tasks:
            loop = agent_coding_loop.run_loop(
                task.loop_task, proposer, max_attempts=1,
                skill_library=Path(f"/skills/portfolio_{label}"))
            attempts = loop["attempts"]
            passed = bool(attempts and attempts[0]["passed"])
            fresh[task.name][label] = {
                "passed": passed,
                "proposal": attempts[0]["proposal"] if attempts else "",
            }
            print("fresh", label, task.name, passed, flush=True)

        del model
        torch.cuda.empty_cache()

    def summarize(table, labels):
        result = {"tasks": len(table), "by_model": {}, "portfolio": 0,
                  "winners": {}}
        for label in labels:
            result["by_model"][label] = sum(
                int(bool(cell.get(label, {}).get("passed")))
                for cell in table.values())
        for name, cell in table.items():
            passed = [label for label in labels
                      if cell.get(label, {}).get("passed")]
            if passed:
                result["portfolio"] += 1
                result["winners"][name] = passed[0]
        return result

    labels = [label for label, _ in CANDIDATES]
    report = {
        "split": f"validation[{start}:{start + 30}]",
        "mbpp_clean30": {"summary": summarize(mbpp, labels), "tasks": mbpp},
        "agent_fresh": {"summary": summarize(fresh, labels), "tasks": fresh},
    }
    (Path("/skills") / f"portfolio_eval_6m_{start}_{start + 30}.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8")
    skills.commit()
    return {key: report[key]["summary"] for key in
            ("mbpp_clean30", "agent_fresh")}


@app.local_entrypoint()
def main(start: int = 30):
    print(json.dumps(run.remote(start), indent=2)[:20000])
