"""Local watcher for architecture screen 2 on a Lium pod.

Parameterized via CLI args/env (self-contained; no dependency on temp helper
scripts). Polls the pod's /workspace/arch2/status.json over ssh, downloads the
artifacts tar via scp when the runner reaches state=done, destroys the pod with
``lium rm``, extracts artifacts, runs the local aggregate, and writes
done/failed JSON plus a log. On runner failure or timeout it writes a failed
JSON and leaves the pod for inspection unless --destroy-on-failed is passed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tarfile
import time
from datetime import datetime, timezone
from pathlib import Path


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def default_tmp() -> Path:
    return Path(os.environ.get(
        "TEMP", os.environ.get("TMP", "C:/Users/biris/AppData/Local/Temp")
    )) / "opencode"


def run(cmd: list[str], timeout: int = 120) -> subprocess.CompletedProcess:
    return subprocess.run(
        cmd, capture_output=True, text=True, encoding="utf-8",
        errors="replace", timeout=timeout,
    )


def load_info(path: Path) -> tuple[str, int, str, str]:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if isinstance(data, dict) and isinstance(data.get("pod"), dict):
        pod = data["pod"]
    elif isinstance(data, list):
        pod = data[0]
    elif isinstance(data, dict):
        pod = data
    else:
        raise ValueError(f"unrecognized pod info JSON in {path}")
    pod_id = str(pod["id"])
    ip = str(pod["ip"])
    ports = pod.get("ports") or {}
    port = ports.get("22") or ports.get(22)
    if isinstance(port, dict):
        port = port.get("host") or port.get("port")
    if port is None:
        raise ValueError(f"no ssh port 22 in pod info {path}")
    name = str(pod.get("name") or "atomzero-arch2")
    return ip, int(port), pod_id, name


def ssh_cmd(key: str, ip: str, port: int, kh: str, remote: str) -> list[str]:
    return [
        "ssh", "-i", key, "-p", str(port),
        "-o", "StrictHostKeyChecking=accept-new",
        "-o", f"UserKnownHostsFile={kh}",
        "-o", "ConnectTimeout=12", "-o", "BatchMode=yes",
        f"root@{ip}", remote,
    ]


def scp_cmd(key: str, ip: str, port: int, kh: str,
            remote: str, local: str) -> list[str]:
    return [
        "scp", "-i", key, "-P", str(port),
        "-o", "StrictHostKeyChecking=accept-new",
        "-o", f"UserKnownHostsFile={kh}",
        "-o", "ConnectTimeout=12", "-o", "BatchMode=yes",
        f"root@{ip}:{remote}", local,
    ]


def pod_status(lium_bin: str) -> str:
    try:
        r = run([lium_bin, "ps"], timeout=30)
        return r.stdout + r.stderr
    except Exception as exc:  # noqa: BLE001
        return f"lium ps error: {exc!r}"


def parse_args(argv=None) -> argparse.Namespace:
    here = Path(__file__).resolve().parent
    repo_root = here.parent
    tmp = default_tmp()
    env = os.environ
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pod-info",
                    default=env.get("ARCH2_POD_INFO",
                                    str(tmp / "lium_arch2.json")),
                    help="JSON file from `lium ps --json`/pod info")
    ap.add_argument("--out-dir", default=env.get("ARCH2_WATCH_DIR", ""),
                    help="directory for log/artifacts/summary "
                         "(default: pod-info directory)")
    ap.add_argument("--remote-root",
                    default=env.get("ARCH2_REMOTE_ROOT", "/workspace/arch2"))
    ap.add_argument("--remote-tar",
                    default=env.get("ARCH2_REMOTE_TAR",
                                    "/workspace/arch2_results.tar.gz"))
    ap.add_argument("--poll-seconds",
                    type=float,
                    default=float(env.get("ARCH2_POLL_SECONDS", "60")))
    ap.add_argument("--timeout-hours", type=float,
                    default=float(env.get("ARCH2_TIMEOUT_HOURS", "9.0")))
    ap.add_argument("--ssh-key",
                    default=env.get("ARCH2_SSH_KEY",
                                    str(Path("~/.ssh/id_ed25519").expanduser())))
    ap.add_argument("--known-hosts-dir",
                    default=env.get("ARCH2_KNOWN_HOSTS_DIR",
                                    str(Path("~/.lium/known_hosts").expanduser())))
    ap.add_argument("--lium-bin", default=env.get("ARCH2_LIUM_BIN", "lium"))
    ap.add_argument("--python", default=sys.executable)
    ap.add_argument("--aggregate-script",
                    default=str(here / "architecture_screen2_aggregate.py"))
    ap.add_argument("--config", default=str(here / "architecture_screen2_config.json"))
    ap.add_argument("--baseline-loss", type=float, default=None)
    ap.add_argument("--destroy-on-failed", action="store_true",
                    help="also destroy the pod on runner failure/timeout")
    return ap.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    pod_info = Path(args.pod_info)
    if not pod_info.is_file():
        print(f"pod info not found: {pod_info}", file=sys.stderr)
        return 2
    out_dir = Path(args.out_dir) if args.out_dir else pod_info.parent
    out_dir.mkdir(parents=True, exist_ok=True)
    log_path = out_dir / "arch2_watch.log"
    done_path = out_dir / "arch2_watch_done.json"
    fail_path = out_dir / "arch2_watch_failed.json"
    art_tar = out_dir / "arch2_results.tar.gz"
    art_dir = out_dir / "arch2_artifacts"
    summary_path = out_dir / "arch2_summary.json"
    agg_log = out_dir / "arch2_aggregate.log"
    manifest_path = out_dir / "arch2_artifacts_manifest.json"

    def log(msg: str) -> None:
        line = f"{now_utc()} {msg}"
        print(line, flush=True)
        with log_path.open("a", encoding="utf-8") as fh:
            fh.write(line + "\n")

    ip, port, pod_id, name = load_info(pod_info)
    kh = str(Path(args.known_hosts_dir).expanduser() / pod_id)
    key = str(Path(args.ssh_key).expanduser())
    remote_root = args.remote_root.rstrip("/")
    log(f"WATCH_START pod={name} id={pod_id} ip={ip} port={port} "
        f"out_dir={out_dir} remote_root={remote_root}")

    deadline = time.time() + max(0.01, args.timeout_hours) * 3600.0
    final_state = ""
    last_status = None
    while time.time() < deadline:
        try:
            r = run(ssh_cmd(key, ip, port, kh,
                            f"cat {remote_root}/status.json"), timeout=40)
            if r.returncode != 0:
                log(f"status rc={r.returncode} err={r.stderr.strip()[:300]}")
                time.sleep(args.poll_seconds)
                continue
            st = json.loads(r.stdout)
            last_status = st
        except Exception as exc:  # noqa: BLE001
            log(f"status error {exc!r}")
            time.sleep(args.poll_seconds)
            continue
        state = st.get("state", "")
        log(
            f"state={state} arm={st.get('arm')} step={st.get('step')} "
            f"tokens={st.get('tokens')} val={st.get('val_loss', st.get('val'))} "
            f"tok_s={st.get('tok_s')} elapsed={st.get('elapsed_s', st.get('elapsed'))} "
            f"completed={st.get('completed_arms')} failed={st.get('failed')} "
            f"error={st.get('error')}"
        )
        if state == "done":
            final_state = "done"
            break
        if state == "failed":
            msg = {"ts": now_utc(), "reason": "runner_failed",
                   "status": st, "pod": name, "ip": ip}
            fail_path.write_text(json.dumps(msg, indent=2, sort_keys=True) + "\n",
                                 encoding="utf-8")
            log("RUNNER_FAILED - leaving pod for inspection")
            if args.destroy_on_failed:
                try:
                    rr = run([args.lium_bin, "rm", name, "-y"], timeout=60)
                    log(f"lium rm rc={rr.returncode} "
                        f"out={(rr.stdout + rr.stderr).strip()[:200]}")
                except Exception as exc:  # noqa: BLE001
                    log(f"lium rm error {exc!r}")
            return 1
        time.sleep(args.poll_seconds)

    if final_state != "done":
        msg = {"ts": now_utc(), "reason": "watch_timeout",
               "pod": name, "ip": ip, "status": last_status}
        fail_path.write_text(json.dumps(msg, indent=2, sort_keys=True) + "\n",
                             encoding="utf-8")
        log("WATCH_TIMEOUT - leaving pod for inspection")
        if args.destroy_on_failed:
            try:
                rr = run([args.lium_bin, "rm", name, "-y"], timeout=60)
                log(f"lium rm rc={rr.returncode} "
                    f"out={(rr.stdout + rr.stderr).strip()[:200]}")
            except Exception as exc:  # noqa: BLE001
                log(f"lium rm error {exc!r}")
        return 1

    log("RUN_DONE downloading artifacts")
    tar_cmd = (
        f"tar -czf {args.remote_tar} "
        f"--exclude='artifacts/*/ckpt/model*.pt' -C {remote_root} "
        "artifacts status.json runner.out driver.pid "
        "research/architecture_screen2_config.json pins.json"
    )
    r = run(ssh_cmd(key, ip, port, kh, tar_cmd), timeout=600)
    if r.returncode != 0:
        log(f"remote tar failed rc={r.returncode} {r.stderr.strip()[:300]}")
        msg = {"ts": now_utc(), "reason": "remote_tar_failed",
               "detail": r.stderr.strip()[:500], "pod": name, "ip": ip}
        fail_path.write_text(json.dumps(msg, indent=2) + "\n", encoding="utf-8")
        return 1
    if art_tar.exists():
        art_tar.unlink()
    r = run(scp_cmd(key, ip, port, kh, args.remote_tar, str(art_tar)),
            timeout=1800)
    if r.returncode != 0:
        log(f"scp failed rc={r.returncode} {r.stderr.strip()[:300]}")
        msg = {"ts": now_utc(), "reason": "scp_failed",
               "detail": r.stderr.strip()[:500], "pod": name, "ip": ip}
        fail_path.write_text(json.dumps(msg, indent=2) + "\n", encoding="utf-8")
        return 1
    log(f"download ok bytes={art_tar.stat().st_size}")

    if art_dir.exists():
        shutil.rmtree(art_dir)
    art_dir.mkdir(parents=True)
    with tarfile.open(art_tar, "r:gz") as tf:
        tf.extractall(art_dir)
    files = sorted(p for p in art_dir.rglob("*") if p.is_file())
    recs = [{
        "path": p.relative_to(art_dir).as_posix(),
        "bytes": p.stat().st_size,
        "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
    } for p in files]
    manifest_path.write_text(json.dumps({
        "count": len(recs),
        "bytes": sum(x["bytes"] for x in recs),
        "files": recs,
    }, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    log(f"extracted files={len(recs)} bytes={sum(x['bytes'] for x in recs)}")

    try:
        rr = run([args.lium_bin, "rm", name, "-y"], timeout=60)
        log(f"lium rm rc={rr.returncode} "
            f"out={(rr.stdout + rr.stderr).strip()[:200]}")
    except Exception as exc:  # noqa: BLE001
        log(f"lium rm error {exc!r}")
    ps = pod_status(args.lium_bin)
    log("LIUM_PS_AFTER_RM " +
        " | ".join(x.strip() for x in ps.splitlines() if x.strip())[:500])

    artifacts_subdir = (art_dir / "artifacts"
                        if (art_dir / "artifacts").is_dir() else art_dir)
    agg = [
        args.python, args.aggregate_script,
        "--artifacts", str(artifacts_subdir),
        "--out", str(summary_path),
        "--config", args.config,
    ]
    if args.baseline_loss is not None:
        agg += ["--baseline-loss", str(args.baseline_loss)]
    try:
        ra = run(agg, timeout=1200)
        agg_log.write_text((ra.stdout or "") + "\n" + (ra.stderr or ""),
                           encoding="utf-8")
        log(f"aggregate rc={ra.returncode}")
        agg_rc = ra.returncode
    except Exception as exc:  # noqa: BLE001
        log(f"aggregate error {exc!r}")
        agg_rc = None
    summary_overall = None
    if summary_path.is_file():
        try:
            summary_overall = json.loads(
                summary_path.read_text(encoding="utf-8")).get("overall")
        except Exception:  # noqa: BLE001
            summary_overall = None
    done = {
        "ts": now_utc(),
        "pod": name,
        "ip": ip,
        "artifact_files": len(recs),
        "artifact_bytes": sum(x["bytes"] for x in recs),
        "summary_exists": summary_path.exists(),
        "summary_overall": summary_overall,
        "aggregate_rc": agg_rc,
        "pod_ps": ps,
    }
    done_path.write_text(json.dumps(done, indent=2, sort_keys=True) + "\n",
                         encoding="utf-8")
    log("WATCH_DONE")
    return 0 if agg_rc in (0, None) else 1


if __name__ == "__main__":
    raise SystemExit(main())
