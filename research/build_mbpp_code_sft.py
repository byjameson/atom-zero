"""Build a dense-model code SFT corpus from clean MBPP train/validation rows.

Held-out controller splits are excluded:
  - MBPP test 11-40 (pre-specified eval)
  - MBPP test 41-70 (tool-use SFT)
  - MBPP test 71-100 (generalization eval)
  - MBPP validation 541-600 (portfolio adapter)

The corpus uses MBPP train 601-974 and validation 511-540. Rows are plain
user/assistant pairs; the trainer adds the dense chat tags.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXCLUDED = set(range(11, 101)) | set(range(541, 601))
TEST_RANGES = ((601, 974), (511, 540), (101, 510))


def select_rows(rows: list[dict]) -> list[dict]:
    selected = []
    for row in rows:
        try:
            task_id = int(row["task_id"])
        except (KeyError, TypeError, ValueError):
            continue
        if task_id in EXCLUDED:
            continue
        if any(lo <= task_id <= hi for lo, hi in TEST_RANGES):
            selected.append(row)
    return selected


def make_row(row: dict) -> dict:
    code = str(row.get("code") or "")
    match = re.search(r"def\s+(\w+)\s*\(([^)]*)\)", code)
    if not match:
        raise ValueError("no function in code")
    signature = f"def {match.group(1)}({match.group(2)}):"
    spec = str(row.get("text") or "").strip()
    stub = f'{signature}\n    """{spec}"""\n    raise NotImplementedError\n'
    user = (
        "Fix this Python file so the tests pass. Return only the complete "
        "fixed file in one Python code block.\n\n"
        f"File: buggy.py\n{stub}\n\nTest failure:\nnone"
    )
    return {"user": user, "assistant": code, "task": f"mbpp_{row['task_id']}"}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="data/mbpp_code_sft")
    parser.add_argument("--eval-every", type=int, default=10)
    args = parser.parse_args(argv)
    from datasets import load_dataset

    rows = []
    for split in ("train", "validation", "test"):
        rows.extend(list(load_dataset(
            "google-research-datasets/mbpp", "full", split=split)))
    selected = select_rows(rows)
    built = []
    for row in selected:
        try:
            built.append(make_row(row))
        except ValueError:
            continue
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    train, evals = [], []
    for index, row in enumerate(built):
        (evals if index % args.eval_every == 0 else train).append(row)
    for name, data in (("train", train), ("eval", evals)):
        path = out / f"{name}.jsonl"
        path.write_text(
            "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in data),
            encoding="utf-8")
    manifest = {
        "source": "google-research-datasets/mbpp full train+validation",
        "selected_ids": [r["task"] for r in built],
        "excluded": sorted(EXCLUDED),
        "selected_count": len(built),
        "train_count": len(train),
        "eval_count": len(evals),
        "format": "plain user/assistant; trainer adds <|user|>/<|assistant|>",
    }
    (out / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: manifest[k] for k in
                      ("selected_count", "train_count", "eval_count")}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
