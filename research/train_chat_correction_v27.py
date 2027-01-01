"""Frozen v27 chat-correction trainer wrapper."""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE_ID = "byjameson/atom-zero-1.5b"
BASE_REV = "669f87241e7b1a12ba76ce5e3f64dff164f5f425"
V26 = ROOT / "tmp" / "chat_correction_v26" / "adapter"
DATA = ROOT / "data" / "chat_correction_v27" / "train_mix.jsonl"
OUT = ROOT / "tmp" / "chat_correction_v27"
V26_SHA = "6ab97f55097cab1614f337e3a5a5867aa1b9c7fbab3f1fa0b65a3a16b353c74c"
MIX_SHA = "4d347e7aac021daded7f52d013c7a010bd9e21b11fd18a5584d868072ff5a1d7"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> int:
    assert sha256(V26 / "adapter_model.safetensors") == V26_SHA
    assert sha256(DATA) == MIX_SHA
    cmd = [
        sys.executable, "-u", "research/train_sft_lora.py",
        "--base", BASE_ID,
        "--data", "data/chat_correction_v27/train_mix.jsonl",
        "--out", "tmp/chat_correction_v27",
        "--steps", "600", "--seq", "512", "--batch", "1",
        "--grad-accum", "8", "--lr", "2e-5", "--warmup", "20",
        "--dropout", "0.05", "--rank", "32", "--alpha", "64",
        "--seed", "27", "--load-4bit",
        "--init-adapter", "tmp/chat_correction_v26/adapter",
        "--kl-ref", "tmp/chat_correction_v26/adapter",
        "--kl-beta", "0.2", "--kl-temp", "2.0",
        "--log-every", "20", "--save-every", "300",
    ]
    print("+", " ".join(cmd), flush=True)
    proc = subprocess.run(cmd, cwd=ROOT)
    if proc.returncode != 0:
        return proc.returncode
    adapter = OUT / "adapter" / "adapter_model.safetensors"
    assert adapter.is_file()
    try:
        commit = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    except Exception:
        commit = os.environ.get("GIT_COMMIT", "")
    summary = {
        "experiment": "chat_correction_v27",
        "base": BASE_ID,
        "base_revision": BASE_REV,
        "init_adapter": "tmp/chat_correction_v26/adapter",
        "init_adapter_sha256": V26_SHA,
        "kl_ref": "tmp/chat_correction_v26/adapter",
        "train_mix": "data/chat_correction_v27/train_mix.jsonl",
        "train_mix_sha256": MIX_SHA,
        "steps": 600, "seq": 512, "batch": 1, "grad_accum": 8,
        "lr": 2e-5, "warmup": 20, "rank": 32, "alpha": 64,
        "dropout": 0.05, "seed": 27, "load_4bit": True,
        "kl_beta": 0.2, "kl_temp": 2.0,
        "adapter": "tmp/chat_correction_v27/adapter",
        "adapter_sha256": sha256(adapter),
        "trainer_sha256": sha256(ROOT / "research" / "train_sft_lora.py"),
        "git_commit": commit,
    }
    (OUT / "result.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    print("CHAT_V27_TRAIN_DONE", json.dumps(summary), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
