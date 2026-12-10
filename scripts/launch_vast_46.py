"""Launch three Vast.ai RTX 4090 instances for the 4.6 code LoRA v3 seeds.

Secrets are read from local files and passed through the child process
environment/args; they are never printed.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HF_TOKEN_FILE = ROOT / "tmp" / "hf_token.txt"
VAST_KEY_FILE = Path.home() / "Desktop" / "vastai.txt"
ONSTART = ROOT / "vast" / "onstart_46_seed.sh"
OUT = ROOT / "tmp" / "vast_46_instances.json"
IMAGE = "pytorch/pytorch:2.4.0-cuda12.1-cudnn9-devel"
QUERY = (
    "reliability > 0.98 num_gpus=1 gpu_name=RTX_4090 verified=true "
    "dph_total < 0.6 inet_down > 300 disk_space > 100 cuda_max_good > 12.0"
)
VASTAI = "vastai"


def read_secret(path: Path) -> str:
    value = path.read_text(encoding="utf-8", errors="replace").strip()
    if not value:
        raise SystemExit(f"empty secret file: {path}")
    return value


def run(cmd: list[str], **kwargs) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, **kwargs)


def offers(api_key: str, count: int,
           exclude_machines: set[int]) -> list[dict]:
    proc = run([VASTAI, "--api-key", api_key, "search", "offers", QUERY,
                "-o", "dph_total", "--raw"])
    if proc.returncode != 0:
        raise SystemExit(f"offer search failed: {proc.stderr[-500:]}")
    payload = json.loads(proc.stdout)
    rows = payload.get("offers") if isinstance(payload, dict) else payload
    rows = [row for row in rows if row.get("machine_id") is not None]
    rows.sort(key=lambda row: (-float(row.get("reliability", 0)),
                               float(row.get("dph_total", 999))))
    chosen: list[dict] = []
    machines: set[int] = set(exclude_machines)
    for row in rows:
        machine = int(row["machine_id"])
        if machine in machines:
            continue
        machines.add(machine)
        chosen.append(row)
        if len(chosen) == count:
            break
    if len(chosen) < count:
        raise SystemExit(f"need {count} offers, found {len(chosen)}")
    return chosen


def create(offer: dict, seed: str, api_key: str, hf_token: str,
           job_script: str, status_repo: str, onstart: Path,
           label_prefix: str) -> dict:
    env = (f"-e HF_TOKEN={hf_token} -e VAST_API_KEY={api_key} "
           f"-e SEED={seed} -e JOB_SCRIPT={job_script} "
           f"-e STATUS_REPO={status_repo}")
    cmd = [
        VASTAI, "--api-key", api_key, "create", "instance",
        str(offer["id"]),
        "--image", IMAGE,
        "--disk", "80",
        "--ssh", "--direct",
        "--cancel-unavail",
        "--label", f"{label_prefix}{seed}",
        "--env", env,
        "--onstart", str(onstart),
        "--raw",
    ]
    proc = run(cmd)
    if proc.returncode != 0:
        return {"seed": seed, "ok": False,
                "error": (proc.stderr or proc.stdout)[-800:]}
    text = proc.stdout.strip()
    try:
        payload = json.loads(text)
    except json.JSONDecodeError:
        payload = {"raw": text}
    instance_id = payload.get("new_contract") or payload.get("id")
    return {"seed": seed, "ok": bool(instance_id),
            "instance_id": instance_id, "offer_id": offer["id"],
            "machine_id": offer.get("machine_id"),
            "dph_total": offer.get("dph_total"),
            "reliability": offer.get("reliability"),
            "geolocation": offer.get("geolocation"),
            "payload": payload}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", default="13,17,23",
                        help="comma-separated seeds to launch")
    parser.add_argument("--job-script", default="vast/run_46_seed.sh",
                        help="job script inside the cloned repo")
    parser.add_argument("--status-repo",
                        default="byjameson/atom-zero-46-results",
                        help="Hub repo for job status/log uploads")
    parser.add_argument("--onstart", default=str(ONSTART),
                        help="onstart script path inside the repo")
    parser.add_argument("--label-prefix", default="atomzero-46-s",
                        help="Vast instance label prefix")
    args = parser.parse_args()
    seeds = tuple(part.strip() for part in args.seeds.split(",") if part.strip())
    api_key = read_secret(VAST_KEY_FILE)
    hf_token = read_secret(HF_TOKEN_FILE)
    onstart = Path(args.onstart)
    if not onstart.exists():
        raise SystemExit(f"missing onstart script: {onstart}")
    existing: list[dict] = []
    if OUT.exists():
        existing = json.loads(OUT.read_text(encoding="utf-8"))
    excluded = {int(item["machine_id"]) for item in existing
                if item.get("machine_id") and item.get("seed") not in seeds}
    chosen = offers(api_key, len(seeds), excluded)
    print("offers", [(row["id"], row["machine_id"], row["geolocation"])
                     for row in chosen], flush=True)
    results = [item for item in existing if item.get("seed") not in seeds]
    for seed, offer in zip(seeds, chosen):
        print(f"launching seed {seed} on offer {offer['id']}", flush=True)
        result = create(offer, seed, api_key, hf_token, args.job_script,
                        args.status_repo, onstart, args.label_prefix)
        results.append(result)
        print(json.dumps({k: v for k, v in result.items()
                          if k != "payload"}), flush=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print("wrote", OUT)
    return 0 if all(item.get("ok") for item in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
