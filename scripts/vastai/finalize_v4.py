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
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_RUN = ROOT / "dist/vastai/runs/atom-zero-300m-v4/atom-zero-300m-v4"
BASELINE = {"loss": 1.0929310703650117, "bpb": 0.9951937900233353}
COMMON_BASELINE = {"loss": 3.078171983361244, "bpb": 1.2315144776366491}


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
        default="data/chat_en_bpe8k.json")
    parser.add_argument("--eval-out", default="research/results/eval_v4_final.json")
    parser.add_argument("--common-corpus",
                        default="data/eval_common/wikitext103_val.bin")
    parser.add_argument("--common-out",
                        default="research/results/eval_v4_common.json")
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
    tokenizer = Path(args.tokenizer)
    if not tokenizer.is_absolute():
        tokenizer = ROOT / tokenizer
    if not tokenizer.is_file():
        raise SystemExit(f"tokenizer missing: {tokenizer}")
    if not (out / "chat_en_bpe8k.json").exists():
        shutil.copy2(tokenizer, out / "chat_en_bpe8k.json")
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

    common_corpus = Path(args.common_corpus)
    if not common_corpus.is_absolute():
        common_corpus = ROOT / common_corpus
    if common_corpus.is_file():
        common_out = Path(args.common_out)
        if not common_out.is_absolute():
            common_out = ROOT / common_out
        subprocess.run([
            sys.executable, str(ROOT / "research/eval_pretrain.py"),
            "--checkpoint", str(out),
            "--corpus", str(common_corpus),
            "--tokenizer", args.tokenizer,
            "--windows", "64",
            "--device", "cuda",
            "--out", str(common_out),
        ], check=True, cwd=ROOT)
        common_result = json.loads(common_out.read_text(encoding="utf-8"))[0]
        verdict["common"] = compare(COMMON_BASELINE, common_result)
    else:
        verdict["common"] = {"skipped": f"missing {common_corpus}"}

    print(json.dumps(verdict, indent=2))
    return 0 if verdict["better_than_baseline"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
