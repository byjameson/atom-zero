"""Refresh a staged release card and manifest without recopying weights."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", required=True)
    parser.add_argument("--card", required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--weights", required=True)
    parser.add_argument("--base", default="Qwen/Qwen2.5-1.5B-Instruct")
    args = parser.parse_args()
    stage = ROOT / args.stage
    shutil.copy2(ROOT / args.card, stage / "README.md")
    files = sorted(p for p in stage.iterdir() if p.is_file()
                   and p.name != "release_manifest.json")
    manifest = {
        "version": args.version,
        "weights": args.weights,
        "base_model": args.base,
        "files": {p.name: {"bytes": p.stat().st_size, "sha256": sha256(p)}
                  for p in files},
        "total_bytes": sum(p.stat().st_size for p in files),
    }
    (stage / "release_manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8")
    print(json.dumps({"stage": str(stage), "files": [p.name for p in files],
                      "total_bytes": manifest["total_bytes"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
