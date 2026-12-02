"""Test-time search on clean MBPP: greedy vs sampled best-of-N with tests."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import modal

app = modal.App("atom-zero-bestofn")
image = (
    modal.Image.debian_slim(python_version="3.11")
    .pip_install("torch", "transformers", "accelerate", "datasets",
                 "sentencepiece", "huggingface_hub", "peft")
)
models = modal.Volume.from_name("atom-zero-models", create_if_missing=True)
skills = modal.Volume.from_name("atom-zero-skills", create_if_missing=True)
BASE = ("/models/atom-zero-1.5b-base"
        if Path("/models/atom-zero-1.5b-base").exists()
        else "byjameson/atom-zero-1.5b")
CANDIDATES = [
    ("base", ""),
    ("lora_v2", "/models/atom-zero-mbpp-lora-15b-v2"),
]
N_SAMPLES = 6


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
        return result.returncode == 0, (result.stdout + result.stderr)[-1000:]
    except subprocess.TimeoutExpired:
        return False, "timeout"


@app.function(image=image, gpu="T4", timeout=7200,
              volumes={"/models": models, "/skills": skills})
def run(start: int = 30) -> dict:
    import torch
    from datasets import load_dataset
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer

    rows = list(load_dataset("google-research-datasets/mbpp", "full")["validation"])[start:start + 30]
    report = {}
    for label, adapter in CANDIDATES:
        if adapter and not Path(adapter).exists():
            report[label] = {"status": "missing_adapter"}
            continue
        tokenizer = AutoTokenizer.from_pretrained(BASE, trust_remote_code=True)
        model = AutoModelForCausalLM.from_pretrained(
            BASE, torch_dtype=torch.float16, device_map="cuda",
            trust_remote_code=True)
        if adapter:
            model = PeftModel.from_pretrained(model, adapter)
        model.eval()
        workdir = Path(tempfile.mkdtemp(prefix=f"bestofn-{label}-"))
        out_dir = Path("/skills/bestofn") / label
        out_dir.mkdir(parents=True, exist_ok=True)
        details = []
        greedy_pass = sample1_pass = bestofn_pass = repair_pass = 0

        def generate(prompt: str, sample: bool) -> str:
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

        for row in rows:
            instruction = _instruction(row)
            prompt = tokenizer.apply_chat_template(
                [{"role": "user", "content": instruction}],
                tokenize=False, add_generation_prompt=True)
            record = {"task_id": row["task_id"], "samples": []}

            greedy_code = _extract_code(generate(prompt, sample=False))
            ok, output = _run_one(greedy_code, row, workdir)
            greedy_pass += int(ok)
            record["greedy"] = {"passed": ok}

            passed_index = -1
            for index in range(N_SAMPLES):
                code = _extract_code(generate(prompt, sample=True))
                ok, output = _run_one(code, row, workdir)
                record["samples"].append({"passed": ok, "code": code,
                                          "output": output})
                if ok and passed_index < 0:
                    passed_index = index
                if ok:
                    break
            if record["samples"]:
                sample1_pass += int(record["samples"][0]["passed"])
            any_pass = any(item["passed"] for item in record["samples"])
            bestofn_pass += int(any_pass)

            if not any_pass and record["samples"]:
                failed = record["samples"][0]
                repair_prompt = tokenizer.apply_chat_template(
                    [{"role": "user", "content": instruction},
                     {"role": "assistant", "content": failed["code"]},
                     {"role": "user", "content":
                      "This code failed the tests:\n"
                      + failed["output"][-800:]
                      + "\nFix it. Return only the complete function code."}],
                    tokenize=False, add_generation_prompt=True)
                repair_code = _extract_code(generate(repair_prompt, sample=True))
                ok, output = _run_one(repair_code, row, workdir)
                record["repair"] = {"passed": ok, "code": repair_code,
                                    "output": output}
                repair_pass += int(ok)
            details.append(record)
            print(label, row["task_id"], record["greedy"]["passed"],
                  any_pass, flush=True)

        report[label] = {
            "tasks": len(rows),
            "greedy_pass": greedy_pass,
            "sample1_pass": sample1_pass,
            f"bestof{N_SAMPLES}_pass": bestofn_pass,
            "repair_pass": repair_pass,
            "bestofn_plus_repair": bestofn_pass + repair_pass,
            "details": details,
        }
        (out_dir / "details.json").write_text(
            json.dumps(details, indent=2) + "\n", encoding="utf-8")
        del model
        torch.cuda.empty_cache()

    (Path("/skills") / f"bestofn_{start}_{start + 30}.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8")
    skills.commit()
    return report


@app.local_entrypoint()
def main(start: int = 30):
    print(json.dumps(run.remote(start), indent=2)[:20000])
