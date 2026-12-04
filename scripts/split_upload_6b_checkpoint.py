"""Upload the 6B checkpoint to HF in resumable 256 MB parts.

The single 3.4 GB LFS upload failed at 83% with a transient
``OSError: [Errno 22]`` while the host was under memory/IO pressure. Parts
keep each request short, make retries cheap, and let a remote worker join
them with ``join_parts.py``.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import time
from pathlib import Path

os.environ.setdefault("HF_HUB_DISABLE_XET", "1")

from huggingface_hub import HfApi

CHUNK = 256 * 1024 * 1024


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


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _split(checkpoint: Path, parts_dir: Path) -> list[dict]:
    parts_dir.mkdir(parents=True, exist_ok=True)
    expected = []
    with checkpoint.open("rb") as source:
        index = 0
        while True:
            data = source.read(CHUNK)
            if not data:
                break
            name = f"model.pt.part{index:03d}"
            path = parts_dir / name
            if not path.exists() or path.stat().st_size != len(data):
                path.write_bytes(data)
            expected.append({"name": name, "bytes": len(data)})
            index += 1
    return expected


def _upload(api: HfApi, repo: str, path: Path, remote: str,
            attempts: int = 4) -> None:
    for attempt in range(1, attempts + 1):
        try:
            api.upload_file(
                path_or_fileobj=str(path), path_in_repo=remote,
                repo_id=repo, repo_type="model",
                commit_message=f"upload {remote} ({path.stat().st_size} bytes)")
            return
        except Exception as exc:  # noqa: BLE001 - retry transient network/read
            print(f"{remote}: attempt {attempt} failed: "
                  f"{type(exc).__name__}: {exc}", flush=True)
            if attempt == attempts:
                raise
            time.sleep(15 * attempt)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--repo", default="byjameson/atom-zero-6b-v6-ckpt")
    parser.add_argument("--parts-dir", default="tmp/c_ckpt_parts")
    parser.add_argument("--train-log", default="")
    parser.add_argument("--manifest-only", action="store_true")
    args = parser.parse_args()

    checkpoint = Path(args.checkpoint)
    if not checkpoint.is_file():
        raise SystemExit(f"missing checkpoint: {checkpoint}")
    parts_dir = Path(args.parts_dir)
    api = HfApi(token=_token())
    api.create_repo(repo_id=args.repo, repo_type="model", private=True,
                    exist_ok=True)

    size = checkpoint.stat().st_size
    parts = []
    if not args.manifest_only:
        parts = _split(checkpoint, parts_dir)
    else:
        parts = [
            {"name": p.name, "bytes": p.stat().st_size}
            for p in sorted(parts_dir.glob("model.pt.part*"))
        ]
    manifest = {
        "file": "model.pt",
        "bytes": size,
        "sha256": _sha256(checkpoint),
        "chunk_bytes": CHUNK,
        "parts": parts,
    }
    manifest_path = parts_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n",
                             encoding="utf-8")
    print(json.dumps({"parts": len(parts), "bytes": size}, indent=2),
          flush=True)

    for part in parts:
        _upload(api, args.repo, parts_dir / part["name"], part["name"])
        print(f"uploaded {part['name']} ({part['bytes']} bytes)", flush=True)
    _upload(api, args.repo, manifest_path, "manifest.json")
    join_path = Path(__file__).with_name("join_parts.py")
    _upload(api, args.repo, join_path, "join_parts.py")
    train_log = (Path(args.train_log) if args.train_log
                 else checkpoint.parent / "train_log.jsonl")
    if train_log.is_file():
        _upload(api, args.repo, train_log, "train_log.jsonl")

    info = api.model_info(args.repo, files_metadata=True)
    remote = {s.rfilename: s.size for s in info.siblings}
    bad = [p["name"] for p in parts
           if remote.get(p["name"]) != p["bytes"]]
    print(json.dumps({"remote_files": remote, "bad_parts": bad}, indent=2))
    if bad:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
