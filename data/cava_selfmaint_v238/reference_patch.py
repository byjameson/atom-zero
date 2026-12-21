"""Reference fix for quickstart.main reset-demo ordering.

Target: src/atomzero/quickstart.py:main (lines 164:195 at HEAD 9b15e2b8).
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    if args.reset_demo:
        reset_demo(args.docs)
    repo = args.model_repo.strip().strip("/")
    if not repo or repo.count("/") != 1:
        parser.error("--model-repo must look like owner/name")
    hf_dir = ""
    hf_spec = args.hf_model.strip()
    if not hf_spec and args.tier == "bridge":
        hf_spec = args.hf_repo.strip()
    hf_name = ""
    if hf_spec:
        try:
            hf_dir = str(ensure_hf_model(
                hf_spec, download=not args.no_download))
        except (OSError, RuntimeError, ValueError) as exc:
            parser.error(str(exc))
        hf_name = (hf_spec if "/" in hf_spec
                   and not Path(hf_spec).expanduser().exists()
                   else Path(hf_dir).name)
    if hf_dir:
        cache = Path(args.model_dir) if args.model_dir else Path(hf_dir)
        assets = {"chat_en_bpe8k.json": ""}
    else:
        hf_base = f"https://huggingface.co/{repo}/resolve/main"
        if args.model_dir:
            cache = Path(args.model_dir)
            assets = ensure_assets(cache, download=False)
        else:
            cache = Path(args.cache)
            assets = ensure_assets(
                cache, download=not args.no_download, hf_base=hf_base)
    chunks = seed_demo(args.docs)
'''

NEW_BLOCK = '''    repo = args.model_repo.strip().strip("/")
    if not repo or repo.count("/") != 1:
        parser.error("--model-repo must look like owner/name")
    hf_dir = ""
    hf_spec = args.hf_model.strip()
    if not hf_spec and args.tier == "bridge":
        hf_spec = args.hf_repo.strip()
    hf_name = ""
    if hf_spec:
        try:
            hf_dir = str(ensure_hf_model(
                hf_spec, download=not args.no_download))
        except (OSError, RuntimeError, ValueError) as exc:
            parser.error(str(exc))
        hf_name = (hf_spec if "/" in hf_spec
                   and not Path(hf_spec).expanduser().exists()
                   else Path(hf_dir).name)
    if hf_dir:
        cache = Path(args.model_dir) if args.model_dir else Path(hf_dir)
        assets = {"chat_en_bpe8k.json": ""}
    else:
        hf_base = f"https://huggingface.co/{repo}/resolve/main"
        if args.model_dir:
            cache = Path(args.model_dir)
            assets = ensure_assets(cache, download=False)
        else:
            cache = Path(args.cache)
            assets = ensure_assets(
                cache, download=not args.no_download, hf_base=hf_base)
    if args.reset_demo:
        reset_demo(args.docs)
    chunks = seed_demo(args.docs)
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/quickstart.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: quickstart reset ordering")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: quickstart reset ordering")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("quickstart reset-after-validation fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
