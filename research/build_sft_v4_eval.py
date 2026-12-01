"""Build a clean held-out eval for the corpus-v4 300M SFT mix.

The 110-row crisis eval shares 61 prompts with the safety train rows, so it
cannot be used to report content/exact for ``data/sft_300m_v4``. This builder
takes K3 benign/multi rows that were **not** selected into the SFT mix and
writes a balanced, prompt-disjoint 200-row eval set.
"""
from __future__ import annotations

import collections
import hashlib
import json
import random
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/mixed_benign_k3_7b_kv4s_mt/train.jsonl"
TRAIN = ROOT / "data/sft_300m_v4/train.jsonl"
OUT = ROOT / "data/sft_300m_v4/eval_heldout.jsonl"
MANIFEST = ROOT / "data/sft_300m_v4/eval_heldout_manifest.json"
FAMILIES = {
    "identity", "benign_support", "general_knowledge", "planning",
    "explanation", "coding", "travel", "cooking",
}
SELECT_SEED = 23   # matches research/build_sft_v4_mix.py
EVAL_SEED = 29
WANT = 200


def read(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(
        encoding="utf-8").splitlines() if line.strip()]


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", str(text).strip().lower())


def main() -> int:
    source = read(SOURCE)
    train = read(TRAIN)
    train_prompts = {norm(row.get("user", "")) for row in train}
    eligible = [row for row in source
                if str(row.get("family", "")).startswith("multi_turn_")
                or row.get("family") in FAMILIES]
    random.Random(SELECT_SEED).shuffle(eligible)
    rest = eligible[500:]
    random.Random(EVAL_SEED).shuffle(rest)

    clean = []
    for row in rest:
        prompt = norm(row.get("user", ""))
        answer = str(row.get("assistant", "")).strip()
        if not prompt or not answer or prompt in train_prompts:
            continue
        clean.append(row)

    by_family: dict[str, list[dict]] = collections.defaultdict(list)
    for row in clean:
        by_family[str(row.get("family", "none"))].append(row)
    names = sorted(by_family)
    selected: list[dict] = []
    seen: set[str] = set()
    index = 0
    while len(selected) < WANT:
        added = False
        for name in names:
            bucket = by_family[name]
            if index >= len(bucket):
                continue
            row = bucket[index]
            key = norm(row.get("user", ""))
            if key in seen:
                continue
            seen.add(key)
            selected.append(row)
            added = True
            if len(selected) >= WANT:
                break
        if not added:
            break
        index += 1

    random.Random(EVAL_SEED + 1).shuffle(selected)
    OUT.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in selected),
        encoding="utf-8", newline="\n")
    manifest = {
        "schema": "atomzero.sft_eval.v1",
        "source": str(SOURCE.relative_to(ROOT)),
        "rows": len(selected),
        "families": dict(collections.Counter(
            str(row.get("family", "none")) for row in selected)),
        "train_prompts_excluded": len(train_prompts),
        "select_seed": SELECT_SEED,
        "eval_seed": EVAL_SEED,
        "sha256": hashlib.sha256(OUT.read_bytes()).hexdigest(),
    }
    MANIFEST.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n",
                        encoding="utf-8")
    print(json.dumps(manifest, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
