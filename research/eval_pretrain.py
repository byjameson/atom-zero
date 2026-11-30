"""Held-out loss/bpb for from-scratch pretrain checkpoints.

Uses the same last-64-chunk validation split as ``train_dense_lm.py`` so a
150M and a 300M checkpoint can be compared on identical windows.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import torch

from atomzero.transformer import TransformerLM
from research.adapter_runtime import evaluate_bpb, load_tokenizer

ROOT = Path(__file__).resolve().parents[1]


def load_model(path: Path):
    checkpoint = torch.load(path / "model.pt", map_location="cpu",
                            weights_only=False)
    config = checkpoint["config"]
    model = TransformerLM(config["vocab"], config["dim"], config["layers"],
                          config["heads"], config["ff"],
                          max_seq=config.get("max_seq", 512))
    model.load_state_dict(checkpoint["state"])
    return model, config, checkpoint


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", action="append", required=True)
    parser.add_argument("--corpus", default="data/scratch_corpus_v3/tokens.bin")
    parser.add_argument("--tokenizer", default="data/chat_en_bpe8k.json")
    parser.add_argument("--seq", type=int, default=512)
    parser.add_argument("--windows", type=int, default=64)
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--out", default="")
    args = parser.parse_args()

    data = np.memmap(ROOT / args.corpus, dtype=np.uint16, mode="r")
    starts = np.arange(0, len(data) - args.seq - 1, args.seq + 1)
    if len(starts) <= args.windows + 8:
        raise SystemExit("corpus has too few chunks")
    val_starts = starts[-args.windows:]
    tok = load_tokenizer(ROOT / args.tokenizer)
    device = torch.device(args.device if torch.cuda.is_available() else "cpu")

    report = []
    for name in args.checkpoint:
        path = ROOT / name
        model, config, checkpoint = load_model(path)
        model.to(device)
        model.eval()
        batches = []
        for start in val_starts:
            ids = np.asarray(data[start:start + args.seq + 1], dtype=np.int64)
            x = torch.from_numpy(ids[:-1]).unsqueeze(0).to(device)
            y = torch.from_numpy(ids[1:]).unsqueeze(0).to(device)
            batches.append((x, y))
        metrics = evaluate_bpb(model, tok, batches)
        params = sum(p.numel() for p in model.parameters())
        row = {
            "checkpoint": name,
            "params": params,
            "config": config,
            "step": checkpoint.get("step"),
            "seen": checkpoint.get("seen"),
            "windows": len(batches),
            "seq": args.seq,
            **metrics,
        }
        report.append(row)
        print(json.dumps(row, indent=2, sort_keys=True))
        del model
        if device.type == "cuda":
            torch.cuda.empty_cache()

    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n",
                       encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
