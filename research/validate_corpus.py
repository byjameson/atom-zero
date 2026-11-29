"""Validate a built uint16 corpus against its manifest."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dir", default="data/scratch_corpus_v3")
    args = parser.parse_args()
    out = ROOT / args.dir
    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    bin_path = out / "tokens.bin"
    size = bin_path.stat().st_size
    tokens_from_bytes = size // 2
    source_sum = sum(int(v["tokens"]) for v in manifest["sources"].values())
    failures = []
    if size % 2:
        failures.append("odd byte count")
    if tokens_from_bytes != int(manifest["tokens"]):
        failures.append(f"byte tokens {tokens_from_bytes} != manifest "
                        f"{manifest['tokens']}")
    if source_sum != int(manifest["tokens"]):
        failures.append(f"source sum {source_sum} != manifest "
                        f"{manifest['tokens']}")
    for name, stat in manifest["sources"].items():
        if int(stat["tokens"]) <= 0:
            failures.append(f"source {name} has no tokens")
    report = {
        "dir": str(out),
        "bytes": size,
        "tokens_from_bytes": tokens_from_bytes,
        "manifest_tokens": manifest["tokens"],
        "source_sum": source_sum,
        "sources": {k: v["tokens"] for k, v in manifest["sources"].items()},
        "failures": failures,
    }
    print(json.dumps(report, indent=2))
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
