"""Download the current public HF repo into a local staging folder."""
from __future__ import annotations

import argparse
from pathlib import Path

from huggingface_hub import HfApi, hf_hub_download


def token() -> str:
    for line in (Path.home() / "Desktop" / "tokenlar.txt").read_text(
            encoding="utf-8", errors="replace").splitlines():
        name, _, value = line.partition(":")
        if name.strip().lower() == "hugging face":
            return value.strip()
    raise SystemExit("HF token not found")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True)
    parser.add_argument("--stage", required=True)
    args = parser.parse_args()
    stage = Path(args.stage)
    stage.mkdir(parents=True, exist_ok=True)
    tok = token()
    api = HfApi(token=tok)
    info = api.model_info(args.repo, files_metadata=True)
    for sibling in info.siblings:
        path = hf_hub_download(repo_id=args.repo, filename=sibling.rfilename,
                               local_dir=str(stage), token=tok)
        print(sibling.rfilename, Path(path).stat().st_size, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
