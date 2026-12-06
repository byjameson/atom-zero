"""Prepare the final 6B checkpoint as a private Kaggle dataset.

Used after the 6B run finishes, so the Gate 1/2 Kaggle T4 kernels can mount
the checkpoint without an HF token. Run on the PC with Kaggle credentials
already configured.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parents[1]
DATASET_ID = "gkhanava/atom-zero-6b-final-190600"


def token() -> str:
    value = os.environ.get("HF_TOKEN", "").strip()
    if value.startswith("hf_"):
        return value
    path = Path.home() / "Desktop" / "tokenlar.txt"
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        name, _, token_value = line.partition(":")
        if name.strip().lower() == "hugging face":
            return token_value.strip()
    raise SystemExit("HF token not found")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default="byjameson/atom-zero-6b-v6-ms-vast-190600")
    parser.add_argument("--work", default=str(ROOT / "tmp" / "kaggle_final"))
    parser.add_argument("--expected-step", type=int, default=190600)
    parser.add_argument("--dataset-id", default=DATASET_ID)
    args = parser.parse_args()

    work = Path(args.work)
    if work.exists():
        shutil.rmtree(work)
    # Keep model.pt at the dataset root: the Kaggle CLI skips directories by
    # default, so a ckpt/ subfolder would silently be omitted from the upload.
    work.mkdir(parents=True)

    env = {**os.environ, "HF_TOKEN": token()}
    checkpoint = work / "model.pt"
    subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "join_parts.py"),
         "--repo", args.repo, "--out", str(checkpoint)],
        check=True, env=env,
    )
    shutil.copy(ROOT / "data" / "chat_en_bpe8k.json",
                work / "chat_en_bpe8k.json")

    checkpoint_data = torch.load(checkpoint, map_location="cpu",
                                 weights_only=False)
    step = checkpoint_data.get("step")
    state = checkpoint_data["state"]
    params = sum(value.numel() for value in state.values())
    bad = [name for name, value in state.items()
           if not bool(torch.isfinite(value).all())]
    print("step", step, "seen", checkpoint_data.get("seen"),
          "params", params, "tensors", len(state),
          "nonfinite", len(bad), flush=True)
    if step != args.expected_step:
        raise SystemExit(
            f"checkpoint step {step} != expected {args.expected_step}")
    if bad:
        raise SystemExit(f"non-finite state tensors: {bad[:5]}")
    del checkpoint_data

    metadata = {
        "title": args.dataset_id.split("/")[-1],
        "id": args.dataset_id,
        "licenses": [{"name": "CC0-1.0"}],
    }
    (work / "dataset-metadata.json").write_text(
        json.dumps(metadata, indent=2) + "\n", encoding="utf-8")

    print("uploading", args.dataset_id, "bytes", checkpoint.stat().st_size,
          flush=True)
    result = subprocess.run(
        ["kaggle", "datasets", "create", "-p", str(work)],
        check=False, text=True, capture_output=True, encoding="utf-8", errors="replace",
    )
    print((result.stdout or "")[-4000:], flush=True)
    print((result.stderr or "")[-2000:], flush=True)
    if result.returncode != 0:
        print("create failed; trying version", flush=True)
        result = subprocess.run(
            ["kaggle", "datasets", "version", "-p", str(work),
             "-m", "final 6B checkpoint"],
            check=False, text=True, capture_output=True, encoding="utf-8", errors="replace",
        )
        print((result.stdout or "")[-4000:], flush=True)
        print((result.stderr or "")[-2000:], flush=True)
        if result.returncode != 0:
            return result.returncode

    verify = subprocess.run(
        ["kaggle", "datasets", "files", args.dataset_id],
        check=False, text=True, capture_output=True, encoding="utf-8", errors="replace",
    )
    print((verify.stdout or "")[-3000:], flush=True)
    print((verify.stderr or "")[-1000:], flush=True)
    return 0 if verify.returncode == 0 else verify.returncode


if __name__ == "__main__":
    raise SystemExit(main())
