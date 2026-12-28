"""Local watcher for the modern block component ablation screen on a Lium pod.

Polls the pod's ``/workspace/modernablation/status.json`` over ssh, downloads
the artifacts tar via scp when the runner reaches state=done, destroys the pod
with ``lium rm``, extracts artifacts, runs the local aggregate, and writes
done/failed JSON plus a log. The remote tar excludes huge checkpoint weights
(``artifacts/*/ckpt/model*.pt``) while keeping run.json, eval.json, logs,
status, config and pins. Stale local summary/done/failed files are removed
before aggregation and only a valid aggregate summary produces done JSON.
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

DEFAULT_WORKSPACE = "/workspace/modernablation"
DEFAULT_CONFIG_NAME = "modernablation_config.json"
DEFAULT_TTL_HOURS = 12.0
DEFAULT_PREFIX = "modernablation"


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


def build_remote_tar_command(remote_root: str, remote_tar: str,
                             config_name: str = DEFAULT_CONFIG_NAME) -> str:
    root = remote_root.rstrip("/")
    return (
        f"tar -czf {remote_tar} "
        f"--exclude='artifacts/*/ckpt/model*.pt' -C {root} "
        "artifacts status.json runner.out driver.pid "
        f"research/{config_name} "
        "research/modernablation_runner.py "
        "research/modernablation_schema.py pins.json"
    )


def safe_extract_tar(tar_path: Path, dest: Path) -> list[Path]:
    """Safely extract a tar.gz into ``dest`` and return extracted files.

    Rejects absolute/parent-traversal member paths and links, then uses the
    tarfile ``filter="data"`` extraction filter when available (Python 3.12 /
    patched 3.11+/3.10+) with a manual path check fallback.
    """
    dest.mkdir(parents=True, exist_ok=True)
    base = dest.resolve()
    with tarfile.open(tar_path, "r:gz") as tf:
        members = tf.getmembers()
        for member in members:
            member_path = Path(member.name)
            if member_path.is_absolute() or ".." in member_path.parts:
                raise ValueError(f"unsafe tar member path: {member.name!r}")
            target = (base / member.name).resolve()
            if target != base and base not in target.parents:
                raise ValueError(f"unsafe tar member path: {member.name!r}")
            if member.issym() or member.islnk():
                raise ValueError(f"unsafe tar link member: {member.name!r}")
        try:
            tf.extractall(dest, filter="data")
        except TypeError:  # pragma: no cover - older Python fallback
            tf.extractall(dest)
    return sorted(p for p in dest.rglob("*") if p.is_file())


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
    name = str(pod.get("name") or "atomzero-modernablation")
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


def watcher_paths(out_dir: Path, prefix: str = DEFAULT_PREFIX) -> dict:
    return {
        "log": out_dir / f"{prefix}_watch.log",
        "done": out_dir / f"{prefix}_watch_done.json",
        "failed": out_dir / f"{prefix}_watch_failed.json",
        "tar": out_dir / f"{prefix}_results.tar.gz",
        "artifacts": out_dir / f"{prefix}_artifacts",
        "summary": out_dir / f"{prefix}_summary.json",
        "aggregate_log": out_dir / f"{prefix}_aggregate.log",
        "manifest": out_dir / f"{prefix}_artifacts_manifest.json",
    }


def parse_args(argv=None) -> argparse.Namespace:
    here = Path(__file__).resolve().parent
    tmp = default_tmp()
    env = os.environ
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pod-info",
                    default=env.get("MODERNABLATION_POD_INFO",
                                    str(tmp / "lium_modernablation.json")),
                    help="JSON file from `lium ps --json`/pod info")
    ap.add_argument("--out-dir",
                    default=env.get("MODERNABLATION_WATCH_DIR", ""),
                    help="directory for log/artifacts/summary "
                         "(default: pod-info directory)")
    ap.add_argument("--remote-root",
                    default=env.get("MODERNABLATION_REMOTE_ROOT",
                                    DEFAULT_WORKSPACE))
    ap.add_argument("--remote-tar",
                    default=env.get("MODERNABLATION_REMOTE_TAR",
                                    f"{DEFAULT_WORKSPACE}_results.tar.gz"))
    ap.add_argument("--poll-seconds", type=float,
                    default=float(env.get("MODERNABLATION_POLL_SECONDS", "60")))
    ap.add_argument("--timeout-hours", type=float,
                    default=float(env.get("MODERNABLATION_TIMEOUT_HOURS",
                                          str(DEFAULT_TTL_HOURS))))
    ap.add_argument("--ssh-key",
                    default=env.get("MODERNABLATION_SSH_KEY",
                                    str(Path("~/.ssh/id_ed25519").expanduser())))
    ap.add_argument("--known-hosts-dir",
                    default=env.get(
                        "MODERNABLATION_KNOWN_HOSTS_DIR",
                        str(Path("~/.lium/known_hosts").expanduser())))
    ap.add_argument("--lium-bin", default=env.get("MODERNABLATION_LIUM_BIN",
                                                  "lium"))
    ap.add_argument("--python", default=sys.executable)
    ap.add_argument("--aggregate-script",
                    default=str(here / "modernablation_aggregate.py"))
    ap.add_argument("--config",
                    default=str(here / DEFAULT_CONFIG_NAME))
    ap.add_argument("--baseline-loss", type=float, default=None)
    ap.add_argument("--prefix", default=env.get("MODERNABLATION_PREFIX",
                                                DEFAULT_PREFIX))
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
    paths = watcher_paths(out_dir, args.prefix)
    log_path = paths["log"]
    done_path = paths["done"]
    fail_path = paths["failed"]
    art_tar = paths["tar"]
    art_dir = paths["artifacts"]
    summary_path = paths["summary"]
    agg_log = paths["aggregate_log"]
    manifest_path = paths["manifest"]
    config_name = Path(args.config).name

    def clear_stale() -> None:
        for stale in (summary_path, done_path, fail_path):
            try:
                stale.unlink()
            except FileNotFoundError:
                pass

    # Clear stale summary/done/failed at the very start of every watch run.
    clear_stale()

    def log(msg: str) -> None:
        line = f"{now_utc()} {msg}"
        print(line, flush=True)
        with log_path.open("a", encoding="utf-8") as fh:
            fh.write(line + "\n")

    ip, port, pod_id, name = load_info(pod_info)
    kh = str(Path(args.known_hosts_dir).expanduser() / pod_id)
    key = str(Path(args.ssh_key).expanduser())
    remote_root = args.remote_root.rstrip("/")

    def write_fail(reason: str, **extra) -> None:
        # A failure result must never coexist with a stale done/summary.
        clear_stale()
        msg = {"ts": now_utc(), "reason": reason, **extra,
               "pod": name, "ip": ip}
        fail_path.write_text(json.dumps(msg, indent=2, sort_keys=True) + "\n",
                             encoding="utf-8")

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
            f"tok_s={st.get('tok_s')} "
            f"elapsed={st.get('elapsed_s', st.get('elapsed'))} "
            f"completed={st.get('completed_arms')} failed={st.get('failed')} "
            f"error={st.get('error')}"
        )
        if state == "done":
            final_state = "done"
            break
        if state == "failed":
            write_fail("runner_failed", status=st)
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
        write_fail("watch_timeout", status=last_status)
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
    tar_cmd = build_remote_tar_command(
        remote_root, args.remote_tar, config_name)
    try:
        r = run(ssh_cmd(key, ip, port, kh, tar_cmd), timeout=600)
    except subprocess.TimeoutExpired as exc:
        log(f"remote tar timeout {exc!r}")
        write_fail("remote_tar_timeout", error=repr(exc))
        return 1
    except Exception as exc:  # noqa: BLE001
        log(f"remote tar error {exc!r}")
        write_fail("remote_tar_failed", error=repr(exc))
        return 1
    if r.returncode != 0:
        log(f"remote tar failed rc={r.returncode} {r.stderr.strip()[:300]}")
        write_fail("remote_tar_failed", detail=r.stderr.strip()[:500],
                   returncode=r.returncode)
        return 1
    if art_tar.exists():
        art_tar.unlink()
    try:
        r = run(scp_cmd(key, ip, port, kh, args.remote_tar, str(art_tar)),
                timeout=1800)
    except subprocess.TimeoutExpired as exc:
        log(f"scp timeout {exc!r}")
        write_fail("scp_timeout", error=repr(exc))
        return 1
    except Exception as exc:  # noqa: BLE001
        log(f"scp error {exc!r}")
        write_fail("scp_failed", error=repr(exc))
        return 1
    if r.returncode != 0:
        log(f"scp failed rc={r.returncode} {r.stderr.strip()[:300]}")
        write_fail("scp_failed", detail=r.stderr.strip()[:500],
                   returncode=r.returncode)
        return 1
    log(f"download ok bytes={art_tar.stat().st_size}")

    if art_dir.exists():
        shutil.rmtree(art_dir)
    try:
        files = safe_extract_tar(art_tar, art_dir)
    except Exception as exc:  # noqa: BLE001
        log(f"artifact extract failed: {exc!r}")
        write_fail("extract_failed", error=repr(exc))
        return 1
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

    # Fail closed: clear stale summary/done/failed before aggregating and only
    # write done after aggregate exits 0 with a valid summary.
    clear_stale()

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
    agg_rc = None
    agg_failure_reason = None
    agg_failure_detail = None
    try:
        ra = run(agg, timeout=1200)
        agg_log.write_text((ra.stdout or "") + "\n" + (ra.stderr or ""),
                           encoding="utf-8")
        log(f"aggregate rc={ra.returncode}")
        agg_rc = ra.returncode
    except subprocess.TimeoutExpired as exc:
        log(f"aggregate timeout {exc!r}")
        agg_failure_reason = "aggregate_timeout"
        agg_failure_detail = repr(exc)
    except Exception as exc:  # noqa: BLE001
        log(f"aggregate error {exc!r}")
        agg_failure_reason = "aggregate_failed"
        agg_failure_detail = repr(exc)
    summary_overall = None
    summary_valid = False
    if agg_failure_reason is None and summary_path.is_file():
        try:
            parsed = json.loads(summary_path.read_text(encoding="utf-8"))
            summary_overall = parsed.get("overall")
            summary_valid = bool(
                isinstance(parsed, dict)
                and parsed.get("integrity_ok") is True
                and parsed.get("harness") == "modern_block_ablation")
        except Exception:  # noqa: BLE001
            summary_overall = None
    if agg_rc != 0 or not summary_valid:
        write_fail(
            agg_failure_reason or "aggregate_failed",
            aggregate_rc=agg_rc,
            summary_exists=summary_path.exists(),
            summary_valid=summary_valid,
            summary_overall=summary_overall,
            **({"detail": agg_failure_detail} if agg_failure_detail else {}),
        )
        log("AGGREGATE_FAILED - fail-closed failed JSON written")
        return 1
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
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
