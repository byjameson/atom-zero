"""Read the ModelScope 6B run status from the HF heartbeat (no screenshots)."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

from huggingface_hub import HfApi, hf_hub_download

REPO = "byjameson/atom-zero-6b-v6-ms"
CKPT_REPO = "byjameson/atom-zero-6b-v6-ms-clean"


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
    parser.add_argument("--repo", default=REPO)
    parser.add_argument("--ckpt-repo", default=CKPT_REPO)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    token = _token()
    log_path = hf_hub_download(
        args.repo, "train_log.jsonl", repo_type="model", token=token,
        force_download=True)
    rows = []
    for line in Path(log_path).read_text(
            encoding="utf-8", errors="replace").splitlines():
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            pass
    if not rows:
        raise SystemExit("train_log.jsonl has no JSON rows")
    last = rows[-1]
    # The log interleaves training rows with validation rows such as
    # {"step": 32000, "val_loss": 3.0627}.  Use the last training row for
    # loss/tokens/tok_s and keep the validation event as a separate field.
    train = next((row for row in reversed(rows)
                  if row.get("loss") is not None), last)
    manifest_repo = args.ckpt_repo or args.repo
    try:
        manifest_path = hf_hub_download(
            manifest_repo, "manifest.json", repo_type="model", token=token,
            force_download=True)
        manifest = json.loads(
            Path(manifest_path).read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001 - status should still print
        manifest_repo = args.repo
        manifest_path = hf_hub_download(
            manifest_repo, "manifest.json", repo_type="model", token=token,
            force_download=True)
        manifest = json.loads(
            Path(manifest_path).read_text(encoding="utf-8"))
        print(f"warning: clean checkpoint manifest missing ({exc}); "
              f"falling back to {manifest_repo}", flush=True)
    info = HfApi(token=token).model_info(
        args.repo, files_metadata=True)
    result = {
        "repo": args.repo,
        "checkpoint_repo": manifest_repo,
        "step": train.get("step", last.get("step", last.get("steps"))),
        "loss": train.get("loss"),
        "tokens": train.get("tokens"),
        "tok_s": train.get("tok_s"),
        "elapsed_s": train.get("elapsed_s"),
        "val_loss": last.get("val_loss"),
        "checkpoint_bytes": manifest.get("bytes"),
        "checkpoint_sha256": manifest.get("sha256"),
        "parts": len(manifest.get("parts", [])),
        "remote_files": len(info.siblings),
        "recent": rows[-3:],
    }
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"repo      {result['repo']}")
        print(f"ckpt repo {result['checkpoint_repo']}")
        print(f"step      {result['step']}")
        print(f"loss      {result['loss']}")
        if result["val_loss"] is not None:
            print(f"val loss  {result['val_loss']}")
        print(f"tokens    {result['tokens']}")
        print(f"tok/s     {result['tok_s']}")
        print(f"elapsed   {result['elapsed_s']} s")
        print(f"ckpt      {result['checkpoint_bytes']} bytes, "
              f"{result['parts']} parts")
        print(f"sha256    {result['checkpoint_sha256']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
