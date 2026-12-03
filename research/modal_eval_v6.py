"""Gate the 1.5B v6 base against the 4.1.0 general path on v6 held-out chunks."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import modal

app = modal.App("atom-zero-eval-v6")
image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("git")
    .pip_install("torch", "numpy", "sentencepiece", "tokenizers")
)
models = modal.Volume.from_name("atom-zero-models", create_if_missing=True)


@app.function(image=image, gpu="A10G", timeout=3600,
              volumes={"/models": models})
def run() -> dict:
    repo = Path("/root/atom-zero")
    if not repo.exists():
        subprocess.run(["git", "clone", "--depth", "1",
                        "https://github.com/byjameson/atom-zero.git",
                        str(repo)], check=True)
    from huggingface_hub import hf_hub_download
    ref = Path("/tmp/ref300m")
    ref.mkdir(parents=True, exist_ok=True)
    for name in ("model.pt", "config.json", "chat_en_bpe8k.json"):
        hf_hub_download(repo_id="byjameson/atom-zero-300m-base-ref",
                        filename=name, local_dir=str(ref))
    env = {**os.environ, "PYTHONPATH": f"{repo}:{repo / 'src'}"}
    out = Path("/tmp/eval_v6.json")
    command = [
        sys.executable, "research/eval_pretrain.py",
        "--checkpoint", "/models/atom-zero-300m-v6-1p5b",
        "--checkpoint", str(ref),
        "--corpus", "/models/corpus_v6/tokens.bin",
        "--tokenizer", str(ref / "chat_en_bpe8k.json"),
        "--windows", "64", "--device", "cuda", "--out", str(out),
    ]
    result = subprocess.run(command, cwd=repo, env=env, capture_output=True,
                            text=True, encoding="utf-8", errors="replace")
    report = None
    if out.exists():
        report = json.loads(out.read_text(encoding="utf-8"))
        saved = Path("/models/atom-zero-300m-v6-1p5b/eval_v6_final.json")
        saved.write_text(json.dumps(report, indent=2) + "\n",
                         encoding="utf-8")
        models.commit()
    return {"returncode": result.returncode,
            "tail": (result.stdout + result.stderr)[-5000:],
            "report": report,
            "report_path": "/models/atom-zero-300m-v6-1p5b/eval_v6_final.json"}


@app.local_entrypoint()
def main():
    print(json.dumps(run.remote(), indent=2)[:20000])
