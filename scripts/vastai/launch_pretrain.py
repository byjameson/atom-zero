"""Rent one Vast.ai GPU, run the 300M corpus-v3 pilot, download, destroy.

Safety properties:
- dry-run by default; `--execute` is required to spend money
- refuses to run if any `atomzero-` instance is already active
- always destroys the instance in `finally` unless `--keep` is explicit
- never prints the API key
- refuses jobs estimated above the remaining credit

Typical use:
    python scripts/vastai/launch_pretrain.py --offer-id 63328761 --dph 0.56
    python scripts/vastai/launch_pretrain.py --offer-id 63328761 --dph 0.56 --execute
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import launch  # noqa: E402
from common import estimate_cost, parse_ssh_url  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_KEY_FILE = Path.home() / "Desktop" / "vastai.txt"
DEFAULT_BUNDLE = ROOT / "dist/vastai/atomzero-bundle.tar.gz"
DEFAULT_CORPUS = ROOT / "data/scratch_corpus_v3/tokens.bin"
DEFAULT_IMAGE = "pytorch/pytorch:2.5.1-cuda12.4-cudnn9-runtime"
LABEL = "atomzero-300m"


def read_hf_token(path: Path) -> str:
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.lower().startswith("hugging face"):
            return line.split(":", 1)[1].strip()
    raise SystemExit(f"no hugging face token in {path}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--key-file", default=str(DEFAULT_KEY_FILE))
    parser.add_argument("--bundle", default=str(DEFAULT_BUNDLE))
    parser.add_argument("--corpus", default=str(DEFAULT_CORPUS))
    parser.add_argument("--init", default="",
                        help="optional pretrain model.pt to initialize from")
    parser.add_argument("--hf-corpus-repo", default="",
                        help="HF dataset repo containing tokens.bin")
    parser.add_argument("--hf-init-repo", default="",
                        help="HF model repo containing the init model.pt")
    parser.add_argument("--hf-token-file",
                        default=str(Path.home() / "Desktop" / "tokenlar.txt"))
    parser.add_argument("--run-name", default="atom-zero-300m-pilot")
    parser.add_argument("--offer-id", type=int, default=0)
    parser.add_argument("--dph", type=float, default=0.56)
    parser.add_argument("--image", default=DEFAULT_IMAGE)
    parser.add_argument("--disk", type=int, default=40)
    parser.add_argument("--steps", type=int, default=18311,
                        help="optimizer steps; 18311 x 32768 ~= 600M tokens")
    parser.add_argument("--batch", type=int, default=8)
    parser.add_argument("--grad-accum", type=int, default=8)
    parser.add_argument("--lr", type=float, default=3e-4)
    parser.add_argument("--max-hours", type=float, default=6.0)
    parser.add_argument("--poll-seconds", type=int, default=90)
    parser.add_argument("--run-tag", default="")
    parser.add_argument("--out-root", default="dist/vastai/runs")
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--keep", action="store_true")
    args = parser.parse_args(argv)

    key = launch.read_key(Path(args.key_file))
    bundle = Path(args.bundle)
    corpus = Path(args.corpus)
    if not bundle.is_absolute():
        bundle = ROOT / bundle
    if not corpus.is_absolute():
        corpus = ROOT / corpus

    estimated = estimate_cost(args.dph, args.max_hours)
    plan = {
        "gpu": "300M pilot: dim1280 layers14 heads16 ff5120",
        "steps": args.steps,
        "tokens_per_step": args.batch * args.grad_accum * 512,
        "planned_tokens": args.steps * args.batch * args.grad_accum * 512,
        "estimated_hours": args.max_hours,
        "estimated_cost_usd": estimated,
        "offer_id": args.offer_id or None,
        "dph": args.dph,
        "corpus_bytes": corpus.stat().st_size if corpus.exists() else None,
        "bundle": str(bundle),
    }
    print(json.dumps(plan, indent=2))
    if not args.execute:
        print("DRY RUN: add --execute to rent; the instance is destroyed automatically")
        return 0
    if not args.offer_id:
        raise SystemExit("--offer-id is required with --execute")
    if not bundle.exists():
        raise SystemExit(f"bundle missing: {bundle} (run scripts/vastai/bundle.py)")
    if not corpus.exists():
        raise SystemExit(f"corpus missing: {corpus}")
    if estimated > 9.0:
        raise SystemExit(f"worst-case estimate ${estimated:.2f} exceeds the $9 guard")

    running = [i for i in launch.instances(key)
               if str(i.get("label", "")).startswith("atomzero-")]
    if running:
        ids = ", ".join(str(i.get("id")) for i in running)
        raise SystemExit(f"atomzero instances already running: {ids}")

    launch.LABEL = LABEL
    run_dir = (ROOT / args.out_root /
               datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
    run_dir.mkdir(parents=True, exist_ok=True)
    instance_id = 0
    started = time.time()
    ok = False
    try:
        print("creating instance...", flush=True)
        instance_id = launch.create_instance(args, args.offer_id, key)
        print("instance", instance_id, flush=True)
        launch.wait_running(instance_id, key)
        user, host, port = launch.ssh_target(instance_id, key)
        ssh = launch.ssh_base(user, host, port)
        launch.wait_ssh_ready(ssh)
        launch.remote(ssh, "mkdir -p /workspace/out /workspace/corpus /workspace/init")
        print("uploading bundle...", flush=True)
        subprocess.run([*launch.scp_base(port), str(bundle),
                        f"{user}@{host}:/workspace/atomzero-bundle.tar.gz"],
                       check=True)
        if args.hf_corpus_repo and args.hf_init_repo:
            print("downloading corpus/init from HF...", flush=True)
            token_path = run_dir / "hf_token"
            token_path.write_text(read_hf_token(Path(args.hf_token_file)),
                                  encoding="utf-8")
            subprocess.run([*launch.scp_base(port),
                            str(ROOT / "scripts/vastai/fetch_hf.py"),
                            f"{user}@{host}:/workspace/fetch_hf.py"],
                           check=True)
            subprocess.run([*launch.scp_base(port), str(token_path),
                            f"{user}@{host}:/workspace/hf_token"],
                           check=True)
            token_path.unlink()
            launch.remote(ssh, "python3 -m pip install -q huggingface_hub",
                          timeout=600)
            launch.remote(
                ssh,
                "python3 /workspace/fetch_hf.py --token-file /workspace/hf_token "
                f"--corpus-repo {args.hf_corpus_repo} "
                f"--init-repo {args.hf_init_repo}", timeout=1800)
            launch.remote(ssh, "rm -f /workspace/hf_token", timeout=30)
        else:
            if args.init:
                init_path = Path(args.init)
                if not init_path.is_absolute():
                    init_path = ROOT / init_path
                if not init_path.exists():
                    raise SystemExit(f"init missing: {init_path}")
                print("uploading init checkpoint...", flush=True)
                subprocess.run([*launch.scp_base(port), str(init_path),
                                f"{user}@{host}:/workspace/init/model.pt"],
                               check=True)
            print("uploading corpus...", flush=True)
            subprocess.run([*launch.scp_base(port), str(corpus),
                            f"{user}@{host}:/workspace/corpus/tokens.bin"],
                           check=True)
        launch.remote(ssh, "mkdir -p /workspace/atomzero && "
                           "tar -xzf /workspace/atomzero-bundle.tar.gz "
                           "-C /workspace/atomzero", timeout=300)
        has_init = bool(args.init or args.hf_init_repo)
        env = (f"STEPS={args.steps} BATCH={args.batch} "
               f"GRAD_ACCUM={args.grad_accum} LR={args.lr} "
               f"RUN_NAME={args.run_name} "
               + (f"INIT=/workspace/init/model.pt " if has_init else ""))
        detach = (
            "python3 -c \"import subprocess; "
            "f=open('/workspace/job.out','wb'); "
            "subprocess.Popen(['bash','/workspace/atomzero/scripts/vastai/pretrain_300m.sh'], "
            "stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT, "
            "start_new_session=True, close_fds=True); print('started')\""
        )
        launch.remote(ssh, f"cd /workspace && {env}{detach}", timeout=60)
        time.sleep(8)
        check = launch.remote(
            ssh, "pgrep -af '[p]retrain_300m.sh' | head -n 2; "
                 "tail -n 3 /workspace/out/job.log 2>/dev/null || true",
            check=False).strip()
        if "pretrain_300m.sh" not in check:
            log = launch.remote(ssh, "tail -n 30 /workspace/job.out 2>/dev/null || true",
                                check=False)
            raise SystemExit(f"job did not start:\n{check}\n{log[:1200]}")
        print("job started:", check[:300], flush=True)

        deadline = started + args.max_hours * 3600
        while time.time() < deadline:
            time.sleep(args.poll_seconds)
            state = launch.remote(
                ssh, "test -f /workspace/out/FAILED && echo FAILED; "
                     f"test -f /workspace/out/checkpoints/{args.run_name}/model.pt "
                     "&& echo SAVED; "
                     "tail -n 1 /workspace/out/job.log 2>/dev/null || true",
                check=False).strip()
            print(state[-400:], flush=True)
            if state.startswith("FAILED"):
                raise SystemExit("remote training failed")
            if "SAVED" in state and "=== done" in state:
                ok = True
                break
        if not ok:
            raise SystemExit("timed out waiting for the pilot checkpoint")

        print("downloading checkpoint...", flush=True)
        local = run_dir / args.run_name
        local.mkdir(parents=True, exist_ok=True)
        subprocess.run([*launch.scp_base(port),
                        f"{user}@{host}:/workspace/out/checkpoints/{args.run_name}/*",
                        str(local)], check=True)
        for name in ("job.log", "train_log.jsonl"):
            src = f"/workspace/out/{name}" if name == "job.log" else \
                f"/workspace/out/checkpoints/{args.run_name}/{name}"
            subprocess.run([*launch.scp_base(port),
                            f"{user}@{host}:{src}", str(run_dir / name)],
                           check=False)
        (run_dir / "summary.json").write_text(
            json.dumps({"instance_id": instance_id, "ok": True,
                        "steps": args.steps, "dph": args.dph,
                        "seconds": round(time.time() - started, 1)},
                       indent=2) + "\n", encoding="utf-8")
        print("downloaded to", local, flush=True)
        return 0
    finally:
        if instance_id and not args.keep:
            launch.destroy(instance_id, key)
        else:
            print("instance kept:", instance_id)


if __name__ == "__main__":
    raise SystemExit(main())
