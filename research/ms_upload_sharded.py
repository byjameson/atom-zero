"""Upload the staged release to ModelScope as parallel shards.

ModelScope's object-storage PUT is ~40 KB/s per connection from this host, so a
254 MB ``model.pt`` takes ~1.7 h as one file. Parallel connections scale, so the
checkpoint is split into 8 MB parts (``model.pt.part00`` ...) and uploaded with
``max_workers=24``; ``join_parts.py`` reconstructs ``model.pt``.

Usage: python research/ms_upload_sharded.py <stage_dir> <version>
"""
from __future__ import annotations

import os
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(r"C:\Users\biris\AppData\Local\Temp\opencode\atom-zero-clean")
REPO = os.environ.get("MS_REPO", "byjameson/atom-zero-63m-balanced")
PART_MB = 8
WORKERS = 24

JOIN = '''"""Reconstruct model.pt from the uploaded parts.

ModelScope's single-file upload is slow, so model.pt ships as
model.pt.part00 ... model.pt.partNN. From this folder:

    python join_parts.py

The atomzero package otherwise downloads the same checkpoint from Hugging Face.
"""
from pathlib import Path

parts = sorted(Path(".").glob("model.pt.part*"))
if not parts:
    raise SystemExit("no model.pt.part* files here")
out = Path("model.pt")
with out.open("wb") as handle:
    for part in parts:
        handle.write(part.read_bytes())
print("wrote", out, out.stat().st_size, "bytes from", len(parts), "parts")
'''


def token() -> str:
    for line in Path(r"C:\Users\biris\Desktop\tokenlar.txt").read_text(
            encoding="utf-8", errors="replace").splitlines():
        if line.lower().startswith("modelscope") and ":" in line:
            return line.split(":", 1)[1].strip()
    raise SystemExit("no modelscope token")


def main() -> int:
    from modelscope.hub.api import HubApi

    stage = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dist/hf/atom-zero-63m-2.5.0"
    version = sys.argv[2] if len(sys.argv) > 2 else "2.5.0"
    model = stage / "model.pt"
    if not model.exists():
        raise SystemExit(f"missing {model}")

    shard_dir = ROOT / "tmp" / f"ms_shards_{version}"
    if shard_dir.exists():
        shutil.rmtree(shard_dir)
    shard_dir.mkdir(parents=True)
    for item in stage.iterdir():
        if item.name == "model.pt":
            continue
        if item.is_file():
            shutil.copy2(item, shard_dir / item.name)
    (shard_dir / "join_parts.py").write_text(JOIN, encoding="utf-8")

    size = model.stat().st_size
    part_size = PART_MB * 1024 * 1024
    count = (size + part_size - 1) // part_size
    with model.open("rb") as handle:
        for index in range(count):
            chunk = handle.read(part_size)
            name = shard_dir / f"model.pt.part{index:02d}"
            name.write_bytes(chunk)
    print(f"shards: {count} parts of {PART_MB} MB from {size} bytes", flush=True)

    tok = token()
    t0 = time.time()
    HubApi().upload_folder(repo_id=REPO, folder_path=str(shard_dir),
                           commit_message=f"Atom Zero {version}",
                           token=tok, max_workers=WORKERS)
    dt = time.time() - t0
    print(f"modelscope: uploaded {REPO} in {round(dt, 1)}s "
          f"({round(size / 1024 / dt, 1)} KB/s)", flush=True)
    # The previous release used a single model.pt. Leaving it would let users
    # download a stale checkpoint next to the new parts.
    try:
        HubApi().delete_files(
            repo_id=REPO, file_paths=["model.pt"], token=tok,
            commit_message=f"Atom Zero {version}: drop stale single-file model.pt")
        print("modelscope: removed stale model.pt", flush=True)
    except Exception as exc:
        print("modelscope: model.pt delete skipped:", type(exc).__name__,
              str(exc)[:120], flush=True)
    shutil.rmtree(shard_dir, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
