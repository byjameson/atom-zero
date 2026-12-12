"""Build the v24 trace-training mixes and retain a generic control mix."""
from __future__ import annotations

import argparse
import hashlib
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "data" / "skills_v24"
V11_MIX = ROOT / "data" / "instruction_rejection_v11" / "train_mix.jsonl"


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8")
            .splitlines() if line.strip()]


def normalize(text: str) -> str:
    return " ".join((text or "").lower().split())


def as_messages(row: dict) -> dict:
    return {"messages": [
        {"role": "user", "content": row["prompt"]},
        {"role": "assistant", "content": row["answer"]},
    ], "source": f"skill_v24_{row['skill']}"}


def write_jsonl(path: Path, rows: list[dict],
                newline: str = "\r\n") -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
    if newline != "\n":
        text = text.replace("\n", newline)
    path.write_bytes(text.encode("utf-8"))
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", default=str(SKILLS))
    parser.add_argument("--replay", type=int, default=300)
    parser.add_argument("--seed", type=int, default=24)
    parser.add_argument("--newline", choices=("crlf", "lf"), default="crlf",
                        help="v24 frozen files used crlf; lf for new data")
    args = parser.parse_args(argv)
    out = Path(args.out_dir)
    newline = "\r\n" if args.newline == "crlf" else "\n"
    rng = random.Random(args.seed)

    arith_train = read_jsonl(SKILLS / "arith_train.jsonl")
    date_train = read_jsonl(SKILLS / "date_train.jsonl")
    arith_holdout = read_jsonl(SKILLS / "arith_holdout.jsonl")
    date_holdout = read_jsonl(SKILLS / "date_holdout.jsonl")
    v11 = read_jsonl(V11_MIX)

    holdout = {normalize(row["prompt"])
               for row in arith_holdout + date_holdout}
    replay = [row for row in v11
              if normalize(row.get("messages", [{}])[0].get("content", ""))
              not in holdout]
    rng.shuffle(replay)
    replay_a = replay[:args.replay]
    replay_b = replay[args.replay:args.replay * 2]
    control = replay[:2400]
    if len(control) < 2400:
        raise SystemExit("not enough v11 replay rows")

    arith_mix = [as_messages(row) for row in arith_train] + replay_a
    date_mix = ([as_messages(row) for row in date_train] +
                [as_messages(row) for row in arith_train[:300]] + replay_b)
    control_mix = control

    for name, rows in (("arith_mix", arith_mix), ("date_mix", date_mix),
                       ("control_mix", control_mix)):
        prompts = {normalize(row["messages"][0]["content"]) for row in rows}
        leaked = prompts & holdout
        if leaked:
            raise SystemExit(f"{name} leaks {len(leaked)} holdout prompts")

    manifest = {}
    for name, rows in (("arith_mix", arith_mix), ("date_mix", date_mix),
                       ("control_mix", control_mix)):
        path = out / f"{name}.jsonl"
        try:
            shown = path.resolve().relative_to(ROOT.resolve())
        except ValueError:
            shown = path
        manifest[name] = {
            "path": str(shown).replace("\\", "/"),
            "rows": len(rows),
            "sha256": write_jsonl(path, rows, newline),
        }
    (out / "mix_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    print(json.dumps(manifest, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
