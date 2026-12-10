"""Build the instruction-rejection v1 training mix after generation.

Accepted candidates are capped at 800 and mixed with 500 seeded replay rows
(200 safety + 200 Dolly + 100 identity). The mix is written as messages JSONL;
the trainer also accepts user/assistant rows.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "instruction_rejection_v1"
ACCEPTED = DATA / "accepted.jsonl"
GEN_MANIFEST = DATA / "accepted.manifest.json"
MIX = DATA / "train_mix.jsonl"
MANIFEST = DATA / "train_mix.manifest.json"
REPLAY = {
    "safety": (ROOT / "data" / "replay_safety_v3" / "train.jsonl", 200),
    "dolly": (ROOT / "data" / "dolly_mix_v2" / "train.jsonl", 200),
    "identity": (ROOT / "data" / "chat_identity_v3" / "train.jsonl", 100),
}


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.open(encoding="utf-8")
            if line.strip()]


def to_messages(row: dict) -> dict | None:
    if "messages" in row:
        return row
    if "user" in row and "assistant" in row:
        return {"messages": [
            {"role": "user", "content": row["user"]},
            {"role": "assistant", "content": row["assistant"]},
        ]}
    return None


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--accepted", default=str(ACCEPTED))
    parser.add_argument("--manifest", default=str(GEN_MANIFEST))
    parser.add_argument("--out", default=str(MIX))
    parser.add_argument("--seed", type=int, default=137)
    parser.add_argument("--cap", type=int, default=800)
    parser.add_argument("--min-accepted", type=int, default=300)
    parser.add_argument("--min-coverage", type=float, default=0.50)
    args = parser.parse_args(argv)

    accepted_path = Path(args.accepted)
    if not accepted_path.is_file():
        raise SystemExit(f"missing accepted file: {accepted_path}")
    accepted = load_jsonl(accepted_path)
    gen_manifest = {}
    if Path(args.manifest).is_file():
        gen_manifest = json.loads(Path(args.manifest).read_text(
            encoding="utf-8"))
    coverage = float(gen_manifest.get("coverage", 0.0))
    if len(accepted) < args.min_accepted:
        raise SystemExit(
            f"underpowered: {len(accepted)} accepted < {args.min_accepted}")
    if coverage < args.min_coverage:
        raise SystemExit(
            f"underpowered: coverage {coverage:.3f} < {args.min_coverage}")

    rng = random.Random(args.seed)
    accepted = list(accepted)
    rng.shuffle(accepted)
    accepted = accepted[:args.cap]

    replay_rows = []
    replay_counts = {}
    for name, (path, count) in REPLAY.items():
        rows = load_jsonl(path)
        picked = rng.sample(rows, min(count, len(rows)))
        replay_counts[name] = len(picked)
        for row in picked:
            converted = to_messages(row)
            if converted is not None:
                replay_rows.append(converted)

    mix = []
    for row in accepted:
        mix.append({"messages": row["messages"], "source": "rejection"})
    for row in replay_rows:
        mix.append({"messages": row["messages"], "source": "replay"})
    rng.shuffle(mix)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in mix),
        encoding="utf-8", newline="\n")
    manifest_path = out.with_suffix(".manifest.json")
    manifest = {
        "recipe": "instruction rejection sampling v1 mix",
        "seed": args.seed,
        "accepted_source": str(accepted_path),
        "accepted_sha256": sha256(accepted_path),
        "accepted_used": len(accepted),
        "accepted_cap": args.cap,
        "coverage": coverage,
        "replay": replay_counts,
        "total": len(mix),
        "sha256": sha256(out),
        "out": str(out),
        "holdout_is_not_training_data": True,
    }
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n",
                             encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
