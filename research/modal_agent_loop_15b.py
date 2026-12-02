"""Run the coding agent loop with the 1.5B bridge on a Modal T4."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import modal

app = modal.App("atom-zero-agent-15b")
image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("git")
    .pip_install("torch", "transformers", "accelerate", "pytest",
                 "sentencepiece", "huggingface_hub")
)


@app.function(image=image, gpu="T4", timeout=3600)
def run() -> dict:
    work = Path("/root/work")
    work.mkdir(parents=True, exist_ok=True)
    os.chdir(work)
    subprocess.run(
        ["git", "clone", "--depth", "1",
         "https://github.com/byjameson/atom-zero.git", "atom-zero"],
        check=True)
    repo = work / "atom-zero"
    sys.path.insert(0, str(repo / "src"))
    sys.path.insert(0, str(repo))

    from research import agent_coding_loop, agent_loop_suite

    proposer = agent_coding_loop.hf_proposer(
        "byjameson/atom-zero-1.5b", device="cuda", max_new=256)
    summary = {}
    for split, tasks in (("train", agent_loop_suite._tasks()),
                         ("holdout", agent_loop_suite._holdout_tasks())):
        rows = []
        for task in tasks:
            result = agent_coding_loop.run_loop(
                task.loop_task, proposer, max_attempts=2)
            attempts = result["attempts"]
            rows.append({
                "name": task.name,
                "success": result["success"],
                "attempts": len(attempts),
                "pass_at_1": bool(attempts and attempts[0]["passed"]),
                "pass_at_k": bool(result["success"]),
                "first_failed": (attempts[0]["tests_failed"]
                                 if attempts else None),
                "last_proposal": (attempts[-1].get("proposal", "")[:800]
                                  if attempts else ""),
            })
            print(split, task.name, rows[-1]["pass_at_1"],
                  rows[-1]["pass_at_k"], flush=True)
        summary[split] = {
            "tasks": len(rows),
            "pass_at_1": sum(int(row["pass_at_1"]) for row in rows),
            "pass_at_k": sum(int(row["pass_at_k"]) for row in rows),
            "rows": rows,
        }
    return summary


@app.local_entrypoint()
def main():
    print(json.dumps(run.remote(), indent=2)[:20000])
