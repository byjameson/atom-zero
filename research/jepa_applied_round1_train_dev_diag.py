"""Non-gating train-only / dev diagnosis for Applied Round1 saved checkpoints.

Loads trained checkpoints from the artifacts directory and evaluates them on
the deterministic train-derived dev split and a balanced train_fit sample.
The frozen eval split is never loaded here.
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from pathlib import Path

import torch

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import jepa_applied_round1_skill_fallback as fb  # noqa: E402


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", default=str(fb.DATA_DIR))
    parser.add_argument("--artifacts", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--models", default="rolece_dense,rolejepa_final,rolece_final")
    parser.add_argument("--seeds", default="0,1,2")
    parser.add_argument("--train-per-family", type=int, default=120)
    parser.add_argument("--device", default="cpu")
    args = parser.parse_args(argv)

    data_dir = Path(args.data_dir)
    artifacts = Path(args.artifacts)
    device = torch.device(args.device)
    tokenizer = fb.load_tokenizer(data_dir)
    raw_splits, source_shas = fb.load_split_data(
        data_dir, tokenizer, expected_source_shas=fb.SOURCE_SHAS_EXPECTED)
    examples = fb.load_split_examples(raw_splits, tokenizer, ("train", "dev"))
    train_examples = examples["train"]
    dev_examples = examples["dev"]
    train_fit = fb._diagnostic_fit_examples(
        train_examples, per_family=args.train_per_family)

    models = [m for m in args.models.split(",") if m]
    seeds = [int(s) for s in args.seeds.split(",") if s != ""]
    report = {
        "diagnostic": True,
        "frozen_eval": False,
        "split_version": fb.SPLIT_VERSION,
        "split_seed": fb.SPLIT_SEED,
        "source_shas": source_shas,
        "counts": {
            "dev": {fam: sum(1 for e in dev_examples if e["skill"] == fam)
                    for fam in fb.FAMILIES},
            "train_fit": {fam: sum(1 for e in train_fit if e["skill"] == fam)
                          for fam in fb.FAMILIES},
        },
        "models": {},
    }

    for model_name in models:
        entry = {"seeds": {}, "dev_exact": {}, "dev_extraction": {},
                 "train_exact": {}, "train_extraction": {}}
        for seed in seeds:
            ckpt = artifacts / f"model_{model_name}_s{seed}.pt"
            started = time.time()
            model, data = fb.load_model_checkpoint(ckpt, device)
            if data["model"] != model_name or int(data["seed"]) != seed:
                raise RuntimeError(f"checkpoint identity mismatch: {ckpt}")
            dev_rep = fb.evaluate_examples(
                model, model_name, dev_examples, tokenizer, device,
                batch_size=data["config"]["eval_batch"],
                max_new_tokens=data["config"]["max_answer_tokens"],
                collect_collapse=False)
            train_rep = fb.evaluate_examples(
                model, model_name, train_fit, tokenizer, device,
                batch_size=data["config"]["eval_batch"],
                max_new_tokens=data["config"]["max_answer_tokens"],
                collect_collapse=False)
            seed_row = {
                "checkpoint": str(ckpt),
                "seconds": round(time.time() - started, 1),
                "dev": {
                    fam: {
                        "total": dev_rep["families"][fam]["total"],
                        "exact_rate": dev_rep["families"][fam]["exact_rate"],
                        "extraction_rate": dev_rep["families"][fam]["extraction_rate"],
                        "by_template": {
                            t: {"total": v["total"], "exact_rate": v["exact_rate"]}
                            for t, v in dev_rep["families"][fam]["by_template"].items()
                        },
                    } for fam in fb.FAMILIES
                },
                "train_fit": {
                    fam: {
                        "total": train_rep["families"][fam]["total"],
                        "exact_rate": train_rep["families"][fam]["exact_rate"],
                        "extraction_rate": train_rep["families"][fam]["extraction_rate"],
                    } for fam in fb.FAMILIES
                },
            }
            entry["seeds"][str(seed)] = seed_row
            for fam in fb.FAMILIES:
                entry["dev_exact"].setdefault(fam, []).append(
                    dev_rep["families"][fam]["exact_rate"])
                entry["dev_extraction"].setdefault(fam, []).append(
                    dev_rep["families"][fam]["extraction_rate"])
                entry["train_exact"].setdefault(fam, []).append(
                    train_rep["families"][fam]["exact_rate"])
                entry["train_extraction"].setdefault(fam, []).append(
                    train_rep["families"][fam]["extraction_rate"])
            print(model_name, seed, json.dumps(seed_row["dev"]), flush=True)
        for fam in fb.FAMILIES:
            entry["dev_exact"][fam] = {
                "mean": round(statistics.mean(entry["dev_exact"][fam]), 4),
                "seeds": entry["dev_exact"][fam],
            }
            entry["dev_extraction"][fam] = {
                "mean": round(statistics.mean(entry["dev_extraction"][fam]), 4),
                "seeds": entry["dev_extraction"][fam],
            }
            entry["train_exact"][fam] = {
                "mean": round(statistics.mean(entry["train_exact"][fam]), 4),
                "seeds": entry["train_exact"][fam],
            }
            entry["train_extraction"][fam] = {
                "mean": round(statistics.mean(entry["train_extraction"][fam]), 4),
                "seeds": entry["train_extraction"][fam],
            }
        report["models"][model_name] = entry
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2, sort_keys=True),
                        encoding="utf-8")
    print("wrote", out_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
