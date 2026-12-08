"""Delete Vast instances whose job status is already on HF.

This is the fast safety net for a failed in-instance ``vastai destroy`` call.
It polls the HF job status file and deletes a matching ``atom-zero*`` Vast
instance as soon as the job says ``ok`` or ``failed``. No 6-hour wait.

Dry-run:
    python scripts/reap_finished_jobs.py
Apply:
    python scripts/reap_finished_jobs.py --apply
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

from huggingface_hub import HfApi, hf_hub_download

STATUS_REPO = "byjameson/atom-zero-6b-v6-ms-vast"
STATUS_FILE = "jobs/job_status.json"


def _hf_token() -> str:
    for line in (Path.home() / "Desktop" / "tokenlar.txt").read_text(
            encoding="utf-8", errors="replace").splitlines():
        if line.lower().strip().startswith("hugging face"):
            return line.split(":", 1)[1].strip()
    raise SystemExit("missing HF token")


def _vast_key() -> str:
    path = Path.home() / ".config" / "vastai" / "vast_api_key"
    return path.read_text(encoding="utf-8").strip()


def load_status(token: str) -> dict:
    path = hf_hub_download(
        STATUS_REPO, STATUS_FILE, repo_type="model", token=token,
        force_download=True)
    return json.loads(Path(path).read_text(encoding="utf-8"))


def list_vast() -> list[dict]:
    result = subprocess.run(
        ["vastai", "show", "instances", "--raw"],
        text=True, capture_output=True)
    if result.returncode != 0:
        return []
    try:
        return json.loads(result.stdout or "[]")
    except json.JSONDecodeError:
        return []


def select_finished(rows: list[dict], status: dict, max_age_s: float,
                    now: float | None = None) -> list[dict]:
    now = time.time() if now is None else now
    instance_id = str(status.get("instance_id", ""))
    finished = float(status.get("finished_epoch", 0) or 0)
    if status.get("status") not in ("ok", "failed"):
        return []
    if not instance_id or (now - finished) > max_age_s:
        return []
    return [row for row in rows
            if str(row.get("id")) == instance_id
            and str(row.get("label", "")).startswith("atom-zero")]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--max-age-minutes", type=float, default=180)
    args = parser.parse_args(argv)

    token = _hf_token()
    key = _vast_key()
    status = load_status(token)
    rows = list_vast()
    finished = select_finished(
        rows, status, args.max_age_minutes * 60)
    print(f"status={status.get('status')} instance={status.get('instance_id')} "
          f"vast_instances={len(rows)} finished={len(finished)}")
    if not finished:
        return 0
    for row in finished:
        print("DELETE", row.get("id"), row.get("label"),
              row.get("actual_status"))
        if args.apply:
            subprocess.run(
                ["vastai", "destroy", "instance", str(row["id"]), "-y",
                 "--api-key", key], check=False)
            print("DELETED", row.get("id"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
