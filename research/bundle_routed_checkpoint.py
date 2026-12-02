"""Bundle a base and an echo checkpoint into one self-contained router model.pt."""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parents[1]


def _portable(path: str) -> str:
    """Keep released configs free of absolute local checkpoint paths."""
    try:
        return str((ROOT / path).resolve().relative_to(ROOT)).replace("\\", "/")
    except ValueError:
        return str(path).replace("\\", "/")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", required=True)
    parser.add_argument("--echo", required=True)
    parser.add_argument("--base-dtype", default="",
                        choices=["", "fp32", "bf16"])
    parser.add_argument("--echo-dtype", default="",
                        choices=["", "fp32", "bf16"])
    parser.add_argument("--content", default="")
    parser.add_argument("--content-dtype", default="",
                        choices=["", "fp32", "bf16"])
    parser.add_argument("--identity", default="")
    parser.add_argument("--identity-dtype", default="",
                        choices=["", "fp32", "bf16"])
    parser.add_argument("--out", required=True)
    parser.add_argument("--version", required=True)
    args = parser.parse_args()

    base = torch.load(ROOT / args.base / "model.pt", map_location="cpu",
                      weights_only=False)
    echo = torch.load(ROOT / args.echo / "model.pt", map_location="cpu",
                      weights_only=False)
    content = None
    if args.content:
        content = torch.load(ROOT / args.content / "model.pt",
                             map_location="cpu", weights_only=False)
    identity = None
    if args.identity:
        identity = torch.load(ROOT / args.identity / "model.pt",
                              map_location="cpu", weights_only=False)
    if base["state"].keys() != echo["state"].keys():
        raise SystemExit("base and echo tensor names differ")
    if content is not None and base["state"].keys() != content["state"].keys():
        raise SystemExit("base and content tensor names differ")
    if identity is not None and base["state"].keys() != identity["state"].keys():
        raise SystemExit("base and identity tensor names differ")
    config = dict(echo.get("config") or {})
    routed = content is not None or identity is not None
    if identity is not None and content is not None:
        mode = "content_identity_base_benign_echo"
    elif identity is not None:
        mode = "identity_base_benign_echo"
    elif content is not None:
        mode = "content_copy_base_benign_echo"
    else:
        mode = "safety_factual_base_benign_echo"
    router = {
        "mode": mode,
        "version": args.version,
        "base": _portable(args.base),
        "echo": _portable(args.echo),
    }
    if args.base_dtype and args.base_dtype != "fp32":
        router["base_dtype"] = args.base_dtype
    if args.echo_dtype and args.echo_dtype != "fp32":
        router["echo_dtype"] = args.echo_dtype
    if content is not None:
        router["content"] = _portable(args.content)
        if args.content_dtype and args.content_dtype != "fp32":
            router["content_dtype"] = args.content_dtype
    if identity is not None:
        router["identity"] = _portable(args.identity)
        if args.identity_dtype and args.identity_dtype != "fp32":
            router["identity_dtype"] = args.identity_dtype
    config["router"] = router
    payload = {
        "config": config,
        "state": echo["state"],
        "base_state": base["state"],
        "router": router,
        "research": {"merge": router},
    }
    if content is not None:
        payload["content_state"] = content["state"]
    if identity is not None:
        payload["identity_state"] = identity["state"]
    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    torch.save(payload, out / "model.pt")
    for name in ("chat_en_bpe8k.json",):
        source = ROOT / args.echo / name
        if source.is_file():
            shutil.copy2(source, out / name)
    (out / "config.json").write_text(
        json.dumps(config, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (out / "router.json").write_text(
        json.dumps(router, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(out), "version": args.version,
                      "bytes": (out / "model.pt").stat().st_size,
                      "files": sorted(p.name for p in out.iterdir())},
                     indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
