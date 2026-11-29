"""Upload a built corpus to the private HF artifact repo."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOKENS = Path(r"C:\Users\biris\Desktop\tokenlar.txt")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dir", default="data/scratch_corpus_v3")
    parser.add_argument("--repo", default="byjameson/atomzero-artifacts")
    parser.add_argument("--prefix", default="corpus/v3")
    args = parser.parse_args()
    from huggingface_hub import HfApi
    tok = [line.split(":", 1)[1].strip()
           for line in TOKENS.read_text(encoding="utf-8", errors="replace").splitlines()
           if line.lower().startswith("hugging face")][0]
    api = HfApi(token=tok)
    src = ROOT / args.dir
    uploaded = []
    for name in ("tokens.bin", "manifest.json"):
        path = src / name
        if not path.exists():
            continue
        api.upload_file(
            path_or_fileobj=str(path), path_in_repo=f"{args.prefix}/{name}",
            repo_id=args.repo, repo_type="dataset",
            commit_message=f"add {args.prefix}/{name}")
        uploaded.append([name, path.stat().st_size])
    print(json.dumps({"uploaded": uploaded}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
