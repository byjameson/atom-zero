"""Shard one large release file for ModelScope and upload it in parallel.

ModelScope's per-connection upload is slow from this host. A 3 GB safetensors
file is split into 8 MB parts, uploaded with many workers, and reconstructed by
``join_parts.py``. Other release files are copied unchanged.

Usage:
  python research/ms_upload_sharded_file.py --stage dist/hf/atom-zero-1.5b-3.0.0 \
    --version 3.0.0 --file model.safetensors
  # verify locally without uploading:
  python research/ms_upload_sharded_file.py ... --dry-run
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOKENS = Path(r"C:\Users\biris\Desktop\tokenlar.txt")

JOIN = '''"""Reconstruct {name} from the uploaded parts.

ModelScope single-file upload is slow, so {name} ships as
{name}.part00 ... {name}.partNN. From this folder:

    python join_parts.py
"""
from pathlib import Path

parts = sorted(
    Path(".").glob("{name}.part*"),
    key=lambda path: int(path.name.rsplit("part", 1)[1]),
)
if not parts:
    raise SystemExit("no {name}.part* files here")
out = Path("{name}")
with out.open("wb") as handle:
    for part in parts:
        handle.write(part.read_bytes())
print("wrote", out, out.stat().st_size, "bytes from", len(parts), "parts")
'''


def token() -> str:
    for line in TOKENS.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.lower().startswith("modelscope") and ":" in line:
            return line.split(":", 1)[1].strip()
    raise SystemExit("no modelscope token")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--file", default="model.safetensors")
    parser.add_argument("--part-mb", type=int, default=8)
    parser.add_argument("--workers", type=int, default=24)
    parser.add_argument("--repo", default=os.environ.get(
        "MS_REPO", "byjameson/atom-zero-1.5b"))
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--keep", action="store_true")
    args = parser.parse_args()

    stage = ROOT / args.stage
    big = stage / args.file
    if not big.exists():
        parser.error(f"missing {big}")
    shard_dir = ROOT / "tmp" / f"ms_shards_{args.version}"
    if shard_dir.exists():
        shutil.rmtree(shard_dir)
    shard_dir.mkdir(parents=True)
    for item in stage.iterdir():
        if item.name == args.file or not item.is_file():
            continue
        shutil.copy2(item, shard_dir / item.name)
    (shard_dir / "join_parts.py").write_text(
        JOIN.format(name=args.file), encoding="utf-8")

    size = big.stat().st_size
    part_size = args.part_mb * 1024 * 1024
    count = (size + part_size - 1) // part_size
    with big.open("rb") as handle:
        for index in range(count):
            chunk = handle.read(part_size)
            (shard_dir / f"{args.file}.part{index:02d}").write_bytes(chunk)
    print(json.dumps({"shards": count, "part_mb": args.part_mb,
                      "bytes": size, "dir": str(shard_dir)}), flush=True)

    joined = shard_dir / "joined.tmp"
    with joined.open("wb") as out:
        for index in range(count):
            out.write((shard_dir / f"{args.file}.part{index:02d}").read_bytes())
    same = sha256(joined) == sha256(big)
    joined.unlink()
    print(json.dumps({"join_sha_match": same}), flush=True)
    if not same:
        raise SystemExit("join check failed")

    if args.dry_run:
        print("dry-run: not uploading", flush=True)
        return 0

    from modelscope.hub.api import HubApi

    t0 = time.time()
    HubApi().upload_folder(repo_id=args.repo, folder_path=str(shard_dir),
                           commit_message=f"Atom Zero {args.version}",
                           token=token(), max_workers=args.workers)
    dt = time.time() - t0
    print(json.dumps({"repo": args.repo, "seconds": round(dt, 1),
                      "kb_s": round(size / 1024 / max(dt, 1e-9), 1)}))
    if not args.keep:
        shutil.rmtree(shard_dir, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
