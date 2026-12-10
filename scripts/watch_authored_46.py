"""Wait until the three authored 4.6 JSONs contain real examples."""
from __future__ import annotations

import json
import subprocess
import time
from pathlib import Path

from huggingface_hub import HfApi, hf_hub_download

ROOT = Path(__file__).resolve().parents[1]
TOKEN = (ROOT / "tmp" / "hf_token.txt").read_text(
    encoding="utf-8", errors="replace").strip()
VAST_KEY = (Path.home() / "Desktop" / "vastai.txt").read_text(
    encoding="utf-8", errors="replace").strip()
REPO = "byjameson/atom-zero-46-results"
INSTANCE = 65022108
SEEDS = ("13", "17", "23")
TIMEOUT_S = 90 * 60
POLL_S = 120

api = HfApi(token=TOKEN)


def valid(seed: str) -> dict | None:
    name = f"authored_s{seed}.json"
    try:
        info = api.model_info(REPO, files_metadata=True)
        if name not in {s.rfilename for s in info.siblings}:
            return None
        path = hf_hub_download(REPO, name, repo_type="model",
                               local_dir=str(ROOT / "tmp" / "watch_authored"),
                               token=TOKEN, force_download=True)
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return data if int(data.get("examples") or 0) > 0 else None
    except Exception:
        return None


def instance_alive() -> bool:
    proc = subprocess.run(
        ["vastai", "--api-key", VAST_KEY, "show", "instances", "--raw"],
        capture_output=True, text=True)
    if proc.returncode != 0:
        return True
    try:
        payload = json.loads(proc.stdout)
    except json.JSONDecodeError:
        return True
    rows = payload.get("instances") if isinstance(payload, dict) else payload
    for row in rows:
        if int(row.get("id") or 0) == INSTANCE:
            return str(row.get("actual_status")) in (
                "running", "loading", "creating", "scheduling")
    return False


def main() -> int:
    start = time.time()
    last = None
    while True:
        results = {seed: valid(seed) for seed in SEEDS}
        state = {seed: (data["passed"], data["examples"])
                 for seed, data in results.items() if data}
        alive = instance_alive()
        if state != last:
            print("valid", state, "instance_alive", alive, flush=True)
            last = state
        if all(results.values()):
            for seed, data in results.items():
                print("AUTHORED", seed, data["passed"], "/", data["examples"],
                      flush=True)
            return 0
        if not alive:
            print("INSTANCE_GONE", state, flush=True)
            return 1
        if time.time() - start > TIMEOUT_S:
            print("TIMEOUT", state, flush=True)
            return 2
        time.sleep(POLL_S)


if __name__ == "__main__":
    raise SystemExit(main())
