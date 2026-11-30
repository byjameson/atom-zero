"""Post-train the 300M pilot: tokenizer, safety/copy top-up, held-out eval.

Run after the pretrain checkpoint is downloaded. The SFT step uses the same
2,090-row crisis/grounding mix as the 150M tier; the eval uses the same
last-64-chunk windows as pretraining so the loss is comparable.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", default="checkpoints/atom-zero-300m-pilot")
    parser.add_argument("--out", default="checkpoints/atom-zero-300m-crisis-topup")
    parser.add_argument("--tokenizer",
                        default="checkpoints/atom-zero-150m-crisis-topup-v1/chat_en_bpe8k.json")
    parser.add_argument("--train", default="data/scratch_crisis_topup_150m/train.jsonl")
    parser.add_argument("--eval", default="data/scratch_crisis_topup_150m/eval.jsonl")
    parser.add_argument("--steps", type=int, default=2090,
                        help="batch 1 steps for one epoch of the 2,090-row mix")
    parser.add_argument("--lr", type=float, default=5e-6)
    parser.add_argument("--batch-size", type=int, default=1)
    parser.add_argument("--max-seq", type=int, default=256)
    parser.add_argument("--seed", type=int, default=23)
    parser.add_argument("--freeze", choices=("none", "embeddings", "first-half"),
                        default="none")
    parser.add_argument("--cache-dir", default="data/pretok/crisis300_v1",
                        help="pretokenized cache matching --train/--max-seq")
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--gate", action="store_true")
    parser.add_argument("--skip-product", action="store_true")
    parser.add_argument("--baseline", default="checkpoints/atom-zero-150m-routed-3.5.0")
    args = parser.parse_args()

    source = ROOT / args.checkpoint
    out = ROOT / args.out
    checkpoint = torch.load(source / "model.pt", map_location="cpu",
                            weights_only=False)
    config = checkpoint["config"]
    print(json.dumps({"source": str(source), "config": config,
                      "step": checkpoint.get("step"),
                      "seen": checkpoint.get("seen")}), flush=True)

    tokenizer = ROOT / args.tokenizer
    if not tokenizer.is_file():
        raise SystemExit(f"tokenizer missing: {tokenizer}")
    if not (source / "chat_en_bpe8k.json").is_file():
        shutil.copy2(tokenizer, source / "chat_en_bpe8k.json")

    result = ROOT / f"research/results/sft300_crisis_topup.json"
    comparison = ROOT / f"research/results/sft300_crisis_topup_compare.json"
    command = [
        sys.executable, "research/finetune_copy_control.py",
        "--base", str(source), "--train", args.train, "--eval", args.eval,
        "--out", str(out), "--steps", str(args.steps), "--lr", str(args.lr),
        "--batch-size", str(args.batch_size), "--max-seq", str(args.max_seq),
        "--content-weight", "2.0", "--seed", str(args.seed),
        "--freeze", args.freeze,
        "--device", args.device, "--result", str(result),
        "--comparison", str(comparison),
    ]
    cache = ROOT / args.cache_dir if args.cache_dir else None
    if cache and (cache / "meta.json").is_file():
        command += ["--cache-dir", str(cache)]
    print("+", " ".join(command), flush=True)
    proc = subprocess.run(command, cwd=ROOT)
    if proc.returncode != 0:
        raise SystemExit(f"300M SFT failed (exit {proc.returncode})")

    eval_out = ROOT / "research/results/eval300_after_sft.json"
    subprocess.run([
        sys.executable, "research/eval_pretrain.py",
        "--checkpoint", str(source), "--checkpoint", str(out),
        "--tokenizer", str(out / "chat_en_bpe8k.json"),
        "--windows", "64", "--device", args.device, "--out", str(eval_out),
    ], cwd=ROOT, check=True)

    if args.gate:
        gate_out = ROOT / "tmp/gate_candidate/atom-zero-300m-crisis-topup"
        gate = [
            sys.executable, "research/gate_candidate.py",
            "--candidate", str(out), "--baseline", args.baseline,
            "--version", "300m-pilot", "--seed", str(args.seed),
            "--device", args.device,
            "--copy-eval", "data/eval_tmp/copy_triage20.jsonl",
            "--out-dir", str(gate_out), "--register",
            "--note", "300M pilot: 600M pretrain tokens + 2090-step safety top-up",
        ]
        if args.skip_product:
            gate.append("--skip-product")
        subprocess.run(gate, cwd=ROOT, check=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
