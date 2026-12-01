"""Download corpus/init artifacts from the Hugging Face Hub on a Vast instance."""
from __future__ import annotations

import argparse
import shutil
from pathlib import Path

from huggingface_hub import hf_hub_download


def fetch(repo: str, filename: str, out: str, token: str, repo_type: str,
          cache: str) -> None:
    target = Path(out)
    target.parent.mkdir(parents=True, exist_ok=True)
    path = Path(hf_hub_download(repo_id=repo, filename=filename,
                                repo_type=repo_type, token=token,
                                local_dir=cache))
    if target.exists() and target.stat().st_size == path.stat().st_size:
        print("exists", target, target.stat().st_size, flush=True)
        return
    shutil.move(str(path), target)
    print("downloaded", target, target.stat().st_size, flush=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--token-file", required=True)
    parser.add_argument("--corpus-repo", default="")
    parser.add_argument("--init-repo", default="")
    parser.add_argument("--corpus-out", default="/workspace/corpus/tokens.bin")
    parser.add_argument("--init-out", default="/workspace/init/model.pt")
    parser.add_argument("--cache", default="/workspace/hf_cache")
    args = parser.parse_args()

    token = Path(args.token_file).read_text(encoding="utf-8").strip()
    if args.corpus_repo:
        fetch(args.corpus_repo, "tokens.bin", args.corpus_out, token,
              "dataset", args.cache + "/corpus")
    if args.init_repo:
        fetch(args.init_repo, "model.pt", args.init_out, token,
              "model", args.cache + "/init")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
