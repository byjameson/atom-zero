"""Frozen v26 chat-correction trainer wrapper.

Verifies the pre-registered artifacts, runs the local 4-bit QLoRA recipe, and
writes a result summary with the adapter SHA-256.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE_LOCAL = ROOT / "tmp" / "hf_atomzero_15b"
BASE_ID = "byjameson/atom-zero-1.5b"
BASE_REV = "669f87241e7b1a12ba76ce5e3f64dff164f5f425"
V25 = ROOT / "tmp" / "chat_correction_v25" / "adapter"
DATA = ROOT / "data" / "chat_correction_v26" / "train_mix.jsonl"
OUT = ROOT / "tmp" / "chat_correction_v26"
V25_SHA = "a2442eaf3ae266ca37199cfa79145309b0b6dc5624048959b3c4a00a0db956da"
MIX_SHA = "ced38041eea47ad26e4d814c571492b07280d2ce35184e66c6643bf410d552a9"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> int:
    assert sha256(V25 / "adapter_model.safetensors") == V25_SHA
    assert sha256(DATA) == MIX_SHA
    base = BASE_LOCAL if (BASE_LOCAL / "model.safetensors").is_file() else BASE_ID
    if base == BASE_LOCAL:
        assert (BASE_LOCAL / "config.json").is_file()
    cmd = [
        sys.executable, "-u", "research/train_sft_lora.py",
        "--base", str(base),
        "--data", "data/chat_correction_v26/train_mix.jsonl",
        "--out", "tmp/chat_correction_v26",
        "--steps", "600", "--seq", "512", "--batch", "1",
        "--grad-accum", "8", "--lr", "2e-5", "--warmup", "20",
        "--dropout", "0.05", "--rank", "32", "--alpha", "64",
        "--seed", "26", "--load-4bit",
        "--init-adapter", "tmp/chat_correction_v25/adapter",
        "--kl-ref", "tmp/chat_correction_v25/adapter",
        "--kl-beta", "0.2", "--kl-temp", "2.0",
        "--log-every", "20", "--save-every", "300",
    ]
    print("+", " ".join(cmd), flush=True)
    proc = subprocess.run(cmd, cwd=ROOT)
    if proc.returncode != 0:
        return proc.returncode
    adapter = OUT / "adapter" / "adapter_model.safetensors"
    assert adapter.is_file()
    summary = {
        "experiment": "chat_correction_v26",
        "base": BASE_ID,
        "base_revision": BASE_REV,
        "base_local": str(BASE_LOCAL) if base == BASE_LOCAL else "",
        "base_model_sha256": sha256(BASE_LOCAL / "model.safetensors")
        if base == BASE_LOCAL else "",
        "init_adapter": "tmp/chat_correction_v25/adapter",
        "init_adapter_sha256": V25_SHA,
        "kl_ref": "tmp/chat_correction_v25/adapter",
        "train_mix": "data/chat_correction_v26/train_mix.jsonl",
        "train_mix_sha256": MIX_SHA,
        "steps": 600, "seq": 512, "batch": 1, "grad_accum": 8,
        "lr": 2e-5, "warmup": 20, "rank": 32, "alpha": 64,
        "dropout": 0.05, "seed": 26, "load_4bit": True,
        "kl_beta": 0.2, "kl_temp": 2.0,
        "adapter": "tmp/chat_correction_v26/adapter",
        "adapter_sha256": sha256(adapter),
        "trainer_sha256": sha256(ROOT / "research" / "train_sft_lora.py"),
        "git_commit": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
    }
    (OUT / "result.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    print("CHAT_V26_TRAIN_DONE", json.dumps(summary), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
