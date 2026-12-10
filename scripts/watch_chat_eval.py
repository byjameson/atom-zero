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
RESULTS_DIR = ROOT / "research" / "results"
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


DEAD_STATUSES = {"stopped", "exited", "destroyed", "error", "failed"}


def instance_status() -> str:
    """Return the instance status, 'missing', or 'unknown'."""
    proc = subprocess.run(
        ["vastai", "--api-key", VAST_KEY, "show", "instance",
         str(INSTANCE), "--raw"],
        capture_output=True, text=True)
    try:
        payload = json.loads(proc.stdout)
    except json.JSONDecodeError:
        return "unknown"
    if proc.returncode != 0:
        rows = payload.get("instances") if isinstance(payload, dict) else None
        return "missing" if rows is None else "unknown"
    if not isinstance(payload, dict) or not payload:
        return "unknown"
    return str(payload.get("actual_status") or "unknown")


ALIVE_STATUSES = {"created", "scheduling", "loading", "running"}


def main() -> int:
    start = time.time()
    last = None
    seen_alive = False
    unknown_streak = 0
    while True:
        files = remote_files()
        status = instance_status()
        if status in ALIVE_STATUSES:
            seen_alive = True
        unknown_streak = unknown_streak + 1 if status == "unknown" else 0
        dead = seen_alive and (status == "missing" or status in DEAD_STATUSES
                               or unknown_streak >= 2)
        done = "chat_eval_done.json" in files
        state = (sorted(files & EXPECTED), done, status, dead)
        if state != last:
            print("files", sorted(files), "status", status,
                  "seen_alive", seen_alive, flush=True)
            last = state
        if done:
            path = hf_hub_download(REPO, "chat_eval_done.json",
                                   repo_type="model",
                                   local_dir=str(ROOT / "tmp" / "chat_eval"),
                                   token=TOKEN, force_download=True)
            text = Path(path).read_text(encoding="utf-8")
            try:
                finished = int(json.loads(text).get("finished_epoch") or 0)
            except (json.JSONDecodeError, TypeError, ValueError):
                finished = 0
            if finished < start - 600:
                print("STALE_DONE ignored finished", finished,
                      "watcher_start", int(start), flush=True)
            else:
                print("CHAT_EVAL_DONE", text, flush=True)
                RESULTS_DIR.mkdir(parents=True, exist_ok=True)
                missing = []
                for name in sorted(EXPECTED):
                    try:
                        path = hf_hub_download(
                            REPO, name, repo_type="model",
                            local_dir=str(RESULTS_DIR), token=TOKEN,
                            force_download=True)
                        print("downloaded", name, Path(path).stat().st_size,
                              flush=True)
                    except Exception as exc:
                        missing.append((name, str(exc)))
                if missing:
                    print("MISSING_RESULTS", missing, flush=True)
                    return 3
                print("ALL_RESULTS_DOWNLOADED", flush=True)
                return 0
        if dead:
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
            print("TIMEOUT files", sorted(files), "status", status,
                  flush=True)
            return 2
        time.sleep(POLL_S)


if __name__ == "__main__":
    raise SystemExit(main())
