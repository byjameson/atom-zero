"""Sharded upload of a staged model folder to modelscope.ai."""
from __future__ import annotations

import argparse
import shutil
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PART_MB = 8
WORKERS = 24
JOIN = '''"""Reconstruct model.pt / model.safetensors from uploaded parts."""
from pathlib import Path

for stem in ("model.pt", "model.safetensors", "pytorch_model.bin"):
    parts = sorted(Path(".").glob(stem + ".part*"))
    if not parts:
        continue
    out = Path(stem)
    with out.open("wb") as handle:
        for part in parts:
            handle.write(part.read_bytes())
    print("wrote", out, out.stat().st_size, "bytes from", len(parts), "parts")
'''


def token() -> str:
    value = Path("tmp/ms_ai_token.txt").read_text(encoding="utf-8").strip()
    if not value.startswith("ms-"):
        raise SystemExit("modelscope.ai token missing")
    return value


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", required=True)
    parser.add_argument("--repo", required=True)
    parser.add_argument("--version", default="4.2.0")
    args = parser.parse_args()
    stage = Path(args.stage)
    if not stage.is_dir():
        raise SystemExit(f"missing stage: {stage}")
    large = [p for p in stage.iterdir()
             if p.is_file() and p.suffix in (".pt", ".safetensors", ".bin")
             and p.stat().st_size > 32 * 1024 * 1024]
    if not large:
        raise SystemExit("no large model file in stage")
    shard_dir = ROOT / "tmp" / f"ms_ai_shards_{args.version}"
    if shard_dir.exists():
        shutil.rmtree(shard_dir)
    shard_dir.mkdir(parents=True)
    for item in stage.iterdir():
        if item.name in {p.name for p in large}:
            continue
        if item.is_file():
            shutil.copy2(item, shard_dir / item.name)
    (shard_dir / "join_parts.py").write_text(JOIN, encoding="utf-8")

    total = 0
    part_size = PART_MB * 1024 * 1024
    for model in large:
        size = model.stat().st_size
        total += size
        count = (size + part_size - 1) // part_size
        with model.open("rb") as handle:
            for index in range(count):
                chunk = handle.read(part_size)
                name = shard_dir / f"{model.name}.part{index:02d}"
                name.write_bytes(chunk)
        print(f"{model.name}: {count} parts of {PART_MB} MB "
              f"from {size} bytes", flush=True)

    from modelscope.hub.api import HubApi

    tok = token()
    api = HubApi(endpoint="https://modelscope.ai", token=tok)
    try:
        api.create_model(args.repo)
    except Exception as exc:  # noqa: BLE001 - existing repo is fine
        print("create_model:", type(exc).__name__, str(exc)[:160], flush=True)
    try:
        api.delete_files(repo_id=args.repo, file_paths=["UPLOAD_TEST.txt"],
                         token=tok, commit_message="remove upload test")
    except Exception:
        pass
    t0 = time.time()
    api.upload_folder(repo_id=args.repo, folder_path=str(shard_dir),
                      commit_message=f"Atom Zero {args.version}",
                      token=tok, max_workers=WORKERS)
    dt = max(time.time() - t0, 1e-9)
    print(f"modelscope.ai: uploaded {args.repo} in {round(dt, 1)}s "
          f"({round(total / 1024 / dt, 1)} KB/s)", flush=True)
    shutil.rmtree(shard_dir, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
