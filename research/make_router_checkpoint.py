"""Create a router checkpoint directory from a base and an echo checkpoint."""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", required=True)
    parser.add_argument("--echo", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--version", required=True)
    args = parser.parse_args()

    echo = ROOT / args.echo
    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    spec = {
        "mode": "safety_factual_base_benign_echo",
        "base": args.base,
        "echo": args.echo,
        "version": args.version,
    }
    (out / "router.json").write_text(
        json.dumps(spec, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    for name in ("chat_en_bpe8k.json", "config.json"):
        source = echo / name
        if source.is_file():
            shutil.copy2(source, out / name)
    print(json.dumps({"out": str(out), "router": spec,
                      "files": sorted(p.name for p in out.iterdir())},
                     indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
