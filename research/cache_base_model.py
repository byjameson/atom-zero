"""Cache the 1.5B base checkpoint in the Modal volume to avoid re-downloads."""
from __future__ import annotations

import modal

app = modal.App("atom-zero-cache-base")
image = (
    modal.Image.debian_slim(python_version="3.11")
    .pip_install("huggingface_hub", "hf_transfer")
)
models = modal.Volume.from_name("atom-zero-models", create_if_missing=True)


@app.function(image=image, volumes={"/models": models}, timeout=3600, cpu=2)
def run() -> dict:
    from huggingface_hub import snapshot_download

    path = snapshot_download(
        "byjameson/atom-zero-1.5b",
        local_dir="/models/atom-zero-1.5b-base",
    )
    models.commit()
    return {"path": path}


@app.local_entrypoint()
def main():
    print(run.remote())
