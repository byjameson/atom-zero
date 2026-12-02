"""Stage the 300M checkpoint for a Hugging Face / ModelScope release."""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--weights", required=True)
    parser.add_argument("--card", default="docs/MODEL_CARD_300M.md")
    parser.add_argument("--out")
    args = parser.parse_args()

    source = (ROOT / args.checkpoint).resolve()
    out = Path(args.out) if args.out else (
        ROOT / f"dist/hf/atom-zero-300m-{args.version}")
    out.mkdir(parents=True, exist_ok=True)
    for name in ("model.pt", "chat_en_bpe8k.json"):
        shutil.copy2(source / name, out / name)
    config = json.loads((source / "config.json").read_text(encoding="utf-8"))
    routed = isinstance(config.get("router"), dict)
    config["version"] = args.version
    config["weights_version"] = args.weights
    config["tier"] = "300m-routed" if routed else "300m-scratch"
    config["product_weights"] = True
    config["research_control"] = False
    config["method"] = "release_stage_routed_v1" if routed else "release_stage_v1"
    runtime = ("atomzero.numeric_router + atomzero.recall_router"
               " + atomzero.identity_router")
    config["runtime_tool"] = ("atomzero.routed + " + runtime) if routed else runtime
    if routed:
        router = config.get("router") or {}
        paths = 2 + int(bool(router.get("content"))) + int(bool(router.get("identity")))
        config["arch"] = "transformer"
        config["bundle"] = {
            "bytes": (source / "model.pt").stat().st_size,
            "paths": paths,
        }
    config.pop("research", None)
    for key in ("optimizer", "scaler", "sampler"):
        config.pop(key, None)
    (out / "config.json").write_text(
        json.dumps(config, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    shutil.copy2(ROOT / args.card, out / "README.md")
    for name in ("LICENSE", "NOTICE"):
        shutil.copy2(ROOT / name, out / name)
    files = sorted(p.name for p in out.iterdir() if p.is_file())
    total = sum((out / name).stat().st_size for name in files)
    print(json.dumps({"out": str(out), "files": files, "bytes": total},
                     indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
