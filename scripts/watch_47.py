"""Wait for the six 4.7 repair-mix summaries."""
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
REPO = "byjameson/atom-zero-47-results"
INSTANCES = json.loads((ROOT / "tmp" / "vast_46_instances.json").read_text(
    encoding="utf-8"))
ROWS = [item for item in INSTANCES
        if str(item.get("seed", "")).startswith(("r100-", "r48-"))]
IDS = {int(item["instance_id"]): item["seed"] for item in ROWS
       if item.get("ok")}
WANTED = {f"summary_{seed.replace('-', '_')}.json" for seed in IDS.values()}
TIMEOUT_S = 3 * 3600
POLL_S = 120

api = HfApi(token=TOKEN)


def remote_files() -> set[str]:
    try:
        info = api.model_info(REPO)
        return {s.rfilename for s in info.siblings}
    except Exception:
        return set()


def running_ids() -> set[int]:
    proc = subprocess.run(
        ["vastai", "--api-key", VAST_KEY, "show", "instances", "--raw"],
        capture_output=True, text=True)
    if proc.returncode != 0:
        return set(IDS)
    try:
        payload = json.loads(proc.stdout)
    except json.JSONDecodeError:
        return set(IDS)
    rows = payload.get("instances") if isinstance(payload, dict) else payload
    active = set()
    for row in rows:
        instance_id = int(row.get("id") or 0)
        state = str(row.get("actual_status") or "")
        if instance_id in IDS and state in ("running", "loading",
                                            "creating", "scheduling"):
            active.add(instance_id)
    return active


def main() -> int:
    print("watching", sorted(WANTED), "instances", sorted(IDS), flush=True)
    start = time.time()
    last = None
    while True:
        present = WANTED & remote_files()
        active = running_ids()
        if (sorted(present), sorted(active)) != last:
            print("present", sorted(present), "active", sorted(active),
                  flush=True)
            last = (sorted(present), sorted(active))
        if present == WANTED:
            print("ALL_47_SUMMARIES_READY", flush=True)
            for name in sorted(WANTED):
                path = hf_hub_download(REPO, name, repo_type="model",
                                       local_dir=str(ROOT / "tmp" /
                                                      "watch_47"),
                                       token=TOKEN, force_download=True)
                data = json.loads(Path(path).read_text(encoding="utf-8"))
                print(name, json.dumps(data), flush=True)
            return 0
        if not active:
            print("NO_ACTIVE_INSTANCES present", sorted(present), flush=True)
            return 1
        if time.time() - start > TIMEOUT_S:
            print("TIMEOUT present", sorted(present), flush=True)
            return 2
        time.sleep(POLL_S)


if __name__ == "__main__":
    raise SystemExit(main())
