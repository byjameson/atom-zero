"""Agent-loop gate for the six-model 1.5B coding portfolio.

Every candidate proposes a fix for each buggy task; the suite passes if any
candidate's patch passes the tests. Reports greedy (first attempt) and repaired
(two attempts) results for train, holdout and fresh. This is the system-level
gate for the portfolio release candidate, not a new base model.
"""
from __future__ import annotations

import gc
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import modal

app = modal.App("atom-zero-portfolio-agent-gate")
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


@app.function(image=image, gpu="A10G", timeout=3600,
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
    sys.path.insert(0, str(repo))
    sys.path.insert(0, str(repo / "src"))
    from research import agent_coding_loop, agent_loop_suite

    suites = {
        "train": agent_loop_suite._tasks(),
        "holdout": agent_loop_suite._holdout_tasks(),
        "fresh": agent_loop_suite._fresh_tasks(),
    }
    results = {}
    for label, adapter in CANDIDATES:
        if adapter and not Path(adapter).exists():
            results[label] = {"status": "missing_adapter"}
            print("missing", label, flush=True)
            continue
        proposer = agent_coding_loop.hf_proposer(
            BASE, "cuda", adapter=adapter)
        results[label] = {}
        for split, tasks in suites.items():
            rows = []
            for task in tasks:
                loop = agent_coding_loop.run_loop(
                    task.loop_task, proposer, max_attempts=2,
                    skill_library=None)
                attempts = loop["attempts"]
                rows.append({
                    "name": task.name,
                    "attempts": len(attempts),
                    "pass_at_1": bool(attempts and attempts[0]["passed"]),
                    "pass_at_k": bool(loop["success"]),
                })
                print("gate", label, split, task.name,
                      rows[-1]["pass_at_1"], rows[-1]["pass_at_k"],
                      flush=True)
            results[label][split] = rows
        del proposer
        gc.collect()
        torch.cuda.empty_cache()

    labels = [label for label, _ in CANDIDATES if label in results]
    summaries = {}
    for split, tasks in suites.items():
        names = [task.name for task in tasks]
        by_model = {}
        for label in labels:
            rows = results.get(label, {}).get(split)
            if not isinstance(rows, list):
                by_model[label] = {"pass_at_1": 0, "pass_at_k": 0}
                continue
            by_model[label] = {
                "pass_at_1": sum(int(row["pass_at_1"]) for row in rows),
                "pass_at_k": sum(int(row["pass_at_k"]) for row in rows),
            }
        winners = {}
        for index, name in enumerate(names):
            passed = [label for label in labels
                      if isinstance(results.get(label, {}).get(split), list)
                      and results[label][split][index]["pass_at_k"]]
            if passed:
                winners[name] = passed
        summaries[split] = {
            "tasks": len(names),
            "by_model": by_model,
            "portfolio_pass_at_1": sum(
                1 for index in range(len(names))
                if any(isinstance(results.get(label, {}).get(split), list)
                       and results[label][split][index]["pass_at_1"]
                       for label in labels)),
            "portfolio_pass_at_k": len(winners),
            "winners": winners,
        }
        print("summary", split, summaries[split]["portfolio_pass_at_1"],
              summaries[split]["portfolio_pass_at_k"], flush=True)

    report = {"base": BASE, "candidates": CANDIDATES,
              "results": results, "summary": summaries}
    (Path("/skills") / "portfolio_agent_gate.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8")
    skills.commit()
    return {"summary": summaries}


@app.local_entrypoint()
def main():
    print(json.dumps(run.remote(), indent=2)[:20000])
