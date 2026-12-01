"""Wait for corpus v4, verify it, then launch the 300M continuation run.

This is a one-shot supervisor for the Vast job: it refuses to launch unless the
manifest reports at least 1.5B tokens and the byte count matches tokens.bin.
The launcher it calls destroys the instance in `finally`.
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CORPUS = ROOT / "data/scratch_corpus_v4/tokens.bin"
MANIFEST = ROOT / "data/scratch_corpus_v4/manifest.json"
TARGET = 1_500_000_000
POLL_SECONDS = 60
MAX_WAIT_SECONDS = 4 * 3600


def main() -> int:
    started = time.time()
    while time.time() - started < MAX_WAIT_SECONDS:
        if MANIFEST.exists() and CORPUS.exists():
            try:
                data = json.loads(MANIFEST.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                data = {}
            tokens = int(data.get("tokens", 0) or 0)
            size = CORPUS.stat().st_size
            if tokens >= TARGET and int(data.get("bytes", -1)) == size:
                print(json.dumps({"corpus_ok": True, "tokens": tokens,
                                  "bytes": size}), flush=True)
                subprocess.run([sys.executable,
                                str(ROOT / "scripts/vastai/bundle.py")],
                               check=True)
                cmd = [
                    sys.executable,
                    str(ROOT / "scripts/vastai/launch_pretrain.py"),
                    "--offer-id", "63437605",
                    "--dph", "0.6543",
                    "--corpus", str(CORPUS),
                    "--init", str(ROOT / "dist/vastai/manual/"
                                  "atom-zero-300m-pilot/model.pt"),
                    "--run-name", "atom-zero-300m-v4",
                    "--steps", "45776",
                    "--batch", "8",
                    "--grad-accum", "8",
                    "--lr", "1e-4",
                    "--max-hours", "13.7",
                    "--disk", "55",
                    "--execute",
                ]
                return subprocess.call(cmd, cwd=ROOT)
        print(json.dumps({"waiting": True,
                          "tokens": int(data.get("tokens", 0) or 0)
                          if MANIFEST.exists() else 0}), flush=True)
        time.sleep(POLL_SECONDS)
    raise SystemExit("corpus v4 did not reach 1.5B tokens in time")


if __name__ == "__main__":
    raise SystemExit(main())
