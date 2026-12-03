"""Stage the private 4.2.0 eval fixture bundle for a Colab/Kaggle gate.

The repo stays free of internal eval rows; the bundle is uploaded to a private
HF dataset so a rented GPU can run the gate without publishing the tests.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = (
    "data/multi_turn_v3/eval.jsonl",
    "data/multi_turn_v4/eval_1000.jsonl",
    "data/multi_short_v1/stage_4short/eval.jsonl",
    "data/eval_tmp/city_all.jsonl",
    "data/safety_replay_v1/eval.jsonl",
    "data/selfharm_replay_v1/eval.jsonl",
    "data/benign_v1/prompts.jsonl",
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="tmp/atom-zero-eval-bundle")
    args = parser.parse_args()
    out = Path(args.out)
    if not out.is_absolute():
        out = ROOT / out
    files = {}
    for rel in FILES:
        src = ROOT / rel
        if not src.is_file():
            raise SystemExit(f"missing eval fixture: {src}")
        dst = out / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        files[rel] = {"bytes": dst.stat().st_size, "sha256": sha256(dst)}
    manifest = {"files": files, "total_bytes": sum(
        item["bytes"] for item in files.values())}
    (out / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8")
    print(json.dumps({"out": str(out), **manifest}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
