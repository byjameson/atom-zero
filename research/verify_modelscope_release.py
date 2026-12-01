"""Verify a sharded ModelScope release against the staged checkpoint.

Checks the remote file list, part count and total size, then (with --hash)
downloads every part and compares its SHA-256 with the local split.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import urllib.request
from pathlib import Path

from modelscope.hub.api import HubApi

ROOT = Path(__file__).resolve().parents[1]


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--stage", required=True)
    parser.add_argument("--weights", default="model.pt")
    parser.add_argument("--part-mb", type=int, default=8)
    parser.add_argument("--hash", action="store_true")
    parser.add_argument("--workers", type=int, default=1,
                        help="parallel part downloads for --hash (default: 1)")
    args = parser.parse_args()

    weights = ROOT / args.stage / args.weights
    size = weights.stat().st_size
    part_size = args.part_mb * 1024 * 1024
    expected = (size + part_size - 1) // part_size
    prefix = f"{args.weights}.part"

    files = HubApi().get_model_files(args.repo, revision="master",
                                     recursive=True)
    names = {item.get("Path", ""): int(item.get("Size", 0))
             for item in files}
    parts = {name: part for name, part in names.items()
             if name.startswith(prefix)}
    readme = ""
    try:
        with urllib.request.urlopen(
                f"https://modelscope.cn/models/{args.repo}/resolve/master/"
                "README.md", timeout=30) as response:
            readme = response.read().decode("utf-8", "replace")
    except Exception as exc:
        print("readme_error", type(exc).__name__, getattr(exc, "code", ""))
    total = sum(parts.values())
    report = {
        "repo": args.repo,
        "files": len(names),
        "parts": len(parts),
        "expected_parts": expected,
        "part_bytes": total,
        "weights_bytes": size,
        "join_parts": "join_parts.py" in names,
        "card_version": args.version in readme,
        "single_weights": args.weights in names,
    }
    ok = (len(parts) == expected and total == size
          and report["join_parts"] and report["card_version"]
          and not report["single_weights"])

    if args.hash:
        def check_part(index: int):
            with weights.open("rb") as handle:
                handle.seek(index * part_size)
                local = handle.read(part_size)
            name = f"{prefix}{index:02d}"
            url = (f"https://modelscope.cn/models/{args.repo}/resolve/"
                   f"master/{name}")
            try:
                with urllib.request.urlopen(url, timeout=120) as response:
                    remote = response.read()
            except Exception as exc:
                return {"part": name, "error": type(exc).__name__}
            if (len(remote) != len(local)
                    or sha256_bytes(remote) != sha256_bytes(local)):
                return {"part": name, "local": len(local),
                        "remote": len(remote)}
            return None

        workers = max(1, int(args.workers))
        if workers == 1:
            results = [check_part(index) for index in range(expected)]
        else:
            with concurrent.futures.ThreadPoolExecutor(
                    max_workers=workers) as pool:
                results = list(pool.map(check_part, range(expected)))
        mismatches = [item for item in results if item]
        report["hashed_parts"] = expected - len(mismatches)
        report["mismatches"] = mismatches
        ok = ok and not mismatches

    report["ok"] = ok
    print(json.dumps(report, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
