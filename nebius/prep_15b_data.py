"""Combine the code and repair corpora for the 1.5B LoRA run."""
import json
import random
from pathlib import Path

root = Path(__file__).resolve().parents[1]
rows = []
for name in ("data/code_sft_v2/train.jsonl", "data/repair_sft/train.jsonl"):
    rows.extend(json.loads(line) for line in
                (root / name).read_text(encoding="utf-8").splitlines()
                if line.strip())
random.Random(13).shuffle(rows)
out = root / "data/code_sft_15b"
out.mkdir(parents=True, exist_ok=True)
(out / "train.jsonl").write_text(
    "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
    encoding="utf-8")
print("rows", len(rows))
