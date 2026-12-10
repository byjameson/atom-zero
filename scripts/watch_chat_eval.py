"""Wait for the Vast holdout11 eval results."""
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
REPO = "byjameson/atom-zero-chat-quality-v4-results"
TIMEOUT_S = 3 * 3600
POLL_S = 120


def latest_instance() -> int:
    path = ROOT / "tmp" / "vast_46_instances.json"
    try:
        rows = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return 0
    ids = [int(row.get("instance_id") or 0) for row in rows
           if row.get("seed") == "chat-eval" and row.get("instance_id")]
    return ids[-1] if ids else 0


INSTANCE = latest_instance()

api = HfApi(token=TOKEN)
EXPECTED = {
    "chat_quality_base_holdout11.json",
    "chat_quality_identity_v3_holdout11.json",
    "chat_quality_v4_s53_holdout11.json",
    "chat_quality_v4_s59_holdout11.json",
    "chat_quality_identity_v3_after_model_holdout11.json",
    "chat_quality_v4_s53_after_model_holdout11.json",
    "chat_quality_v4_s59_after_model_holdout11.json",
}


def remote_files() -> set[str]:
    try:
        info = api.model_info(REPO)
        return {s.rfilename for s in info.siblings}
    except Exception:
        return set()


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
        files = remote_files()
        alive = instance_alive()
        done = "chat_eval_done.json" in files
        state = (sorted(files & EXPECTED), done, alive)
        if state != last:
            print("files", sorted(files), "alive", alive, flush=True)
            last = state
        if done:
            path = hf_hub_download(REPO, "chat_eval_done.json",
                                   repo_type="model",
                                   local_dir=str(ROOT / "tmp" / "chat_eval"),
                                   token=TOKEN, force_download=True)
            print("CHAT_EVAL_DONE", Path(path).read_text(encoding="utf-8"),
                  flush=True)
            return 0
        if not alive:
            print("INSTANCE_GONE files", sorted(files), flush=True)
            if "jobs/job_schat-eval.log" in files:
                path = hf_hub_download(
                    REPO, "jobs/job_schat-eval.log", repo_type="model",
                    local_dir=str(ROOT / "tmp" / "chat_eval"),
                    token=TOKEN, force_download=True)
                print(Path(path).read_text(encoding="utf-8",
                                           errors="replace")[-3000:],
                      flush=True)
            return 1
        if time.time() - start > TIMEOUT_S:
            print("TIMEOUT files", sorted(files), flush=True)
            return 2
        time.sleep(POLL_S)


if __name__ == "__main__":
    raise SystemExit(main())
