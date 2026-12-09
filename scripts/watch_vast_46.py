"""Wait for the three 4.6 Vast seeds to finish and report what appeared.

Polls the private results repo for summary_s{13,17,23}.json and checks the
Vast instance list. Exits as soon as all three summaries exist, or when none
of the three instances is still running/loading, or after the timeout.
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HF_TOKEN = (ROOT / "tmp" / "hf_token.txt").read_text(
    encoding="utf-8", errors="replace").strip()
VAST_KEY = (Path.home() / "Desktop" / "vastai.txt").read_text(
    encoding="utf-8", errors="replace").strip()
INSTANCES = json.loads((ROOT / "tmp" / "vast_46_instances.json").read_text(
    encoding="utf-8"))
IDS = {int(item["instance_id"]): item["seed"] for item in INSTANCES
       if item.get("ok")}
REPO = "byjameson/atom-zero-46-results"
WANTED = {f"summary_s{seed}.json" for seed in IDS.values()}
TIMEOUT_S = 4 * 3600
POLL_S = 120

from huggingface_hub import HfApi  # noqa: E402

api = HfApi(token=HF_TOKEN)


def remote_files() -> set[str]:
    try:
        info = api.model_info(REPO)
        return {s.rfilename for s in info.siblings}
    except Exception as exc:
        return {f"<error:{type(exc).__name__}>"}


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
    start = time.time()
    last = None
    while True:
        files = remote_files()
        present = WANTED & files
        active = running_ids()
        snapshot = (sorted(present), sorted(active))
        if snapshot != last:
            print("present", sorted(present), "active", sorted(active),
                  flush=True)
            last = snapshot
        if present == WANTED:
            print("ALL_SUMMARIES_READY", sorted(present), flush=True)
            return 0
        if not active:
            print("NO_ACTIVE_INSTANCES present", sorted(present), flush=True)
            return 1
        if time.time() - start > TIMEOUT_S:
            print("TIMEOUT present", sorted(present),
                  "active", sorted(active), flush=True)
            return 2
        time.sleep(POLL_S)


if __name__ == "__main__":
    raise SystemExit(main())
