"""Verify and repair the ModelScope sharded 3.1.0 model file.

The first 3.1.0 upload was interrupted while retrying slow parts, leaving a
mix of 3.0 and 3.1 part blobs. This tool scans every local part against the
remote blob (sha256), then re-uploads only the mismatched parts and verifies
them again.

Usage:
  python research/ms_repair_parts.py --scan
  python research/ms_repair_parts.py --repair
"""
from __future__ import annotations

import argparse
import hashlib
import json
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOKENS = Path(r"C:\Users\biris\Desktop\tokenlar.txt")
REPO = "byjameson/atom-zero-1.5b"
SHARDS = ROOT / "tmp/ms_shards_3.1.0"
REPORT = ROOT / "tmp/ms_parts_report.json"
BASE = f"https://modelscope.cn/models/{REPO}/resolve/master/"


def token() -> str:
    for line in TOKENS.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.lower().startswith("modelscope") and ":" in line:
            return line.split(":", 1)[1].strip()
    raise SystemExit("no modelscope token")


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def remote_bytes(name: str) -> bytes:
    last = None
    for attempt in range(4):
        try:
            url = BASE + name + f"?v={int(time.time())}"
            with urllib.request.urlopen(url, timeout=120) as response:
                return response.read()
        except Exception as exc:
            last = exc
            time.sleep(2 + attempt * 2)
    raise RuntimeError(f"{name}: {last}")


def scan_part(path: Path) -> tuple[str, bool, int]:
    local = digest(path.read_bytes())
    data = remote_bytes(path.name)
    return path.name, digest(data) == local, len(data)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scan", action="store_true")
    parser.add_argument("--repair", action="store_true")
    parser.add_argument("--workers", type=int, default=12)
    args = parser.parse_args()
    parts = sorted(SHARDS.glob("model.safetensors.part*"))
    if not parts:
        raise SystemExit("no local parts")
    if args.repair and not REPORT.exists():
        raise SystemExit("run --scan first")

    if args.scan:
        bad, sizes = [], {}
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            futures = {pool.submit(scan_part, p): p for p in parts}
            for done, future in enumerate(as_completed(futures), 1):
                name, ok, size = future.result()
                sizes[name] = size
                if not ok:
                    bad.append(name)
                if done % 25 == 0:
                    print(f"[scan] {done}/{len(parts)} mismatches={len(bad)}",
                          flush=True)
        payload = {"parts": len(parts), "mismatches": sorted(bad),
                   "remote_sizes": sizes}
        REPORT.write_text(json.dumps(payload, indent=2) + "\n",
                          encoding="utf-8")
        print(json.dumps({"parts": len(parts), "mismatches": len(bad),
                          "names": sorted(bad)[:20]}, indent=2))
        return 0 if not bad else 2

    if args.repair:
        report = json.loads(REPORT.read_text(encoding="utf-8"))
        from modelscope_hub.api import HubApi
        api = HubApi(token=token())
        bad = report["mismatches"]
        print(f"[repair] {len(bad)} parts", flush=True)

        def upload(name: str) -> tuple[str, bool]:
            from modelscope_hub.api import HubApi as _Api
            client = _Api(token=token())
            path = SHARDS / name
            for attempt in range(4):
                try:
                    client.upload_file(
                        repo_id=REPO, repo_type="model",
                        path_or_fileobj=str(path), path_in_repo=name,
                        commit_message=f"release: Atom Zero 3.1.0 {name}",
                        disable_tqdm=True)
                    data = remote_bytes(name)
                    return name, digest(data) == digest(path.read_bytes())
                except Exception as exc:
                    print(f"[repair] retry {name} {attempt + 1}: "
                          f"{type(exc).__name__}: {str(exc)[:120]}", flush=True)
                    time.sleep(3)
            return name, False

        still = []
        with ThreadPoolExecutor(max_workers=6) as pool:
            futures = {pool.submit(upload, name): name for name in bad}
            for done, future in enumerate(as_completed(futures), 1):
                name, ok = future.result()
                if not ok:
                    still.append(name)
                print(f"[repair] {done}/{len(bad)} {name} "
                      f"{'ok' if ok else 'FAILED'}", flush=True)
        report["still_bad"] = sorted(still)
        REPORT.write_text(json.dumps(report, indent=2) + "\n",
                          encoding="utf-8")
        print(json.dumps({"repaired": len(bad) - len(still),
                          "still_bad": len(still)}, indent=2))
        return 0 if not still else 3
    parser.error("choose --scan or --repair")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
