"""Launch the one-time Vast.ai 7B teacher-generation run.

Safety properties:
- dry-run by default; the API key is not even read until ``--execute``
- hard cap of 1 hour and $2 worst-case compute
- refuses if another ``atomzero-`` instance is running
- label is ``atomzero-teacher`` so it is easy to find and audit
- the instance is always destroyed in ``finally``; there is no ``--keep``
- logs and downloaded manifests are content-free (counts and hashes only)

Typical use
-----------
    python scripts/vastai/bundle.py --teacher
    python scripts/vastai/launch_teacher.py --offer-id 62329792 --dph 0.25
    python scripts/vastai/launch_teacher.py --offer-id 62329792 --dph 0.25 --execute

The instance generates 260 answers with Qwen2.5-7B-Instruct, writes the raw
teacher file, optionally runs ``research/build_teacher_mix.py``, downloads
``out/`` and destroys the machine. No model training happens here.
"""
from __future__ import annotations

import argparse
import json
import math
import shlex
import shutil
import subprocess
import sys
import tarfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Sequence

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import estimate_cost, parse_ssh_url, planned_minutes_ok  # noqa: E402

DEFAULT_KEY_FILE = Path.home() / "Desktop" / "vastai.txt"
DEFAULT_IMAGE = "pytorch/pytorch:2.5.1-cuda12.4-cudnn9-runtime"
DEFAULT_BUNDLE = Path("dist/vastai/atomzero-teacher-bundle.tar.gz")
DEFAULT_MODEL = "Qwen/Qwen2.5-7B-Instruct"
DEFAULT_PROMPTS = "data/teacher_benign_7b_v1/prompts_260.jsonl"
DEFAULT_BASE_MIX = "data/mixed_benign_k3/train.jsonl"
LABEL = "atomzero-teacher"
MAX_HOURS = 1.0
MAX_WORST_CASE_USD = 2.0
MIN_PLANNED_MINUTES = 10.0
REMOTE_REPO = "/workspace/atomzero"
REMOTE_OUT = f"{REMOTE_REPO}/out"


def read_key(path: Path) -> str:
    if not path.exists():
        raise SystemExit(f"key file not found: {path}")
    key = path.read_text(encoding="utf-8").strip().splitlines()[0].strip()
    if len(key) < 20:
        raise SystemExit("key file does not look like a single API key")
    return key


def run(args: list[str], *, key: str, check: bool = True, timeout: int = 120) -> str:
    exe = shutil.which("vastai")
    if not exe:
        raise SystemExit("vastai CLI not found. Install: python -m pip install vastai")
    proc = subprocess.run(
        [exe, "--api-key", key, *args],
        capture_output=True, text=True, timeout=timeout,
    )
    if check and proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip()[:400]
        detail = detail.replace(key, "***")
        raise SystemExit(f"vastai {' '.join(args)} failed: {detail}")
    return proc.stdout


def instances(key: str) -> list[dict]:
    raw = run(["show", "instances", "--raw"], key=key)
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return []
    return data if isinstance(data, list) else data.get("instances", [])


def limit_errors(*, max_hours: float, dph: float, planned_minutes: float) -> list[str]:
    """Return human-readable violations of the teacher-job guards."""
    errors: list[str] = []
    if not math.isfinite(max_hours) or max_hours <= 0:
        errors.append("--max-hours must be finite and positive")
    elif max_hours > MAX_HOURS:
        errors.append(f"--max-hours must be <= {MAX_HOURS:.1f}")
    if not math.isfinite(dph) or dph < 0:
        errors.append("--dph must be finite and >= 0")
        return errors
    if not errors:
        cost = estimate_cost(dph, max_hours)
        if cost > MAX_WORST_CASE_USD:
            errors.append(
                f"worst-case estimate ${cost:.2f} exceeds "
                f"${MAX_WORST_CASE_USD:.2f}")
    if not planned_minutes_ok(planned_minutes, minimum=MIN_PLANNED_MINUTES):
        errors.append(
            f"--planned-minutes must be >= {MIN_PLANNED_MINUTES:.0f}")
    return errors


def instance_create_command(args, offer_id: int) -> list[str]:
    """The exact create command, kept pure so tests never call Vast.ai."""
    return [
        "create", "instance", str(offer_id),
        "--image", args.image,
        "--disk", str(args.disk),
        "--ssh", "--direct",
        "--label", LABEL,
        "--onstart-cmd", "sleep infinity",
        "--raw",
    ]


