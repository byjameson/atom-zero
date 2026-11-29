"""Smoke-test the HF-only product path: quickstart bridge + chat endpoint."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def post(url: str, payload: dict, timeout: float = 240.0) -> dict:
    data = json.dumps(payload).encode()
    request = urllib.request.Request(
        url, data=data, method="POST",
        headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.load(response)
    except urllib.error.HTTPError as exc:
        print("http error body:", exc.read().decode("utf-8", "replace")[:500])
        raise


def get(url: str, timeout: float = 30.0) -> dict:
    request = urllib.request.Request(
        url, headers={"User-Agent": "atomzero-smoke"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.load(response)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True)
    parser.add_argument("--port", type=int, default=8123)
    parser.add_argument("--prompt",
                        default="Explain what a fuse does in one sentence.")
    args = parser.parse_args()
    docs = ROOT / "data/hf_smoke_demo.db"
    if docs.exists():
        docs.unlink()
    cmd = [
        sys.executable, "-m", "atomzero.quickstart",
        "--tier", "bridge", "--hf-model", args.model,
        "--no-browser", "--no-download", "--host", "127.0.0.1",
        "--port", str(args.port), "--docs", str(docs),
    ]
    env = dict(PYTHONPATH=str(ROOT / "src"))
    process = subprocess.Popen(
        cmd, cwd=ROOT, env={**__import__("os").environ, **env},
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    base = f"http://127.0.0.1:{args.port}"
    try:
        deadline = time.time() + 180
        health = None
        while time.time() < deadline:
            try:
                health = get(f"{base}/health")
                break
            except (urllib.error.URLError, ConnectionError):
                if process.poll() is not None:
                    raise SystemExit("server exited early")
                time.sleep(2)
        if health is None:
            raise SystemExit("server did not become ready")
        print("health:", json.dumps(health)[:300])
        reply = post(f"{base}/v1/chat/completions", {
            "messages": [{"role": "user", "content": args.prompt}],
            "max_tokens": 48,
        })
        text = (reply.get("choices") or [{}])[0].get("message", {}).get(
            "content", "")
        print("reply:", text[:300])
        if not text.strip():
            raise SystemExit("empty reply")
        print(json.dumps({"ok": True, "model": health.get("model")}))
        return 0
    finally:
        process.terminate()
        try:
            process.wait(timeout=15)
        except subprocess.TimeoutExpired:
            process.kill()
        if process.stdout is not None:
            log = process.stdout.read()
            if log:
                print("server log tail:", log[-1500:])
        if docs.exists():
            docs.unlink()


if __name__ == "__main__":
    raise SystemExit(main())
