"""Build and describe the Kaggle 4.6 code-v3 notebook."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "atomzero_46_code_v3"

META = {
    "id": "gkhanava/atom-zero-46-code-v3",
    "title": "Atom Zero 4.6 code LoRA v3",
    "code_file": "notebook.ipynb",
    "language": "python",
    "kernel_type": "notebook",
    "is_private": True,
    "enable_gpu": True,
    "enable_internet": True,
    "dataset_sources": ["gkhanava/atom-zero-46-code-data"],
    "competition_sources": [],
    "kernel_sources": [],
}

MARKDOWN = """# Atom Zero 4.6 code LoRA v3

Trains three rank-32 code LoRA seeds on the 20,432-row v2 corpus plus 1,885
verified mutation-repair rows from the `atom-zero-46-code-data` dataset.
Each seed is evaluated on MBPP 41-70 (OOD-B); the frozen clean gate is 10/28.
"""

SETUP = '''import os, sys, json, random, subprocess, time
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U",
                "transformers", "peft", "accelerate", "datasets",
                "tokenizers", "safetensors"], check=True)
print(subprocess.run(["nvidia-smi"], capture_output=True, text=True).stdout,
      flush=True)
repo = "/kaggle/working/atom-zero"
if not os.path.exists(repo):
    subprocess.run(["git", "clone", "--depth", "1",
                    "https://github.com/byjameson/atom-zero.git", repo],
                   check=True)
os.chdir(repo)
print(subprocess.run(["git", "log", "-1", "--oneline"],
                     capture_output=True, text=True).stdout, flush=True)
rows = []
for name in ("/kaggle/input/atom-zero-46-code-data/"
             "code_sft_v2_20k_train.jsonl",
             "/kaggle/input/atom-zero-46-code-data/"
             "repair_sft_v3_train.jsonl"):
    rows += [json.loads(line) for line in open(name, encoding="utf-8")
             if line.strip()]
random.Random(137).shuffle(rows)
path = "/kaggle/working/code_sft_v3.jsonl"
with open(path, "w", encoding="utf-8") as handle:
    for row in rows:
        handle.write(json.dumps(row, ensure_ascii=False) + "\\n")
print("rows", len(rows), flush=True)
'''

TRAIN = '''for seed in (13, 17, 23):
    out = f"/kaggle/working/code_lora_v3_s{seed}"
    cmd = [sys.executable, "research/train_sft_lora.py",
           "--base", "byjameson/atom-zero-1.5b", "--data", path,
           "--out", out, "--steps", "1200", "--seq", "512",
           "--batch", "1", "--grad-accum", "8", "--lr", "1e-4",
           "--rank", "32", "--alpha", "64", "--seed", str(seed),
           "--save-every", "200"]
    print("TRAIN", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True)
    print("DONE", seed, flush=True)
'''

EVAL = '''for seed in (13, 17, 23):
    out = f"/kaggle/working/ood_b_s{seed}.json"
    cmd = [sys.executable, "research/controller_eval.py",
           "--policy", "pipeline", "--base", "byjameson/atom-zero-1.5b",
           "--adapter", f"/kaggle/working/code_lora_v3_s{seed}",
           "--max-new", "512", "--mbpp-count", "30", "--mbpp-offset", "30",
           "--skip-fresh", "--out", out]
    print("EVAL", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True)
    data = json.load(open(out))
    rows = data.get("mbpp") or []
    kept = [r for r in rows
            if r.get("name") not in ("mbpp_49", "mbpp_67")]
    print("OOD_B", seed, data.get("mbpp_passed"), "/",
          data.get("mbpp_examples"), "clean",
          sum(bool(r.get("success")) for r in kept), "/", len(kept),
          flush=True)
'''


def cell(source: str) -> dict:
    return {"cell_type": "code", "metadata": {}, "execution_count": None,
            "outputs": [], "source": source.splitlines(True)}


def main() -> int:
    ROOT.mkdir(parents=True, exist_ok=True)
    (ROOT / "kernel-metadata.json").write_text(
        json.dumps(META, indent=2) + "\n", encoding="utf-8")
    notebook = {
        "cells": [
            {"cell_type": "markdown", "metadata": {},
             "source": MARKDOWN.splitlines(True)},
            cell(SETUP),
            cell(TRAIN),
            cell(EVAL),
        ],
        "metadata": {
            "kernelspec": {"display_name": "Python 3",
                           "language": "python", "name": "python3"},
            "language_info": {"name": "python", "version": "3.11"},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }
    (ROOT / "notebook.ipynb").write_text(
        json.dumps(notebook, indent=2) + "\n", encoding="utf-8")
    print("created", ROOT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
