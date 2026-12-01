"""Strip and evaluate the downloaded corpus-v4 300M checkpoint.

Run this after ``launch_pretrain.py`` has downloaded the final weights to
``dist/vastai/runs/atom-zero-300m-v4/atom-zero-300m-v4/model.pt``.

Steps:
1. strip optimizer/scaler/RNG state and save fp16 weights,
2. evaluate held-out loss/bpb on the corpus-v4 split,
3. compare with the recorded init baseline (loss 1.09293, bpb 0.99519).

The script never trains or releases anything by itself; it only produces
``checkpoints/atom-zero-300m-v4/model.pt`` and an eval JSON for the gate.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_RUN = ROOT / "dist/vastai/runs/atom-zero-300m-v4/atom-zero-300m-v4"
BASELINE = {"loss": 1.0929310703650117, "bpb": 0.9951937900233353}


def compare(baseline: dict, candidate: dict) -> dict:
    """Return deltas and whether the candidate beat the baseline."""
    loss = float(candidate["loss"])
    bpb = float(candidate["bpb"])
    return {
        "baseline_loss": baseline["loss"],
        "candidate_loss": loss,
        "loss_delta": round(loss - baseline["loss"], 6),
        "baseline_bpb": baseline["bpb"],
        "candidate_bpb": bpb,
        "bpb_delta": round(bpb - baseline["bpb"], 6),
        "better_than_baseline": loss < baseline["loss"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", default=str(DEFAULT_RUN))
    parser.add_argument("--out", default="checkpoints/atom-zero-300m-v4")
    parser.add_argument("--corpus", default="data/scratch_corpus_v4/tokens.bin")
    parser.add_argument(
        "--tokenizer",
        default="checkpoints/atom-zero-150m-crisis-topup-v1/chat_en_bpe8k.json")
    parser.add_argument("--eval-out", default="research/results/eval_v4_final.json")
    parser.add_argument("--skip-eval", action="store_true")
    args = parser.parse_args()

    run_dir = Path(args.run_dir)
    if not run_dir.is_absolute():
        run_dir = ROOT / run_dir
    out = Path(args.out)
    if not out.is_absolute():
        out = ROOT / out
    src = run_dir / "model.pt"
    if not src.is_file():
        raise SystemExit(f"missing downloaded checkpoint: {src}")
    out.mkdir(parents=True, exist_ok=True)
    dst = out / "model.pt"

    print(json.dumps({"source": str(src), "source_bytes": src.stat().st_size,
                      "target": str(dst)}), flush=True)
    subprocess.run([sys.executable, str(ROOT / "scripts/vastai/strip_checkpoint.py"),
                    str(src), str(dst)], check=True)
    print(json.dumps({"stripped_bytes": dst.stat().st_size}), flush=True)

    if args.skip_eval:
        return 0
    eval_out = Path(args.eval_out)
    if not eval_out.is_absolute():
        eval_out = ROOT / eval_out
    subprocess.run([
        sys.executable, str(ROOT / "research/eval_pretrain.py"),
        "--checkpoint", str(out),
        "--corpus", args.corpus,
        "--tokenizer", args.tokenizer,
        "--windows", "64",
        "--device", "cuda",
        "--out", str(eval_out),
    ], check=True, cwd=ROOT)
    result = json.loads(eval_out.read_text(encoding="utf-8"))[0]
    verdict = compare(BASELINE, result)
    verdict["checkpoint"] = str(out)
    print(json.dumps(verdict, indent=2))
    return 0 if verdict["better_than_baseline"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
