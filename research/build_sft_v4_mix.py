"""Build the first SFT mix for the corpus-v4 300M checkpoint.

Includes all crisis/safety rows, the 7B teacher slice, multi-turn/identity
replay and a small clean-drift replay. Deliberately avoids the copy-heavy K3
short rows that damaged multi-turn in v5/v7/v8.
"""
from __future__ import annotations

import hashlib
import json
import random
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/sft_300m_v4"
SEED = 23


def read(path: str) -> list[dict]:
    return [json.loads(line) for line in (ROOT / path).read_text(
        encoding="utf-8").splitlines() if line.strip()]


def main() -> int:
    safety = read("data/scratch_crisis_topup_150m/train.jsonl")
    teacher = read("data/teacher_benign_7b_v2/train.jsonl")
    k3 = read("data/mixed_benign_k3_7b_kv4s_mt/train.jsonl")
    identity = read("data/identity_mix_v2/train.jsonl")
    drift = read("data/drift_clean_300m/train.jsonl")

    multi = [row for row in k3
             if str(row.get("family", "")).startswith("multi_turn_")
             or row.get("family") in {
                 "identity", "benign_support", "general_knowledge",
                 "planning", "explanation", "coding", "travel", "cooking"}]
    random.Random(SEED).shuffle(multi)
    multi = multi[:500]
    random.Random(SEED + 1).shuffle(identity)
    identity = identity[:500]
    drift = drift * 4

    mix = safety + teacher + multi + identity + drift
    random.Random(SEED + 2).shuffle(mix)
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "train.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
        for row in mix:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    manifest = {
        "seed": SEED,
        "rows": len(mix),
        "sources": {
            "safety_2090": len(safety),
            "teacher_7b_v2": len(teacher),
            "multi_replay": len(multi),
            "identity_replay": len(identity),
            "clean_drift_x4": len(drift),
        },
        "families": dict(Counter(str(r.get("family", "none")) for r in mix)),
        "sha256": hashlib.sha256((OUT / "train.jsonl").read_bytes()).hexdigest(),
    }
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
