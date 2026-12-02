"""Evaluate base 1.5B vs LoRA adapters on a never-trained-on agent suite."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import modal

app = modal.App("atom-zero-fresh-eval")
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
]


@app.function(image=image, gpu="T4", timeout=3600,
              volumes={"/models": models, "/skills": skills})
def run() -> dict:
    import torch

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

    report = {}
    for label, adapter in CANDIDATES:
        if adapter and not Path(adapter).exists():
            report[label] = {"status": "missing_adapter"}
            continue
        proposer = agent_coding_loop.hf_proposer(
            BASE, device="cuda", adapter=adapter)
        rows = []
        for task in agent_loop_suite._fresh_tasks():
            loop = agent_coding_loop.run_loop(
                task.loop_task, proposer, max_attempts=2,
                skill_library=Path(f"/skills/fresh_{label}"))
            attempts = loop["attempts"]
            row = {
                "name": task.name,
                "pass_at_1": bool(attempts and attempts[0]["passed"]),
                "pass_at_k": bool(loop["success"]),
                "attempts": len(attempts),
                "proposals": [attempt["proposal"]
                              for attempt in attempts],
            }
            rows.append(row)
            print(label, task.name, row["pass_at_1"], row["pass_at_k"],
                  flush=True)
        report[label] = {
            "tasks": len(rows),
            "pass_at_1": sum(int(row["pass_at_1"]) for row in rows),
            "pass_at_k": sum(int(row["pass_at_k"]) for row in rows),
            "rows": rows,
        }
        del proposer
        torch.cuda.empty_cache()

    (Path("/skills") / "fresh_eval.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8")
    skills.commit()
    return report


@app.local_entrypoint()
def main():
    print(json.dumps(run.remote(), indent=2)[:20000])