def teacher_env_values(args) -> dict[str, str]:
    return {
        "MODEL": str(args.model),
        "PROMPTS_FILE": str(args.prompts_file),
        "BATCH_SIZE": str(args.batch_size),
        "MAX_NEW_TOKENS": str(args.max_new_tokens),
        "SEED": str(args.seed),
        "BASE_MIX": str(args.base_k3 or ""),
        "HF_HUB_DISABLE_XET": "1",
    }


def build_teacher_env(args) -> str:
    """Shell prefix that configures teacher_job.sh on the remote box."""
    return " ".join(
        f"{name}={shlex.quote(value)}"
        for name, value in teacher_env_values(args).items()
    ) + " "


def detached_start_command() -> str:
    # A plain nohup leaks the SSH channel's extra fds, so use a fully detached
    # session with close_fds=True; the command returns immediately.
    return (
        "python3 -c \"import subprocess; "
        "f=open('/workspace/teacher-job.out','wb'); "
        "subprocess.Popen(['bash','/workspace/atomzero/scripts/vastai/"
        "teacher_job.sh'], "
        "stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT, "
        "start_new_session=True, close_fds=True); print('started')\""
    )


def build_start_command(args) -> str:
    return f"cd /workspace && {build_teacher_env(args)}{detached_start_command()}"


def missing_bundle_members(bundle: Path, required: Sequence[str]) -> list[str]:
    """Return required members absent from the local bundle tarball."""
    try:
        with tarfile.open(bundle, "r:gz") as tar:
            names = {name.replace("\\", "/") for name in tar.getnames()}
    except (OSError, tarfile.TarError) as exc:
        raise SystemExit(f"cannot read bundle {bundle}: {exc}") from exc
    missing: list[str] = []
    for name in required:
        member = str(name).replace("\\", "/")
        while member.startswith("./"):
            member = member[2:]
        if member not in names:
            missing.append(name)
    return missing


def create_instance(args, offer_id: int, key: str) -> int:
    raw = run(instance_create_command(args, offer_id), key=key)
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        payload = {}
    new_id = payload.get("new_contract") or payload.get("id")
    if new_id:
        return int(new_id)
    # Fall back to the newest instance carrying our label.
    mine = [i for i in instances(key) if str(i.get("label", "")).startswith(LABEL)]
    if not mine:
        raise SystemExit(f"instance was created but its id could not be found: {raw[:300]}")
    return int(max(mine, key=lambda i: int(i.get("id", 0)))["id"])


def wait_running(instance_id: int, key: str, *, timeout_s: int = 900) -> dict:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        for inst in instances(key):
            if int(inst.get("id", -1)) != instance_id:
                continue
            status = str(inst.get("actual_status") or inst.get("status") or "")
            if status == "running" and inst.get("ssh_host"):
                return inst
            print(f"  status: {status or 'unknown'}", flush=True)
        time.sleep(15)
    raise SystemExit("instance did not become reachable within 15 minutes")


def ssh_target(instance_id: int, key: str) -> tuple[str, str, int]:
    raw = run(["ssh-url", str(instance_id)], key=key).strip().strip('"')
    return parse_ssh_url(raw)


def ssh_base(user: str, host: str, port: int) -> list[str]:
    return [
        # -T/-n: never allocate a tty and never hold the channel open on stdin.
        "ssh", "-T", "-n", "-p", str(port),
        "-o", "BatchMode=yes",
        "-o", "StrictHostKeyChecking=accept-new",
        "-o", "ConnectTimeout=20",
        "-o", "ServerAliveInterval=30",
        f"{user}@{host}",
    ]


def scp_base(port: int) -> list[str]:
    return [
        "scp", "-P", str(port),
        "-o", "StrictHostKeyChecking=accept-new",
        "-o", "ConnectTimeout=20",
    ]


def wait_ssh_ready(ssh: list[str], *, timeout_s: int = 600) -> None:
    """Wait until the SSH proxy accepts a command, not just until a host is assigned."""
    deadline = time.time() + timeout_s
    last = ""
    while time.time() < deadline:
        proc = subprocess.run(
            [*ssh, "echo READY"], capture_output=True, text=True, timeout=40
        )
        if proc.returncode == 0 and "READY" in proc.stdout:
            return
        last = (proc.stderr or proc.stdout or "").strip()[-200:]
        print(f"  ssh not ready: {last}", flush=True)
        time.sleep(15)
    raise SystemExit(f"SSH did not become ready: {last}")


