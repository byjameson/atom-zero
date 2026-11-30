"""Verify that the public Atom Zero release surfaces agree on a version.

    python scripts/verify_release.py --version 0.1.8
    python scripts/verify_release.py --version 0.1.8 --devto-url https://...

Public endpoints only; no tokens are required.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PYPI_PACKAGE = "atomzero"
HF_REPO = "byjameson/atom-zero-63m-balanced"
MODELSCOPE_REPO = "byjameson/atom-zero-63m-balanced"
GITHUB_REPO = "byjameson/atom-zero"


def fetch(url: str) -> str:
    request = urllib.request.Request(
        url, headers={"User-Agent": "atomzero-release-check"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8", "replace")


def check(ok: bool, label: str, detail: str) -> bool:
    print(f"[{'OK' if ok else 'FAIL'}] {label}: {detail}")
    return ok


def version_from_pyproject() -> str:
    import tomllib
    data = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    return data["project"]["version"]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", default=version_from_pyproject())
    parser.add_argument("--devto-url", default="")
    parser.add_argument("--hf-repo", default=HF_REPO)
    parser.add_argument("--modelscope-repo", default=MODELSCOPE_REPO)
    parser.add_argument("--require-manifest", action="store_true",
                        help="require release_manifest.json on the HF repo")
    parser.add_argument("--require-weights", action="store_true",
                        help="check that a model weights file is served")
    parser.add_argument("--weights-file", default="model.safetensors",
                        help="weights filename checked by --require-weights")
    parser.add_argument("--min-weights-bytes", type=int, default=1_000_000_000,
                        help="minimum size for --require-weights")
    parser.add_argument("--extra-hf-repo", action="append", default=[],
                        help="additional HF repo whose card must mention the "
                             "version (repeatable)")
    parser.add_argument("--skip-modelscope", action="store_true",
                        help="report ModelScope as an intentional skip (user rule)")
    args = parser.parse_args(argv)
    version = args.version
    expected = f"v{version}"
    failures = 0

    # PyPI
    try:
        data = json.loads(fetch(
            f"https://pypi.org/pypi/{PYPI_PACKAGE}/{version}/json"))
        info = data["info"]
        description = info.get("description") or ""
        failures += not check(info.get("version") == version, "PyPI version", info.get("version", "?"))
        failures += not check("stream-finetune" not in description, "PyPI old links", "clean")
        failures += not check("atomzero-doctor" in description or version < "0.1.8", "PyPI doctor", "documented")
    except Exception as exc:
        failures += 1
        print(f"[FAIL] PyPI: {exc}")

    # Hugging Face
    try:
        text = fetch(f"https://huggingface.co/{args.hf_repo}/raw/main/README.md")
        failures += not check(version in text, "HF card version", version)
        failures += not check("stream-finetune" not in text, "HF old links", "clean")
        if args.require_manifest:
            manifest = json.loads(fetch(
                f"https://huggingface.co/{args.hf_repo}/raw/main/"
                "release_manifest.json"))
            failures += not check(manifest.get("version") == version,
                                  "HF manifest version",
                                  str(manifest.get("version", "?")))
            failures += not check(bool(manifest.get("files")),
                                  "HF manifest files",
                                  str(len(manifest.get("files", {}))))
        if args.require_weights:
            request = urllib.request.Request(
                f"https://huggingface.co/{args.hf_repo}/resolve/main/"
                f"{args.weights_file}", method="HEAD",
                headers={"User-Agent": "atomzero-release-check"})
            with urllib.request.urlopen(request, timeout=60) as response:
                size = int(response.headers.get("Content-Length") or 0)
            failures += not check(size > args.min_weights_bytes,
                                  "HF weights size",
                                  f"{size} bytes")
    except Exception as exc:
        failures += 1
        print(f"[FAIL] HF: {exc}")

    for extra in args.extra_hf_repo:
        try:
            text = fetch(f"https://huggingface.co/{extra}/raw/main/README.md")
            failures += not check(version in text,
                                  f"HF card version [{extra}]", version)
        except Exception as exc:
            failures += 1
            print(f"[FAIL] HF [{extra}]: {exc}")

    # ModelScope
    if args.skip_modelscope:
        print(f"[SKIP] ModelScope: skipped for {version} (upload not possible)")
    else:
        try:
            data = json.loads(fetch(
                f"https://modelscope.cn/api/v1/models/{args.modelscope_repo}"))
            text = (data.get("Data") or {}).get("ReadMeContent") or ""
            failures += not check(version in text, "ModelScope card version", version)
            failures += not check("stream-finetune" not in text, "ModelScope old links", "clean")
        except Exception as exc:
            failures += 1
            print(f"[FAIL] ModelScope: {exc}")

    # GitHub release and source
    try:
        release = json.loads(fetch(
            f"https://api.github.com/repos/{GITHUB_REPO}/releases/tags/{expected}"))
        assets = [asset.get("name", "") for asset in release.get("assets", [])]
        failures += not check(expected in release.get("tag_name", ""), "GitHub release", expected)
        failures += not check(
            any(name.endswith(".whl") for name in assets)
            and any(name.endswith(".tar.gz") for name in assets),
            "GitHub assets", ", ".join(assets) or "none")
        readme = fetch(f"https://raw.githubusercontent.com/{GITHUB_REPO}/refs/heads/main/README.md")
        failures += not check(version in readme, "GitHub README version", version)
    except Exception as exc:
        failures += 1
        print(f"[FAIL] GitHub: {exc}")

    if args.devto_url:
        try:
            text = fetch(args.devto_url)
            failures += not check("Atom Zero" in text, "dev.to article", "reachable")
            failures += not check(version in text, "dev.to version", version)
        except Exception as exc:
            failures += 1
            print(f"[FAIL] dev.to: {exc}")

    print(f"summary: {failures} failure(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
