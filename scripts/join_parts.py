"""Join the sharded 6B checkpoint parts and verify the manifest SHA-256."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default="")
    parser.add_argument("--parts-dir", default=".")
    parser.add_argument("--out", default="model.pt")
    parser.add_argument("--token", default="")
    parser.add_argument("--revision", default=None,
                        help="HF git revision (commit) to read the manifest/parts from")
    args = parser.parse_args()

    if args.repo:
        from huggingface_hub import hf_hub_download

        manifest_path = Path(hf_hub_download(
            args.repo, "manifest.json", repo_type="model",
            token=args.token or None, revision=args.revision))
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        part_paths = [
            Path(hf_hub_download(
                args.repo, part["name"], repo_type="model",
                token=args.token or None, revision=args.revision))
            for part in manifest["parts"]
        ]
    else:
        parts_dir = Path(args.parts_dir)
        manifest = json.loads(
            (parts_dir / "manifest.json").read_text(encoding="utf-8"))
        part_paths = [parts_dir / part["name"]
                      for part in manifest["parts"]]

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("wb") as dst:
        for path, part in zip(part_paths, manifest["parts"]):
            if path.stat().st_size != part["bytes"]:
                raise SystemExit(
                    f"part size mismatch: {path} "
                    f"{path.stat().st_size} != {part['bytes']}")
            with path.open("rb") as src:
                shutil.copyfileobj(src, dst, 8 * 1024 * 1024)

    size = out.stat().st_size
    if size != manifest["bytes"]:
        raise SystemExit(f"joined size mismatch: {size} != {manifest['bytes']}")
    digest = _sha256(out)
    if digest != manifest["sha256"]:
        raise SystemExit(
            f"joined sha256 mismatch: {digest} != {manifest['sha256']}")
    print(json.dumps({"out": str(out), "bytes": size, "sha256": digest},
                     indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
