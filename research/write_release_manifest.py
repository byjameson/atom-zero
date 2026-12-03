"""Write the per-file release manifest expected by verify_release.py."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--out", default="")
    args = parser.parse_args()

    stage = Path(args.stage)
    if not stage.is_absolute():
        stage = ROOT / stage
    if not (stage / "model.pt").is_file():
        raise SystemExit(f"stage missing model.pt: {stage}")
    out = Path(args.out) if args.out else stage / "release_manifest.json"
    if not out.is_absolute():
        out = ROOT / out
    files = {}
    total = 0
    for path in sorted(stage.iterdir()):
        if not path.is_file() or path == out or path.name == "release_manifest.json":
            continue
        files[path.name] = {"bytes": path.stat().st_size,
                            "sha256": sha256(path)}
        total += path.stat().st_size
    manifest = {"bytes": total, "files": files, "version": args.version}
    out.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n",
                   encoding="utf-8")
    print(json.dumps({"manifest": str(out), "version": args.version,
                      "bytes": total, "files": sorted(files)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
