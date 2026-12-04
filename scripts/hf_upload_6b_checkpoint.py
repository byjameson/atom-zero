"""Upload a 6B checkpoint and train log to the private HF checkpoint repo."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

# The 3.4 GB checkpoint upload failed with a Rust MemoryError when Xet was
# enabled on a host with ~4 GB of free commit charge. The legacy LFS
# uploader streams the file and stays well under that limit.
os.environ.setdefault("HF_HUB_DISABLE_XET", "1")

from huggingface_hub import HfApi


def _token() -> str:
    env = os.environ.get("HF_TOKEN", "").strip()
    if env.startswith("hf_"):
        return env
    path = Path.home() / "Desktop" / "tokenlar.txt"
    if path.is_file():
        for line in path.read_text(
                encoding="utf-8", errors="replace").splitlines():
            name, _, value = line.partition(":")
            if name.strip().lower() == "hugging face":
                token = value.strip()
                if token.startswith("hf_"):
                    return token
    raise SystemExit("HF token not found")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--train-log", default="")
    parser.add_argument("--repo", default="byjameson/atom-zero-6b-v6-ckpt")
    args = parser.parse_args()
    checkpoint = Path(args.checkpoint)
    if not checkpoint.is_file():
        raise SystemExit(f"missing checkpoint: {checkpoint}")
    api = HfApi(token=_token())
    api.create_repo(repo_id=args.repo, repo_type="model", private=True,
                    exist_ok=True)
    files = [("model.pt", checkpoint)]
    if args.train_log and Path(args.train_log).is_file():
        files.append(("train_log.jsonl", Path(args.train_log)))
    result = {}
    for remote, local in files:
        api.upload_file(path_or_fileobj=str(local), path_in_repo=remote,
                        repo_id=args.repo, repo_type="model",
                        commit_message=f"upload {remote} ({local.stat().st_size} bytes)")
        result[remote] = local.stat().st_size
    print(json.dumps({"repo": args.repo, "files": result}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
