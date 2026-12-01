"""Download the v4 checkpoint safely, verify it, then optionally destroy.

This replaces the download half of ``launch_pretrain.py`` for a job that is
already running. It never deletes local data, retries scp, compares the remote
and local byte counts, records a SHA-256, and only destroys the instance after
the verified download (when ``--destroy`` is explicit).

Usage:
  python scripts/vastai/finish_v4.py --run-dir dist/vastai/runs/20261201T094314Z --execute
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))

import launch  # noqa: E402


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def last_step(path: Path) -> int | None:
    if not path.is_file():
        return None
    step = None
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            step = int(json.loads(line).get("step"))
        except (json.JSONDecodeError, TypeError, ValueError):
            continue
    return step


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--instance-id", type=int, required=True)
    parser.add_argument("--run-name", default="atom-zero-300m-v4")
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--ssh-host", default="")
    parser.add_argument("--ssh-port", type=int, default=0)
    parser.add_argument("--timeout-hours", type=float, default=6.0)
    parser.add_argument("--poll-seconds", type=int, default=60)
    parser.add_argument("--retries", type=int, default=4)
    parser.add_argument("--destroy", action="store_true")
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--key-file",
                        default=str(Path.home() / "Desktop" / "vastai.txt"))
    args = parser.parse_args()

    run_dir = (ROOT / args.run_dir if not Path(args.run_dir).is_absolute()
               else Path(args.run_dir))
    local = run_dir / args.run_name
    key = launch.read_key(Path(args.key_file))
    if args.ssh_host:
        user, host, port = "root", args.ssh_host, args.ssh_port or 22
    else:
        user, host, port = launch.ssh_target(args.instance_id, key)
    ssh = launch.ssh_base(user, host, port)
    remote_model = f"/workspace/out/checkpoints/{args.run_name}/model.pt"
    remote_log = f"/workspace/out/checkpoints/{args.run_name}/train_log.jsonl"
    plan = {"instance_id": args.instance_id, "run_dir": str(run_dir),
            "remote_model": remote_model, "ssh": f"{user}@{host}:{port}",
            "destroy": args.destroy, "execute": args.execute}
    print(json.dumps(plan, indent=2), flush=True)
    if not args.execute:
        print("dry run; add --execute to wait and download", flush=True)
        return 0

    deadline = time.time() + args.timeout_hours * 3600
    remote_size = 0
    while time.time() < deadline:
        state = launch.remote(
            ssh,
            f"if [ -f /workspace/out/FAILED ]; then echo FAILED; fi; "
            f"if [ -f {remote_model} ]; then echo SAVED; "
            f"stat -c %s {remote_model}; fi; "
            f"if grep -q '=== done' /workspace/out/job.log 2>/dev/null; "
            f"then echo DONE; fi; "
            f"pgrep -af '[p]retrain_300m.sh' >/dev/null && echo RUNNING || true; "
            f"tail -n 1 {remote_log} 2>/dev/null || true",
            check=False).strip()
        print(json.dumps({"at": now(), "state": state[-300:]}), flush=True)
        if state.startswith("FAILED"):
            print("remote job reported FAILED; keeping the instance for "
                  "inspection", flush=True)
            return 2
        lines = state.splitlines()
        if "SAVED" in lines:
            for index, line in enumerate(lines):
                if line.strip() == "SAVED" and index + 1 < len(lines):
                    try:
                        remote_size = int(lines[index + 1].strip())
                    except ValueError:
                        remote_size = 0
                    break
            if remote_size > 1_000_000_000 and (
                    "DONE" in lines or "RUNNING" not in lines):
                break
        time.sleep(max(10, args.poll_seconds))
    else:
        print("timed out waiting for a completed checkpoint; instance kept",
              flush=True)
        return 3

    local.mkdir(parents=True, exist_ok=True)
    for attempt in range(1, args.retries + 1):
        print(json.dumps({"download_attempt": attempt,
                          "remote_size": remote_size}), flush=True)
        proc = subprocess.run(
            [*launch.scp_base(port), "-C",
             f"{user}@{host}:{remote_model}", str(local / "model.pt")])
        if proc.returncode == 0 and (local / "model.pt").is_file():
            size = (local / "model.pt").stat().st_size
            if size == remote_size:
                break
            print(json.dumps({"size_mismatch": True, "local": size,
                              "remote": remote_size}), flush=True)
        time.sleep(30)
    else:
        print("download failed after retries; instance kept", flush=True)
        return 4

    for source, target in (
            (remote_log, local / "train_log.jsonl"),
            ("/workspace/out/job.log", run_dir / "job.log")):
        subprocess.run([*launch.scp_base(port), f"{user}@{host}:{source}",
                        str(target)], check=False)

    digest = sha256(local / "model.pt")
    summary = {
        "instance_id": args.instance_id, "ok": True,
        "bytes": (local / "model.pt").stat().st_size,
        "sha256": digest, "steps": last_step(local / "train_log.jsonl"),
        "remote_size": remote_size, "downloaded_at": now(),
        "verified": True,
    }
    tmp = run_dir / "summary.json.tmp"
    tmp.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    tmp.replace(run_dir / "summary.json")
    print(json.dumps(summary, indent=2), flush=True)
    if args.destroy:
        launch.destroy(args.instance_id, key)
    else:
        print(json.dumps({"instance_kept": args.instance_id}), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
