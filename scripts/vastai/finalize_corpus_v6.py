"""Wait for the corpus-v6 build, validate/top-up it, and upload it to HF.

This does not rent a GPU or start training. It prepares the private
``byjameson/atom-zero-corpus-v6`` artifact so the later Vast run can fetch it.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CORPUS = ROOT / "data/scratch_corpus_v6/tokens.bin"
MANIFEST = ROOT / "data/scratch_corpus_v6/manifest.json"
TOKENS = Path(r"C:\Users\biris\Desktop\tokenlar.txt")
REPO = "byjameson/atom-zero-corpus-v6"
TARGET = 6_000_000_000


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def read_token() -> str:
    for line in TOKENS.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.lower().startswith("hugging face"):
            return line.split(":", 1)[1].strip()
    raise SystemExit("no Hugging Face token")


def run(command: list[str]) -> int:
    print(json.dumps({"command": command, "at": now()}), flush=True)
    proc = subprocess.run(command, cwd=ROOT,
                          env={**os.environ,
                               "PYTHONPATH": f"{ROOT};{ROOT / 'src'}",
                               "PYTHONIOENCODING": "utf-8"})
    print(json.dumps({"returncode": proc.returncode, "at": now()}), flush=True)
    return proc.returncode


def wait_for_build(timeout_hours: float) -> dict:
    deadline = time.time() + timeout_hours * 3600
    stable: int | None = None
    while time.time() < deadline:
        if MANIFEST.is_file() and CORPUS.is_file():
            size = CORPUS.stat().st_size
            if size > 1_000_000_000 and size == stable:
                data = json.loads(MANIFEST.read_text(encoding="utf-8"))
                if int(data.get("tokens", 0)) >= 5_800_000_000:
                    print(json.dumps({"build_ready": True, "tokens": data["tokens"],
                                      "bytes": size}), flush=True)
                    return data
            stable = size
        print(json.dumps({"waiting": str(MANIFEST), "at": now()}), flush=True)
        time.sleep(120)
    raise SystemExit(f"corpus v6 did not finish within {timeout_hours} h")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", type=int, default=TARGET)
    parser.add_argument("--timeout-hours", type=float, default=14.0)
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()

    print(json.dumps({"corpus": str(CORPUS), "manifest": str(MANIFEST),
                      "repo": REPO, "target": args.target,
                      "execute": args.execute}, indent=2), flush=True)
    if not args.execute:
        return 0

    wait_for_build(args.timeout_hours)
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    tokens = int(manifest["tokens"])
    if tokens < args.target:
        rc = run([sys.executable, str(ROOT / "research/topup_corpus_v5.py"),
                  "--corpus", str(CORPUS), "--manifest", str(MANIFEST),
                  "--target", str(args.target), "--source", "fineweb_edu"])
        if rc != 0:
            raise SystemExit("top-up failed")
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    rc = run([sys.executable, str(ROOT / "research/validate_corpus.py"),
              "--dir", str(CORPUS.parent)])
    if rc != 0:
        raise SystemExit("validation failed")

    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    digest = hashlib.sha256()
    with CORPUS.open("rb") as handle:
        for chunk in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    digest = digest.hexdigest()
    manifest["sha256"] = digest
    manifest["finalized_at"] = now()
    MANIFEST.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n",
                        encoding="utf-8")

    from huggingface_hub import HfApi
    api = HfApi(token=read_token())
    api.create_repo(REPO, repo_type="dataset", private=True, exist_ok=True)
    uploaded = []
    for name, path in (("manifest.json", MANIFEST), ("tokens.bin", CORPUS)):
        api.upload_file(path_or_fileobj=str(path), path_in_repo=name,
                        repo_id=REPO, repo_type="dataset",
                        commit_message=f"corpus v6: {name} {digest[:12]}")
        uploaded.append([name, path.stat().st_size])
    remote = {item.path: item.size for item in api.get_paths_info(
        REPO, ["manifest.json", "tokens.bin"], repo_type="dataset")}
    report = {
        "repo": REPO, "private": True, "tokens": manifest["tokens"],
        "bytes": manifest["bytes"], "sha256": digest,
        "uploaded": uploaded, "remote": remote,
        "remote_match": all(remote.get(name) == size for name, size in uploaded),
        "finished": now(),
    }
    out = ROOT / "research/results/corpus_v6_finalize.json"
    out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n",
                   encoding="utf-8")
    print(json.dumps(report, indent=2, sort_keys=True), flush=True)
    return 0 if report["remote_match"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
