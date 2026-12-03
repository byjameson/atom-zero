"""Upload a staged Atom Zero checkpoint to the Hugging Face Hub.

The token is read from the desktop ``tokenlar.txt`` by default; it is never
printed. Use ``--private`` for release candidates and ``--public`` only after
the gate passes.
"""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_TOKEN_FILE = Path.home() / "Desktop" / "tokenlar.txt"


def read_token(path: Path) -> str:
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        if key.strip().lower().replace("-", " ") in {"hugging face", "hf"}:
            token = value.strip()
            if token:
                return token
    raise SystemExit(f"no Hugging Face token in {path}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", required=True)
    parser.add_argument("--repo", required=True)
    parser.add_argument("--card", default="")
    parser.add_argument("--private", action="store_true")
    parser.add_argument("--allow-no-model", action="store_true")
    parser.add_argument("--token-file", default=str(DEFAULT_TOKEN_FILE))
    parser.add_argument("--message", default="upload Atom Zero checkpoint")
    args = parser.parse_args()

    stage = Path(args.stage)
    if not stage.is_absolute():
        stage = ROOT / stage
    if not (stage / "model.pt").is_file() and not args.allow_no_model:
        raise SystemExit(f"stage missing model.pt: {stage}")
    if args.card:
        card = Path(args.card)
        if not card.is_absolute():
            card = ROOT / card
        if not card.is_file():
            raise SystemExit(f"card missing: {card}")
        shutil.copy2(card, stage / "README.md")
    token = read_token(Path(args.token_file))
    from huggingface_hub import HfApi

    api = HfApi(token=token)
    url = api.create_repo(repo_id=args.repo, repo_type="model",
                          private=args.private, exist_ok=True)
    api.upload_folder(repo_id=args.repo, repo_type="model",
                      folder_path=str(stage), commit_message=args.message)
    info = api.model_info(args.repo)
    print(json.dumps({"repo": args.repo, "private": info.private,
                      "sha": info.sha, "url": str(url)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
