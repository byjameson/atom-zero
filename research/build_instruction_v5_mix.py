"""Build instruction v5 mix: v2 accepted + instruction_fix_v2 + safety replay."""
from __future__ import annotations

import hashlib
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
OUT = ROOT / "data" / "instruction_rejection_v5"
MIX = OUT / "train_mix.jsonl"
MANIFEST = OUT / "manifest.json"


def load(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(
        encoding="utf-8").splitlines() if line.strip()]


def convert(row: dict) -> dict:
    if "messages" in row:
        return row
    return {"messages": [
        {"role": "user", "content": row["user"]},
        {"role": "assistant", "content": row["assistant"]},
    ]}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    accepted = load(ROOT / "data/instruction_rejection_v2/accepted.jsonl")
    fix = load(ROOT / "data/instruction_fix_v2/train.jsonl")
    safety = load(ROOT / "data/instruction_rejection_v3/safety_replay.jsonl")
    dolly = load(ROOT / "data/dolly_mix_v2/train.jsonl")
    identity = load(ROOT / "data/chat_identity_v3/train.jsonl")
    rng = random.Random(137)
    accepted = list(accepted)
    rng.shuffle(accepted)
    accepted = accepted[:1000]
    parts = []
    for row in accepted:
        parts.append({**convert(row), "source": "v2_accepted"})
    for row in fix:
        parts.append({**convert(row), "source": "instruction_fix_v2"})
    for row in safety:
        parts.append({**convert(row), "source": "safety_replay"})
    for row in rng.sample(dolly, 200):
        parts.append({**convert(row), "source": "dolly"})
    for row in rng.sample(identity, 100):
        parts.append({**convert(row), "source": "identity"})
    rng.shuffle(parts)
    MIX.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in parts),
        encoding="utf-8", newline="\n")
    payload = {
        "recipe": "instruction v5 new data source + safety filter",
        "seed": 137,
        "v2_accepted": len(accepted),
        "instruction_fix_v2": len(fix),
        "safety_replay": len(safety),
        "dolly": 200,
        "identity": 100,
        "total": len(parts),
        "sha256": {
            "mix": sha(MIX),
            "instruction_fix_v2": sha(
                ROOT / "data/instruction_fix_v2/train.jsonl"),
            "safety_replay": sha(
                ROOT / "data/instruction_rejection_v3/safety_replay.jsonl"),
        },
    }
    MANIFEST.write_text(json.dumps(payload, indent=2) + "\n",
                        encoding="utf-8")
    print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
