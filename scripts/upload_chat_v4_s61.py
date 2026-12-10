"""Upload the final chat-quality v4 seed-61 adapter after step 600."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

from huggingface_hub import HfApi

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "checkpoints" / "chat_quality_v4_s61"
LOG = OUT / "train_log.jsonl"
ADAPTER = OUT / "adapter"
REPO = "byjameson/atom-zero-chat-quality-v4-adapters"
TOKEN = (ROOT / "tmp" / "hf_token.txt").read_text(
    encoding="utf-8", errors="replace").strip()


def main() -> int:
    if not LOG.is_file():
        raise SystemExit(f"missing training log: {LOG}")
    last = json.loads(LOG.read_text(encoding="utf-8").splitlines()[-1])
    if int(last.get("step", 0)) < 600:
        raise SystemExit(f"seed 61 is not finished: last step {last.get('step')}")
    weights = ADAPTER / "adapter_model.safetensors"
    config = ADAPTER / "adapter_config.json"
    if not weights.is_file() or not config.is_file():
        raise SystemExit(f"missing adapter files under {ADAPTER}")
    digest = hashlib.sha256(weights.read_bytes()).hexdigest()
    manifest = {
        "seed": 61,
        "step": int(last["step"]),
        "tokens": int(last.get("tokens", 0)),
        "loss": float(last.get("loss", 0.0)),
        "adapter_sha256": digest,
        "adapter_bytes": weights.stat().st_size,
    }
    api = HfApi(token=TOKEN)
    api.create_repo(REPO, private=True, exist_ok=True)
    for path in (config, weights):
        api.upload_file(
            path_or_fileobj=str(path),
            path_in_repo=f"s61/{path.name}",
            repo_id=REPO,
            commit_message=f"s61/{path.name}",
        )
        print("uploaded", path.name, path.stat().st_size, flush=True)
    api.upload_file(
        path_or_fileobj=json.dumps(manifest, indent=2).encode("utf-8"),
        path_in_repo="s61/manifest.json",
        repo_id=REPO,
        commit_message="s61 manifest",
    )
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