def remote(ssh: list[str], command: str, *, timeout: int = 120, check: bool = True) -> str:
    proc = subprocess.run([*ssh, command], capture_output=True, text=True, timeout=timeout)
    if check and proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip()[:400]
        raise SystemExit(f"remote command failed: {command}\n{detail}")
    return proc.stdout


def destroy(instance_id: int, key: str) -> None:
    print(f"destroying instance {instance_id}...", flush=True)
    run(["destroy", "instance", str(instance_id), "-y"], key=key, check=False)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Vast.ai 7B teacher runner")
    parser.add_argument("--key-file", default=str(DEFAULT_KEY_FILE))
    parser.add_argument("--bundle", default=str(DEFAULT_BUNDLE))
    parser.add_argument("--offer-id", type=int, default=0)
    parser.add_argument("--dph", type=float, default=0.25,
                        help="offer price per hour, used for the estimate")
    parser.add_argument("--image", default=DEFAULT_IMAGE)
    parser.add_argument("--disk", type=int, default=50)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--prompts-file", default=DEFAULT_PROMPTS)
    parser.add_argument("--base-k3", default=DEFAULT_BASE_MIX,
                        help="K3 mix to update; pass '' or --no-mix to skip")
    parser.add_argument("--no-mix", action="store_true",
                        help="only generate teacher answers; skip build_teacher_mix.py")
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--max-new-tokens", type=int, default=96)
    parser.add_argument("--seed", type=int, default=41)
    parser.add_argument("--max-hours", type=float, default=MAX_HOURS)
    parser.add_argument("--planned-minutes", type=float, default=30.0)
    parser.add_argument("--poll-seconds", type=int, default=30)
    parser.add_argument("--execute", action="store_true",
                        help="actually rent. Without it this is a dry run.")
    parser.add_argument("--out-root", default="dist/vastai/runs")
    parser.add_argument("--allow-concurrent", action="store_true",
                        help="allow a separate teacher instance while a "
                             "training instance is running")
    args = parser.parse_args(argv)

    errors = limit_errors(
        max_hours=args.max_hours, dph=args.dph,
        planned_minutes=args.planned_minutes)
    if args.batch_size < 1:
        errors.append("--batch-size must be positive")
    if args.max_new_tokens < 1:
        errors.append("--max-new-tokens must be positive")
    if args.disk < 20:
        errors.append("--disk must be at least 20 GB")
    if args.poll_seconds < 5:
        errors.append("--poll-seconds must be at least 5")
    if args.no_mix:
        args.base_k3 = ""
    elif args.base_k3:
        args.base_k3 = str(args.base_k3)
    if errors:
        raise SystemExit("; ".join(errors))

    bundle = Path(args.bundle)
    required = [str(args.prompts_file)]
    if args.base_k3:
        required.append(str(args.base_k3))

    if not args.execute:
        cost = estimate_cost(args.dph, args.max_hours)
        print("DRY RUN - nothing will be rented and the API key is not read")
        print(f"  bundle:          {bundle}")
        print(f"  offer:           {args.offer_id or '<required with --execute>'}")
        print(f"  label:           {LABEL}")
        print(f"  image:           {args.image}")
        print(f"  disk:            {args.disk} GB")
        print(f"  model:           {args.model}")
        print(f"  prompts:         {args.prompts_file}")
        print(f"  base mix:        {args.base_k3 or 'none'}")
        print(f"  batch/tokens:    {args.batch_size} / {args.max_new_tokens}")
        print(f"  seed:            {args.seed}")
        print(f"  max hours:       {args.max_hours:.1f} at ${args.dph:.2f}/hr")
        print(f"  worst-case cost: ${cost:.2f} (compute only)")
        print(f"  planned minutes: {args.planned_minutes:.0f}")
        if bundle.exists():
            missing = missing_bundle_members(bundle, required)
            if missing:
                print("  bundle check:    MISSING teacher data; rebuild with "
                      "python scripts/vastai/bundle.py --teacher")
            else:
                print("  bundle check:    teacher data present")
        else:
            print("  WARNING: bundle missing; run python scripts/vastai/bundle.py --teacher")
        print()
        print("add --execute to rent and run; the instance is destroyed automatically")
        return 0

    if not args.offer_id:
        raise SystemExit("--offer-id is required with --execute")
    if not bundle.exists():
        raise SystemExit(
            f"bundle not found: {bundle} "
            "(run python scripts/vastai/bundle.py --teacher)")
    missing = missing_bundle_members(bundle, required)
    if missing:
        raise SystemExit(
            "bundle is missing teacher data: "
            + ", ".join(missing)
            + "; rebuild with python scripts/vastai/bundle.py --teacher")
    if not Path(args.prompts_file).is_file():
        raise SystemExit(f"prompts file not found: {args.prompts_file}")
    if args.base_k3 and not Path(args.base_k3).is_file():
        raise SystemExit(f"base K3 file not found: {args.base_k3}")

    key = read_key(Path(args.key_file))
    running = [i for i in instances(key) if str(i.get("label", "")).startswith("atomzero-")]
    teacher_running = [i for i in running
                       if str(i.get("label", "")).startswith(LABEL)]
    if teacher_running or (running and not args.allow_concurrent):
        ids = ", ".join(str(i.get("id")) for i in (teacher_running or running))
        raise SystemExit(f"atomzero instances already running: {ids}; destroy them first")

    instance_id = 0
    started = time.time()
    run_dir = Path(args.out_root) / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_dir.mkdir(parents=True, exist_ok=True)
    ok = False
    try:
        print(f"creating teacher instance from offer {args.offer_id}...", flush=True)
        instance_id = create_instance(args, args.offer_id, key)
        print(f"instance id: {instance_id}", flush=True)
        wait_running(instance_id, key)
        user, host, port = ssh_target(instance_id, key)
        print(f"ssh: {user}@{host}:{port}", flush=True)

        ssh = ssh_base(user, host, port)
        print("waiting for SSH...", flush=True)
        wait_ssh_ready(ssh)
        remote(ssh, f"mkdir -p {REMOTE_REPO}")
        print("uploading bundle...", flush=True)
        subprocess.run(
            [*scp_base(port), str(bundle), f"{user}@{host}:/workspace/atomzero-bundle.tar.gz"],
            check=True,
        )
        remote(
            ssh,
            f"tar -xzf /workspace/atomzero-bundle.tar.gz -C {REMOTE_REPO}",
            timeout=300,
        )
        remote(ssh, build_start_command(args), timeout=60)

        # Give the detached process time to write its first log line. Do not
        # abort on a weak pgrep/log heuristic: the job can be inside pip or
        # model loading, and the poll loop below already detects DONE/FAILED/
        # CRASHED. A false negative here would destroy a healthy instance.
        time.sleep(15)
        check = remote(
            ssh,
            "pgrep -af '[t]eacher_job.sh' | head -n 2; "
            f"test -f {REMOTE_OUT}/job.log && tail -n 2 {REMOTE_OUT}/job.log || true",
            check=False,
        ).strip()
        print(f"job start state: {check[:300]}", flush=True)
        print("polling...", flush=True)

        deadline = started + args.max_hours * 3600
        last_log = ""
        while time.time() < deadline:
            time.sleep(args.poll_seconds)
            state = remote(
                ssh,
                f"if [ -f {REMOTE_OUT}/DONE ]; then echo DONE; "
                f"elif [ -f {REMOTE_OUT}/FAILED ]; then echo FAILED; "
                "elif pgrep -f '[t]eacher_job.sh' >/dev/null; then echo RUNNING; "
                "else echo CRASHED; fi; "
                f"tail -n 2 {REMOTE_OUT}/job.log 2>/dev/null | tr '\\n' ' '",
                check=False,
            )
            state = state.strip()
            if state != last_log:
                print(f"  {state[:300]}", flush=True)
                last_log = state
            first = state.splitlines()[0].strip() if state else ""
            if first == "DONE":
                ok = True
                break
            if first in ("FAILED", "CRASHED"):
                print(f"job stopped: {first}", flush=True)
                break

        print("downloading out/...", flush=True)
        subprocess.run(
            [*scp_base(port), "-r", f"{user}@{host}:{REMOTE_OUT}", str(run_dir)],
            check=False,
        )
        print(f"results: {run_dir}")
        if not ok:
            print("job did not report DONE", flush=True)
    finally:
        elapsed_h = (time.time() - started) / 3600.0
        print(f"elapsed {elapsed_h:.2f} h, estimated compute ${estimate_cost(args.dph, elapsed_h):.2f}")
        if instance_id:
            destroy(instance_id, key)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
