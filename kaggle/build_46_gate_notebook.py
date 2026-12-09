"""Build the Kaggle 4.6 full-gate notebook (adapters dataset required)."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "atomzero_46_gate"

META = {
    "id": "gkhanava/atom-zero-46-gate",
    "title": "Atom Zero 4.6 full gate",
    "code_file": "notebook.ipynb",
    "language": "python",
    "kernel_type": "notebook",
    "is_private": True,
    "enable_gpu": True,
    "enable_internet": True,
    "dataset_sources": [
        "gkhanava/atom-zero-46-code-data",
        "gkhanava/atom-zero-46-adapters",
    ],
    "competition_sources": [],
    "kernel_sources": [],
}

MARKDOWN = """# Atom Zero 4.6 full gate

Mount the three code LoRA v3 adapters and run, per seed:

- OOD-A: MBPP 11-40
- OOD-B: MBPP 41-70 (clean = remove audited leaks 49/67)
- authored 24-task code holdout

Frozen gate: OOD-B clean >= 10/28, OOD-A >= 9/30, authored >= 12/24, for
all three seeds.
"""

SETUP = '''import os, sys, json, glob, subprocess
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U",
                "transformers", "peft", "accelerate", "datasets",
                "tokenizers", "safetensors"], check=True)
repo = "/kaggle/working/atom-zero"
if not os.path.exists(repo):
    subprocess.run(["git", "clone", "--depth", "1",
                    "https://github.com/byjameson/atom-zero.git", repo],
                   check=True)
os.chdir(repo)
adapters = sorted(glob.glob(
    "/kaggle/input/**/code_lora_v3_s*", recursive=True))
print("adapters", adapters, flush=True)
if len(adapters) != 3:
    raise RuntimeError(f"expected 3 adapters, found {len(adapters)}")
'''

EVAL = '''for adapter in adapters:
    seed = adapter.rsplit("_s", 1)[-1]
    for tag, offset, count in (("ood_a", 0, 30), ("ood_b", 30, 30)):
        out = f"/kaggle/working/{tag}_s{seed}.json"
        cmd = [sys.executable, "research/controller_eval.py",
               "--policy", "pipeline", "--base", "byjameson/atom-zero-1.5b",
               "--adapter", adapter, "--max-new", "512",
               "--mbpp-count", str(count), "--mbpp-offset", str(offset),
               "--skip-fresh", "--out", out]
        print("EVAL", tag, seed, flush=True)
        subprocess.run(cmd, check=True)
        data = json.load(open(out))
        rows = data.get("mbpp") or []
        kept = [r for r in rows
                if r.get("name") not in ("mbpp_49", "mbpp_67")]
        print(tag, seed, data.get("mbpp_passed"), "/",
              data.get("mbpp_examples"), "clean",
              sum(bool(r.get("success")) for r in kept), "/", len(kept),
              flush=True)
    out = f"/kaggle/working/authored_s{seed}.json"
    cmd = [sys.executable, "research/eval_authored_code.py",
           "--family", "code", "--split", "holdout",
           "--base", "byjameson/atom-zero-1.5b",
           "--adapter", adapter, "--out", out]
    print("EVAL authored", seed, flush=True)
    subprocess.run(cmd, check=True)
    data = json.load(open(out))
    print("authored", seed, data.get("passed"), "/",
          data.get("examples"), flush=True)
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
