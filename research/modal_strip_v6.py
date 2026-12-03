"""Strip the final 1.5B v6 checkpoint on the Modal volume for SFT/upload.

The training checkpoint stores optimizer, scaler and RNG state (~3.4 GB).
This function writes a portable fp16 model.pt plus tokenizer/config/manifest
to ``/models/atom-zero-300m-v6-base`` and commits the volume. Run it after the
pretrain app finishes; it is CPU-only and does not train.
"""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

import modal

app = modal.App("atom-zero-strip-v6")
image = modal.Image.debian_slim(python_version="3.11").pip_install("torch")
models = modal.Volume.from_name("atom-zero-models", create_if_missing=True)
SRC = Path("/models/atom-zero-300m-v6-1p5b")
OUT = Path("/models/atom-zero-300m-v6-base")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _strip() -> dict:
    import torch

    src = SRC / "model.pt"
    if not src.is_file():
        raise SystemExit(f"missing checkpoint: {src}")
    checkpoint = torch.load(src, map_location="cpu", weights_only=False)
    state = {key: value.half() for key, value in checkpoint["state"].items()}
    OUT.mkdir(parents=True, exist_ok=True)
    model_path = OUT / "model.pt"
    torch.save({"config": checkpoint["config"], "state": state,
                "step": checkpoint.get("step"),
                "total_steps": checkpoint.get("total_steps")}, model_path)
    for name in ("chat_en_bpe8k.json",):
        source = SRC / name
        if source.is_file():
            shutil.copy2(source, OUT / name)
    (OUT / "config.json").write_text(
        json.dumps(checkpoint["config"], indent=2, sort_keys=True) + "\n",
        encoding="utf-8")
    manifest = {
        "bytes": model_path.stat().st_size,
        "sha256": _sha256(model_path),
        "step": checkpoint.get("step"),
        "total_steps": checkpoint.get("total_steps"),
        "source_bytes": src.stat().st_size,
        "files": sorted(path.name for path in OUT.iterdir()),
    }
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8")
    models.commit()
    return manifest


@app.function(image=image, timeout=3600, volumes={"/models": models})
def run() -> dict:
    return _strip()


@app.local_entrypoint()
def main() -> None:
    print(json.dumps(run.remote(), indent=2)[:20000])
