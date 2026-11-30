"""Run a real self-edit pilot on the 150M base.

Flow: seed prompts -> model-generated rows -> filter -> 3 candidate datasets
with different lr/target -> full fine-tune each -> score on a held-out mini set
-> report the best. Full product gates are run on the winner separately.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import torch

from research import product_suite
from research.self_edit_loop import propose_edits
from research.self_feed import SelfFeedFilter

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="checkpoints/atom-zero-150m-grounding-v2")
    parser.add_argument("--seeds", default="data/self_edit_seeds_v1.jsonl")
    parser.add_argument("--out", default="checkpoints/self-edit-pilot")
    parser.add_argument("--steps", type=int, default=100)
    parser.add_argument("--candidates", type=int, default=3)
    args = parser.parse_args()

    seeds = [json.loads(line)["user"]
             for line in (ROOT / args.seeds).open(encoding="utf-8")
             if line.strip()]
    tokenizer = product_suite._checkpoint_tokenizer(args.base)
    model, tok = product_suite._load_checkpoint(
        args.base, device="cuda", tokenizer=tokenizer)

    def generate(prompt: str) -> str:
        chat = f"<|user|> {prompt} <|assistant|>"
        return product_suite.generate(model, tok, chat, 64).strip()

    edits = propose_edits(seeds, generate, candidates=args.candidates,
                          row_filter=SelfFeedFilter(min_words=4))
    del model
    torch.cuda.empty_cache()

    out_root = ROOT / args.out
    out_root.mkdir(parents=True, exist_ok=True)
    results = []
    for edit in edits:
        if not edit.rows:
            continue
        split = max(1, int(len(edit.rows) * 0.75))
        train_rows = edit.rows[:split]
        eval_rows = edit.rows[split:] or edit.rows[:1]
        data_dir = out_root / edit.name
        data_dir.mkdir(parents=True, exist_ok=True)
        train_path = data_dir / "train.jsonl"
        eval_path = data_dir / "eval.jsonl"
        for path, rows in ((train_path, train_rows), (eval_path, eval_rows)):
            with path.open("w", encoding="utf-8", newline="\n") as handle:
                for row in rows:
                    handle.write(json.dumps(row, ensure_ascii=False) + "\n")
        result_path = data_dir / "result.json"
        cmd = [
            sys.executable, str(ROOT / "research/finetune_copy_control.py"),
            "--base", str(ROOT / args.base),
            "--train", str(train_path), "--eval", str(eval_path),
            "--out", str(data_dir / "candidate"),
            "--steps", str(args.steps), "--lr", str(edit.lr),
            "--batch-size", "8", "--max-seq", "256",
            "--content-weight", "2.0",
            "--result", str(result_path),
            "--comparison", str(data_dir / "compare.json"),
        ]
        proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        if proc.returncode != 0 or not result_path.exists():
            results.append({"name": edit.name, "rows": len(edit.rows),
                            "error": proc.stderr[-300:]})
            continue
        result = json.loads(result_path.read_text(encoding="utf-8"))
        control = result.get("control_metrics", {})
        score = float(control.get("exact_match_rate", 0.0)) - 0.1 * float(
            control.get("loss", 10.0))
        results.append({
            "name": edit.name,
            "rows": len(edit.rows),
            "lr": edit.lr,
            "target": edit.target,
            "epochs": edit.epochs,
            "exact_match": control.get("exact_match_rate"),
            "loss": control.get("loss"),
            "score": round(score, 6),
        })

    if not results:
        report = {"base": args.base, "seeds": len(seeds),
                  "candidates": args.candidates, "results": [],
                  "best": None,
                  "error": "no candidate rows survived filtering"}
        (out_root / "report.json").write_text(
            json.dumps(report, indent=2, sort_keys=True) + "\n",
            encoding="utf-8")
        print(json.dumps(report, indent=2))
        return 1
    best = max(results, key=lambda item: item.get("score", -1e9))
    report = {"base": args.base, "seeds": len(seeds),
              "candidates": args.candidates, "results": results,
              "best": best}
    (out_root / "report.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n",
        encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
