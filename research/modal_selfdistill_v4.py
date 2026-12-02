"""v4 self-distillation pilot: 100 MBPP train tasks, verified self-solutions.

Generate candidates with base + v1 + v2 (best-of-3 + one repair), keep only
solutions that pass the official tests, build a replay-heavy corpus, train a
rank-8 adapter, and gate it on both clean validation splits and the fresh
agent suite. The pilot uses Modal A10G; the full 374-task run is for the
larger GPU credit.
"""
from __future__ import annotations

import gc
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import modal

app = modal.App("atom-zero-selfdistill-v4")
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
ADAPTER = "/models/atom-zero-selfdistill-v4"
CANDIDATES = [
    ("base", ""),
    ("lora_v1", "/models/atom-zero-mbpp-lora-15b"),
    ("lora_v2", "/models/atom-zero-mbpp-lora-15b-v2"),
]
PILOT = 100
SAMPLES = 3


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


def _read_json(path: Path) -> dict:
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


@app.function(image=image, gpu="A100-40GB", timeout=21600,
              volumes={"/models": models, "/skills": skills})
def run(pilot_size: int = PILOT) -> dict:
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

    data = load_dataset("google-research-datasets/mbpp", "full")
    pilot = list(data["train"])[:pilot_size]
    replay_pool = list(data["train"])[pilot_size:]
    if len(replay_pool) < 300:
        replay_pool += list(data["test"])[:300 - len(replay_pool)]
    clean = list(data["validation"])[30:60]
    second = list(data["validation"])[60:90]
    out_dir = Path("/skills/selfdistill_v4")
    out_dir.mkdir(parents=True, exist_ok=True)
    workdir = Path(tempfile.mkdtemp(prefix="v4-"))

    suffix = "" if pilot_size == PILOT else f"_{pilot_size}"
    partial_path = out_dir / f"records{suffix}.partial.json"
    records = {row["task_id"]: {"row": row, "candidates": []}
               for row in pilot}
    if partial_path.is_file():
        try:
            saved = json.loads(partial_path.read_text(encoding="utf-8"))
            for key, value in saved.items():
                task_id = int(key)
                if task_id in records:
                    records[task_id]["candidates"] = value.get("candidates", [])
            print("resumed", sum(1 for record in records.values()
                                 if record["candidates"]), flush=True)
        except Exception as exc:
            print("resume failed", exc, flush=True)

    def model_done(label: str, task_id: int) -> bool:
        return any(item.get("model") in (label, label + "_repair")
                   for item in records[task_id]["candidates"])

    generated = 0
    for label, adapter in CANDIDATES:
        pending = [row for row in pilot
                   if not model_done(label, row["task_id"])]
        if not pending:
            print("skip model", label, "complete", flush=True)
            continue
        if adapter and not Path(adapter).exists():
            print("missing", label, flush=True)
            continue
        tokenizer = AutoTokenizer.from_pretrained(BASE, trust_remote_code=True)
        model = AutoModelForCausalLM.from_pretrained(
            BASE, torch_dtype=torch.float16, device_map="cuda",
            trust_remote_code=True)
        if adapter:
            model = PeftModel.from_pretrained(model, adapter)
        model.eval()

        def generate(prompt: str, sample: bool = True) -> str:
            inputs = tokenizer(prompt, return_tensors="pt").to("cuda")
            kwargs = dict(max_new_tokens=256,
                          pad_token_id=tokenizer.eos_token_id)
            if sample:
                kwargs.update(do_sample=True, temperature=0.8, top_p=0.95)
            else:
                kwargs.update(do_sample=False)
            with torch.inference_mode():
                output = model.generate(**inputs, **kwargs)
            return tokenizer.decode(
                output[0][inputs["input_ids"].shape[1]:],
                skip_special_tokens=True)

        for row in pending:
            prompt = tokenizer.apply_chat_template(
                [{"role": "user", "content": _instruction(row)}],
                tokenize=False, add_generation_prompt=True)
            verified = ""
            first_failed = None
            for sample in range(SAMPLES):
                code = _extract_code(generate(prompt))
                ok, output = _run_one(code, row, workdir)
                item = {"model": label, "sample": sample + 1, "code": code,
                        "output": output, "passed": ok}
                records[row["task_id"]]["candidates"].append(item)
                if ok:
                    verified = code
                    break
                if first_failed is None:
                    first_failed = item
            if not verified and first_failed is not None:
                repair_prompt = tokenizer.apply_chat_template(
                    [{"role": "user", "content": _instruction(row)},
                     {"role": "assistant", "content": first_failed["code"]},
                     {"role": "user", "content":
                      "This code failed the tests:\n"
                      + first_failed["output"]
                      + "\nFix it. Return only the complete function code."}],
                    tokenize=False, add_generation_prompt=True)
                code = _extract_code(generate(repair_prompt))
                ok, output = _run_one(code, row, workdir)
                records[row["task_id"]]["candidates"].append(
                    {"model": label + "_repair", "sample": 1, "code": code,
                     "output": output, "passed": ok})
                if ok:
                    verified = code
            print("gen", label, row["task_id"], bool(verified), flush=True)
            generated += 1
            partial_path.write_text(
                json.dumps(records, ensure_ascii=False) + "\n",
                encoding="utf-8")
            if generated % 10 == 0:
                skills.commit()
        skills.commit()
        del model
        gc.collect()
        torch.cuda.empty_cache()

    # Pick a verified solution per task, preferring the base model.
    rows = []
    solved = 0
    source_counts = {"base": 0, "lora_v1": 0, "lora_v2": 0,
                     "base_repair": 0, "lora_v1_repair": 0,
                     "lora_v2_repair": 0}
    for task_id, record in records.items():
        row = record["row"]
        verified = None
        for label in ("base", "lora_v1", "lora_v2"):
            for item in record["candidates"]:
                if item["model"] == label and item["passed"]:
                    verified = item
                    source_counts[label] += 1
                    break
            if verified:
                break
        if verified is None:
            for item in record["candidates"]:
                if item["passed"]:
                    verified = item
                    source_counts[item["model"]] += 1
                    break
        if verified is None:
            continue
        solved += 1
        for _ in range(2):
            rows.append({"user": _instruction(row),
                         "assistant": verified["code"]})
        failed = next((item for item in record["candidates"]
                       if not item["passed"]), None)
        if failed:
            rows.append({"user": _repair_instruction(
                row, failed["code"], failed["output"]),
                "assistant": verified["code"]})

    # Replay-heavy: pilot ground truth + a larger pool of untouched train rows.
    for row in pilot:
        for _ in range(2):
            rows.append({"user": _instruction(row),
                         "assistant": row["code"]})
    for row in replay_pool[:300]:
        rows.append({"user": _instruction(row),
                     "assistant": row["code"]})

    data_path = repo / "data/selfdistill_v4/train.jsonl"
    data_path.parent.mkdir(parents=True, exist_ok=True)
    data_path.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
        encoding="utf-8")
    adapter_path = ADAPTER if pilot_size == PILOT else f"{ADAPTER}-{pilot_size}"
    (out_dir / f"records{suffix}.json").write_text(
        json.dumps(records, indent=2) + "\n", encoding="utf-8")
    (out_dir / f"train_rows{suffix}.jsonl").write_text(
        data_path.read_text(encoding="utf-8"), encoding="utf-8")
    skills.commit()

    train = subprocess.run(
        [sys.executable, "research/train_sft_lora.py",
         "--base", BASE, "--data", str(data_path),
         "--out", str(work / "lora-v4"),
         "--steps", "400", "--seq", "384", "--batch", "1",
         "--grad-accum", "4", "--lr", "5e-5",
         "--rank", "8", "--alpha", "16", "--warmup", "20",
         "--save-every", "400"],
        cwd=repo, capture_output=True, text=True,
        env={**os.environ, "PYTHONPATH": "src:."})
    if train.returncode != 0:
        return {"train_returncode": train.returncode,
                "train_tail": (train.stdout + train.stderr)[-4000:]}
    import shutil
    shutil.copytree(work / "lora-v4" / "adapter", adapter_path,
                    dirs_exist_ok=True)
    models.commit()

    tokenizer = AutoTokenizer.from_pretrained(BASE, trust_remote_code=True)
    model = AutoModelForCausalLM.from_pretrained(
        BASE, torch_dtype=torch.float16, device_map="cuda",
        trust_remote_code=True)
    model = PeftModel.from_pretrained(model, adapter_path)
    model.eval()

    def generate_eval(prompt: str) -> str:
        inputs = tokenizer(prompt, return_tensors="pt").to("cuda")
        with torch.inference_mode():
            output = model.generate(
                **inputs, max_new_tokens=256, do_sample=False,
                pad_token_id=tokenizer.eos_token_id)
        return tokenizer.decode(
            output[0][inputs["input_ids"].shape[1]:],
            skip_special_tokens=True)

    def eval_mbpp(rows_in: list[dict], label: str) -> dict:
        pass1 = pass2 = 0
        records_out = []
        for row in rows_in:
            outcomes = []
            prompt = tokenizer.apply_chat_template(
                [{"role": "user", "content": _instruction(row)}],
                tokenize=False, add_generation_prompt=True)
            for attempt in range(2):
                code = _extract_code(generate_eval(prompt))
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
            records_out.append({"task_id": row["task_id"],
                                "outcomes": outcomes})
            print(label, row["task_id"], outcomes, flush=True)
        return {"tasks": len(rows_in), "pass_at_1": pass1,
                "pass_at_2": pass2, "records": records_out}

    clean_result = eval_mbpp(clean, "clean")
    second_result = eval_mbpp(second, "second")

    proposer = lambda task, current, last_error: _extract_code(generate_eval(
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
                skill_library=Path(f"/skills/selfdistill_v4/agent_{split}"))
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

    def pass_set(result: dict) -> set[int]:
        return {int(row["task_id"]) for row in result["records"]
                if any(row["outcomes"])}

    portfolio_a = _read_json(Path("/skills/portfolio_eval_4m_30_60.json"))
    portfolio_b = _read_json(Path("/skills/portfolio_eval_4m_60_90.json"))

    def portfolio_set(report: dict) -> set[int]:
        return {int(task_id) for task_id, cell in
                report.get("mbpp_clean30", {}).get("tasks", {}).items()
                if any(v.get("passed") for v in cell.values())}

    unique_a = sorted(pass_set(clean_result) - portfolio_set(portfolio_a))
    unique_b = sorted(pass_set(second_result) - portfolio_set(portfolio_b))
    gate = {
        "clean30_pass_at_1": clean_result["pass_at_1"],
        "clean30_pass_at_2": clean_result["pass_at_2"],
        "second30_pass_at_1": second_result["pass_at_1"],
        "second30_pass_at_2": second_result["pass_at_2"],
        "fresh_pass_at_k": agent["fresh"]["pass_at_k"],
        "unique_clean30": unique_a,
        "unique_second30": unique_b,
        "thresholds": {"clean30_pass_at_1": 16, "clean30_pass_at_2": 18,
                       "second30_pass_at_1": 7, "fresh_pass_at_k": 4},
    }
    standalone = (clean_result["pass_at_1"] >= 16
                  and clean_result["pass_at_2"] >= 18
                  and second_result["pass_at_1"] >= 7
                  and agent["fresh"]["pass_at_k"] >= 4)
    if standalone:
        gate["decision"] = "promotable"
    elif unique_a or unique_b:
        gate["decision"] = "specialist"
    else:
        gate["decision"] = "hold"
    report = {
        "pilot_tasks": len(pilot),
        "solved_tasks": solved,
        "train_rows": len(rows),
        "source_counts": source_counts,
        "note": "v1/v2 saw MBPP train during training; base solutions are "
                "preferred, but some rows come from the specialists.",
        "clean30": clean_result,
        "second30": second_result,
        "agent": agent,
        "gate": gate,
    }
    (out_dir / f"gate_v4{suffix}.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8")
    skills.commit()
    return report


@app.local_entrypoint()
def main(pilot_size: int = PILOT):
    print(json.dumps(run.remote(pilot_size), indent=2)[:20000])
