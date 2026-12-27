"""Local watcher for the pre-registered modern block + Muon confirmation
package on a Lium pod.

Parameterized via CLI args/env (self-contained). Polls the pod's
/workspace/modernmuonconf/status.json over ssh, downloads the artifacts tar via
scp when the runner reaches state=done, destroys the pod with ``lium rm``,
extracts artifacts, runs the local aggregate/gate against the frozen modern
AdamW baseline artifacts (or the paired pod artifacts in fallback config
mode), and writes done/failed JSON plus a log. The remote tar excludes huge
checkpoint weights (``artifacts/*/ckpt/model*.pt``) while keeping run.json,
eval.json, logs, status and pins. On runner failure or timeout it writes a
failed JSON and leaves the pod for inspection unless --destroy-on-failed is
passed.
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

PRIMARY_WORKSPACE = "/workspace/modernmuonconf"
PRIMARY_CONFIG = "modernmuon_confirmation_config.json"
PRIMARY_TTL_HOURS = 8.0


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
    name = str(pod.get("name") or "atomzero-modernmuonconf")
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


def build_remote_tar_command(remote_root: str, remote_tar: str,
                             config_name: str) -> str:
    """Remote tar command: exclude checkpoint weights, keep metadata/evidence."""
    return (
        f"tar -czf {remote_tar} "
        f"--exclude='artifacts/*/ckpt/model*.pt' -C {remote_root} "
        f"artifacts status.json runner.out driver.pid "
        f"research/{config_name} "
        f"research/modernmuon_confirmation_runner.py "
        f"research/modernmuon_confirmation_schema.py pins.json"
    )


def parse_args(argv=None) -> argparse.Namespace:
    here = Path(__file__).resolve().parent
    tmp = default_tmp()
    env = os.environ
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pod-info",
                    default=env.get("MODERNMUONCONF_POD_INFO", ""),
                    help="JSON file from `lium ps --json`/pod info "
                         "(default: <tmp>/lium_modernmuonconf.json)")
    ap.add_argument("--out-dir", default=env.get("MODERNMUONCONF_WATCH_DIR", ""),
                    help="directory for log/artifacts/summary "
                         "(default: pod-info directory)")
    ap.add_argument("--remote-root",
                    default=env.get("MODERNMUONCONF_REMOTE_ROOT", ""))
    ap.add_argument("--remote-tar",
                    default=env.get("MODERNMUONCONF_REMOTE_TAR", ""))
    ap.add_argument("--poll-seconds", type=float,
                    default=float(env.get("MODERNMUONCONF_POLL_SECONDS", "60")))
    ap.add_argument("--timeout-hours", type=float,
                    default=float(env.get("MODERNMUONCONF_TIMEOUT_HOURS", "0")))
    ap.add_argument("--ssh-key",
                    default=env.get("MODERNMUONCONF_SSH_KEY",
                                    str(Path("~/.ssh/id_ed25519").expanduser())))
    ap.add_argument("--known-hosts-dir",
                    default=env.get("MODERNMUONCONF_KNOWN_HOSTS_DIR",
                                    str(Path("~/.lium/known_hosts").expanduser())))
    ap.add_argument("--lium-bin",
                    default=env.get("MODERNMUONCONF_LIUM_BIN", "lium"))
    ap.add_argument("--python", default=sys.executable)
    ap.add_argument("--aggregate-script",
                    default=str(here / "modernmuon_confirmation_aggregate.py"))
    ap.add_argument("--config", default="")
    ap.add_argument("--baseline-artifacts", default=env.get(
        "MODERNMUONCONF_BASELINE_ARTIFACTS", ""),
        help="frozen modern-confirmation artifacts dir with modern_s<seed>/ "
             "and baseline_s<seed>/ (omit to use the config's pinned modern "
             "default path in reuse mode)")
    ap.add_argument("--destroy-on-failed", action="store_true",
                    help="also destroy the pod on runner failure/timeout")
    args = ap.parse_args(argv)
    if not args.pod_info:
        args.pod_info = str(tmp / "lium_modernmuonconf.json")
    if not args.remote_root:
        args.remote_root = env.get("MODERNMUONCONF_REMOTE_ROOT",
                                   PRIMARY_WORKSPACE)
    if not args.remote_tar:
        args.remote_tar = env.get(
            "MODERNMUONCONF_REMOTE_TAR",
            "/workspace/modernmuonconf_results.tar.gz")
    if not args.timeout_hours:
        args.timeout_hours = float(
            env.get("MODERNMUONCONF_TIMEOUT_HOURS", str(PRIMARY_TTL_HOURS)))
    if not args.config:
        args.config = str(here / PRIMARY_CONFIG)
    return args


def main(argv=None) -> int:
    args = parse_args(argv)
    phase = "modern_muon"
    prefix = "modernmuonconf"
    pod_info = Path(args.pod_info)
    if not pod_info.is_file():
        print(f"pod info not found: {pod_info}", file=sys.stderr)
        return 2
    out_dir = Path(args.out_dir) if args.out_dir else pod_info.parent
    out_dir.mkdir(parents=True, exist_ok=True)
    log_path = out_dir / f"{prefix}_watch.log"
    done_path = out_dir / f"{prefix}_watch_done.json"
    fail_path = out_dir / f"{prefix}_watch_failed.json"
    art_tar = out_dir / f"{prefix}_results.tar.gz"
    art_dir = out_dir / f"{prefix}_artifacts"
    summary_path = out_dir / f"{prefix}_summary.json"
    agg_log = out_dir / f"{prefix}_aggregate.log"
    manifest_path = out_dir / f"{prefix}_artifacts_manifest.json"
    config_name = Path(args.config).name

    def log(msg: str) -> None:
        line = f"{now_utc()} {msg}"
        print(line, flush=True)
        with log_path.open("a", encoding="utf-8") as fh:
            fh.write(line + "\n")

    ip, port, pod_id, name = load_info(pod_info)
    kh = str(Path(args.known_hosts_dir).expanduser() / pod_id)
    key = str(Path(args.ssh_key).expanduser())
    remote_root = args.remote_root.rstrip("/")
    log(f"WATCH_START phase={phase} pod={name} id={pod_id} ip={ip} "
        f"port={port} out_dir={out_dir} remote_root={remote_root}")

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
            f"state={state} run={st.get('run_id')} arm={st.get('arm')} "
            f"seed={st.get('seed')} step={st.get('step')} "
            f"tokens={st.get('tokens')} val={st.get('val_loss', st.get('val'))} "
            f"tok_s={st.get('tok_s')} "
            f"elapsed={st.get('elapsed_s', st.get('elapsed'))} "
            f"completed={st.get('completed_runs')} failed={st.get('failed')} "
            f"error={st.get('error')}"
        )
        if state == "done":
            final_state = "done"
            break
        if state == "failed":
            msg = {"ts": now_utc(), "phase": phase, "reason": "runner_failed",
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
        msg = {"ts": now_utc(), "phase": phase, "reason": "watch_timeout",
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
    tar_cmd = build_remote_tar_command(remote_root, args.remote_tar,
                                       config_name)
    r = run(ssh_cmd(key, ip, port, kh, tar_cmd), timeout=600)
    if r.returncode != 0:
        log(f"remote tar failed rc={r.returncode} {r.stderr.strip()[:300]}")
        msg = {"ts": now_utc(), "phase": phase,
               "reason": "remote_tar_failed",
               "detail": r.stderr.strip()[:500], "pod": name, "ip": ip}
        fail_path.write_text(json.dumps(msg, indent=2) + "\n",
                             encoding="utf-8")
        return 1
    if art_tar.exists():
        art_tar.unlink()
    r = run(scp_cmd(key, ip, port, kh, args.remote_tar, str(art_tar)),
            timeout=1800)
    if r.returncode != 0:
        log(f"scp failed rc={r.returncode} {r.stderr.strip()[:300]}")
        msg = {"ts": now_utc(), "phase": phase, "reason": "scp_failed",
               "detail": r.stderr.strip()[:500], "pod": name, "ip": ip}
        fail_path.write_text(json.dumps(msg, indent=2) + "\n",
                             encoding="utf-8")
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
        "phase": phase,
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
    if args.baseline_artifacts:
        agg += ["--baseline-artifacts", args.baseline_artifacts]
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
    summary_aggregate = None
    summary_phase = None
    summary_candidate = None
    if summary_path.is_file():
        try:
            summary_obj = json.loads(
                summary_path.read_text(encoding="utf-8"))
            summary_overall = summary_obj.get("overall")
            summary_aggregate = summary_obj.get("aggregate")
            summary_phase = summary_obj.get("phase")
            summary_candidate = summary_obj.get("candidate_arm")
        except Exception:  # noqa: BLE001
            summary_overall = None
    done = {
        "ts": now_utc(),
        "phase": phase,
        "candidate_arm": summary_candidate or "modern_muon",
        "pod": name,
        "ip": ip,
        "artifact_files": len(recs),
        "artifact_bytes": sum(x["bytes"] for x in recs),
        "summary_exists": summary_path.exists(),
        "summary_phase": summary_phase,
        "summary_overall": summary_overall,
        "summary_aggregate": summary_aggregate,
        "aggregate_rc": agg_rc,
        "pod_ps": ps,
    }
    done_path.write_text(json.dumps(done, indent=2, sort_keys=True) + "\n",
                         encoding="utf-8")
    log("WATCH_DONE")
    return 0 if agg_rc in (0, None) else 1


if __name__ == "__main__":
    raise SystemExit(main())
