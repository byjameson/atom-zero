"""Local watcher for the Modern block + Gated DeltaNet stack screen on a Lium
pod.

Parameterized via CLI args/env (self-contained; reuses the generic ssh/scp/pod
helpers from the arch2 confirmation watcher). Polls the pod's
/workspace/moderndeltanet_screen/status.json over ssh, downloads the artifacts
tar via scp when the runner reaches state=done, destroys the pod with
``lium rm``, extracts artifacts, runs the local aggregate/gate, and writes
done/failed JSON plus a log. The remote tar excludes huge checkpoint weights
(``artifacts/*/ckpt/model*.pt``) while keeping run.json, eval.json, logs,
status and pins. On runner failure or timeout it writes a failed JSON and
leaves the pod for inspection unless --destroy-on-failed is passed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import tarfile
import time
from pathlib import Path

try:
    from research.arch2_confirmation_watch import (
        default_tmp,
        load_info,
        now_utc,
        pod_status,
        run,
        scp_cmd,
        ssh_cmd,
    )
    from research.modern_deltanet_screen_schema import (
        EXPECTED_HARNESS,
        EXPECTED_NAME,
        EXPECTED_TTL_HOURS,
        EXPECTED_WORKSPACE,
    )
except ImportError:  # pragma: no cover - direct script execution
    from arch2_confirmation_watch import (  # type: ignore
        default_tmp,
        load_info,
        now_utc,
        pod_status,
        run,
        scp_cmd,
        ssh_cmd,
    )
    from modern_deltanet_screen_schema import (  # type: ignore
        EXPECTED_HARNESS,
        EXPECTED_NAME,
        EXPECTED_TTL_HOURS,
        EXPECTED_WORKSPACE,
    )

CONFIG_FILENAME = "modern_deltanet_screen_config.json"
RUNNER_FILENAME = "modern_deltanet_screen_runner.py"
SCHEMA_FILENAME = "modern_deltanet_screen_schema.py"
SHARED_SCHEMA_FILENAME = "arch2_confirmation_schema.py"
DEFAULT_REMOTE_TAR = "/workspace/moderndeltanet_screen_results.tar.gz"
DEFAULT_POD_INFO_NAME = "lium_moderndeltanet_screen.json"


def build_remote_tar_command(remote_root: str, remote_tar: str) -> str:
    """Remote tar command: exclude checkpoint weights, keep metadata/evidence."""
    return (
        f"tar -czf {remote_tar} "
        f"--exclude='artifacts/*/ckpt/model*.pt' -C {remote_root} "
        f"artifacts status.json runner.out driver.pid "
        f"research/{CONFIG_FILENAME} "
        f"research/{RUNNER_FILENAME} "
        f"research/{SCHEMA_FILENAME} "
        f"research/{SHARED_SCHEMA_FILENAME} pins.json"
    )


def parse_args(argv=None) -> argparse.Namespace:
    here = Path(__file__).resolve().parent
    tmp = default_tmp()
    env = os.environ
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--pod-info",
        default=env.get("MODERNDELTANET_SCREEN_POD_INFO",
                        str(tmp / DEFAULT_POD_INFO_NAME)),
        help="JSON file from `lium ps --json`/pod info "
             f"(default: <tmp>/{DEFAULT_POD_INFO_NAME})")
    ap.add_argument(
        "--out-dir",
        default=env.get("MODERNDELTANET_SCREEN_WATCH_DIR", ""),
        help="directory for log/artifacts/summary "
             "(default: pod-info directory)")
    ap.add_argument(
        "--remote-root",
        default=env.get("MODERNDELTANET_SCREEN_REMOTE_ROOT",
                        EXPECTED_WORKSPACE))
    ap.add_argument(
        "--remote-tar",
        default=env.get("MODERNDELTANET_SCREEN_REMOTE_TAR",
                        DEFAULT_REMOTE_TAR))
    ap.add_argument(
        "--poll-seconds", type=float,
        default=float(env.get("MODERNDELTANET_SCREEN_POLL_SECONDS", "60")))
    ap.add_argument(
        "--timeout-hours", type=float,
        default=float(env.get("MODERNDELTANET_SCREEN_TIMEOUT_HOURS",
                              str(EXPECTED_TTL_HOURS))))
    ap.add_argument(
        "--ssh-key",
        default=env.get("MODERNDELTANET_SCREEN_SSH_KEY",
                        str(Path("~/.ssh/id_ed25519").expanduser())))
    ap.add_argument(
        "--known-hosts-dir",
        default=env.get("MODERNDELTANET_SCREEN_KNOWN_HOSTS_DIR",
                        str(Path("~/.lium/known_hosts").expanduser())))
    ap.add_argument(
        "--lium-bin", default=env.get("MODERNDELTANET_SCREEN_LIUM_BIN",
                                      "lium"))
    ap.add_argument("--python", default=sys.executable)
    ap.add_argument(
        "--aggregate-script",
        default=str(here / "modern_deltanet_screen_aggregate.py"))
    ap.add_argument("--config", default=str(here / CONFIG_FILENAME))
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
    prefix = "moderndeltanet_screen"
    log_path = out_dir / f"{prefix}_watch.log"
    done_path = out_dir / f"{prefix}_watch_done.json"
    fail_path = out_dir / f"{prefix}_watch_failed.json"
    art_tar = out_dir / f"{prefix}_results.tar.gz"
    art_dir = out_dir / f"{prefix}_artifacts"
    summary_path = out_dir / f"{prefix}_summary.json"
    agg_log = out_dir / f"{prefix}_aggregate.log"
    manifest_path = out_dir / f"{prefix}_artifacts_manifest.json"

    def log(msg: str) -> None:
        line = f"{now_utc()} {msg}"
        print(line, flush=True)
        with log_path.open("a", encoding="utf-8") as fh:
            fh.write(line + "\n")

    ip, port, pod_id, name = load_info(pod_info)
    kh = str(Path(args.known_hosts_dir).expanduser() / pod_id)
    key = str(Path(args.ssh_key).expanduser())
    remote_root = args.remote_root.rstrip("/")
    log(f"WATCH_START harness={EXPECTED_HARNESS} name={EXPECTED_NAME} "
        f"pod={name} id={pod_id} ip={ip} port={port} "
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
            f"state={state} run={st.get('run_id')} arm={st.get('arm')} "
            f"seed={st.get('seed')} step={st.get('step')} "
            f"tokens={st.get('tokens')} val={st.get('val_loss', st.get('val'))} "
            f"tok_s={st.get('tok_s')} "
            f"peak_mem_mib={st.get('peak_memory_mib')} "
            f"elapsed={st.get('elapsed_s', st.get('elapsed'))} "
            f"completed={st.get('completed_runs')} failed={st.get('failed')} "
            f"error={st.get('error')}"
        )
        if state == "done":
            final_state = "done"
            break
        if state == "failed":
            msg = {"ts": now_utc(), "harness": EXPECTED_HARNESS,
                   "reason": "runner_failed", "status": st,
                   "pod": name, "ip": ip}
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
        msg = {"ts": now_utc(), "harness": EXPECTED_HARNESS,
               "reason": "watch_timeout",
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
    tar_cmd = build_remote_tar_command(remote_root, args.remote_tar)
    r = run(ssh_cmd(key, ip, port, kh, tar_cmd), timeout=600)
    if r.returncode != 0:
        log(f"remote tar failed rc={r.returncode} {r.stderr.strip()[:300]}")
        msg = {"ts": now_utc(), "harness": EXPECTED_HARNESS,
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
        msg = {"ts": now_utc(), "harness": EXPECTED_HARNESS,
               "reason": "scp_failed",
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
        "harness": EXPECTED_HARNESS,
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
    summary_harness = None
    summary_primary = None
    if summary_path.is_file():
        try:
            summary_obj = json.loads(
                summary_path.read_text(encoding="utf-8"))
            summary_overall = summary_obj.get("overall")
            summary_aggregate = summary_obj.get("aggregate")
            summary_harness = summary_obj.get("harness")
            summary_primary = summary_obj.get("primary_candidate_arm")
        except Exception:  # noqa: BLE001
            summary_overall = None
    done = {
        "ts": now_utc(),
        "harness": EXPECTED_HARNESS,
        "name": EXPECTED_NAME,
        "primary_candidate_arm": summary_primary or "modern_deltanet",
        "pod": name,
        "ip": ip,
        "artifact_files": len(recs),
        "artifact_bytes": sum(x["bytes"] for x in recs),
        "summary_exists": summary_path.exists(),
        "summary_harness": summary_harness,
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
