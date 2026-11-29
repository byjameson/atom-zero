"""Stage a merged HF checkpoint for a public release.

Copies the inference files, the model card and the attribution files, then
writes a sha256 manifest. Adapter-only files (adapter_config.json,
adapter_model.*) are rejected so a LoRA wrapper can never ship by accident.

Usage:
  python research/stage_hf_release.py \
    --model C:/.../q15-merged-v4s --card docs/MODEL_CARD_1.5B.md \
    --version 3.0.0 --weights 2.0.0 --out dist/hf/atom-zero-1.5b-3.0.0
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = ("config.json", "tokenizer_config.json")
OPTIONAL = (
    "generation_config.json",
    "model.safetensors",
    "model.safetensors.index.json",
    "tokenizer.json",
    "tokenizer.model",
    "vocab.json",
    "merges.txt",
    "special_tokens_map.json",
    "chat_template.jinja",
    "chat_template.json",
)
FORBIDDEN = ("adapter_config.json", "adapter_model.safetensors",
             "adapter_model.bin", "optimizer.pt", "training_args.bin")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True)
    parser.add_argument("--card", default="docs/MODEL_CARD_1.5B.md")
    parser.add_argument("--version", required=True)
    parser.add_argument("--weights", required=True)
    parser.add_argument("--base", default="Qwen/Qwen2.5-1.5B-Instruct")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    source = Path(args.model)
    if not source.is_dir():
        parser.error(f"model directory not found: {source}")
    for name in FORBIDDEN:
        if (source / name).exists():
            parser.error(f"refusing to stage adapter file {name}")
    for name in REQUIRED:
        if not (source / name).exists():
            parser.error(f"missing required file {name}")
    has_weights = (source / "model.safetensors").exists() or (
        source / "model.safetensors.index.json").exists()
    if not has_weights:
        parser.error("missing model.safetensors or its index")

    out = ROOT / args.out
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)

    copied: list[str] = []
    for name in dict.fromkeys(REQUIRED + OPTIONAL):
        path = source / name
        if path.exists():
            shutil.copy2(path, out / name)
            copied.append(name)
    index = source / "model.safetensors.index.json"
    if index.exists():
        data = json.loads(index.read_text(encoding="utf-8"))
        shards = sorted(set(data.get("weight_map", {}).values()))
        if not shards:
            parser.error("model.safetensors.index.json has no weight_map")
        for shard in shards:
            path = source / shard
            if not path.exists():
                parser.error(f"missing shard {shard}")
            shutil.copy2(path, out / shard)
            copied.append(shard)

    shutil.copy2(ROOT / args.card, out / "README.md")
    for name in ("LICENSE", "NOTICE"):
        shutil.copy2(ROOT / name, out / name)

    files = sorted(p for p in out.iterdir() if p.is_file())
    manifest = {
        "version": args.version,
        "weights": args.weights,
        "base_model": args.base,
        "files": {p.name: {"bytes": p.stat().st_size, "sha256": sha256(p)}
                  for p in files},
        "total_bytes": sum(p.stat().st_size for p in files),
    }
    (out / "release_manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(out), "files": [p.name for p in files],
                      "total_bytes": manifest["total_bytes"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
