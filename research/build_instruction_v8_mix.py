"""Build the instruction v8 targeted mix and drop holdout-overlapping prompts."""
from __future__ import annotations

import hashlib
import json
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

DATA = ROOT / "data" / "instruction_rejection_v8"
MIX = DATA / "train_mix.jsonl"
MANIFEST = DATA / "manifest.json"
WORD = re.compile(r"[a-z0-9']+")


def load(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(
        encoding="utf-8").splitlines() if line.strip()]


def convert(row: dict) -> dict:
    if "messages" in row:
        return row
    return {"messages": [
        {"role": "user", "content": row["user"]},
        {"role": "assistant", "content": row["assistant"]},
    ]}


def prompt_of(row: dict) -> str:
    for message in row.get("messages") or []:
        if message.get("role") == "user":
            return message.get("content", "")
    return row.get("prompt") or row.get("user") or ""


def words(text: str) -> set[str]:
    return set(WORD.findall(text.lower()))


def jaccard(left: set[str], right: set[str]) -> float:
    return len(left & right) / len(left | right) if left and right else 0.0


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    DATA.mkdir(parents=True, exist_ok=True)
    holdout_prompts = []
    for number in range(20, 24):
        path = ROOT / "data" / f"instruction_holdout{number}.jsonl"
        holdout_prompts.extend(words(row["prompt"]) for row in load(path))
    sources = {
        "targeted": load(DATA / "teacher_accepted.jsonl"),
        "v2_accepted": load(
            ROOT / "data" / "instruction_rejection_v2" / "accepted.jsonl"),
        "v6_teacher": load(
            ROOT / "data" / "instruction_rejection_v6" / "teacher_accepted.jsonl"),
        "safety_replay": load(
            ROOT / "data" / "instruction_rejection_v3" / "safety_replay.jsonl"),
        "dolly": load(ROOT / "data" / "dolly_mix_v2" / "train.jsonl"),
        "identity": load(ROOT / "data" / "chat_identity_v3" / "train.jsonl"),
    }
    rng = random.Random(211)
    caps = {"targeted": 600, "v2_accepted": 400, "v6_teacher": 300,
            "safety_replay": 600, "dolly": 200, "identity": 100}
    dropped = {}
    parts = []
    for name, rows in sources.items():
        rows = list(rows)
        rng.shuffle(rows)
        kept = []
        for row in rows:
            text = prompt_of(row)
            if not text:
                continue
            mine = words(text)
            if any(jaccard(mine, other) >= 0.70 for other in holdout_prompts):
                dropped[name] = dropped.get(name, 0) + 1
                continue
            kept.append(row)
            if len(kept) >= caps[name]:
                break
        dropped.setdefault(name, 0)
        parts.extend({**convert(row), "source": name} for row in kept)
        print(name, "kept", len(kept), "dropped_overlap", dropped[name],
              flush=True)
    rng.shuffle(parts)
    MIX.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in parts),
        encoding="utf-8", newline="\n")
    manifest = {
        "recipe": "instruction v8 targeted constraint mix",
        "seed": 211,
        "caps": caps,
        "counts": {name: sum(1 for row in parts if row["source"] == name)
                   for name in caps},
        "dropped_overlap": dropped,
        "total": len(parts),
        "sha256": {
            "mix": sha(MIX),
            "targeted": sha(DATA / "teacher_accepted.jsonl"),
        },
    }
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n",
                        encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0 if parts else 1


if __name__ == "__main__":
    raise SystemExit(main())
