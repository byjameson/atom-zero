"""Local watcher for the Modern block + Gated DeltaNet stack screen on a Lium
pod.

Parameterized via CLI args/env (reuses the generic ssh/scp/pod helpers from the
arch2 confirmation watcher). Polls the pod's
/workspace/moderndeltanet_screen/status.json over ssh, downloads the artifacts
tar via scp when the runner reaches state=done, extracts artifacts, destroys
the pod, runs the local aggregate/gate, and writes done/failed JSON plus a log.
The remote tar excludes huge checkpoint weights (``artifacts/*/ckpt/model*.pt``)
while keeping run.json, eval.json, logs, status and pins.

Fail-closed watcher behavior:
- stale done/failed/summary/manifest/aggregate logs are unlinked at start and
  stale result files are cleared before writing new results;
- remote tar and scp subprocess timeouts are caught and always write a failed
  JSON;
- the pod removal is attempted on every failure/timeout path (and after a
  successful download before aggregation);
- ``done`` JSON is written only when the aggregate exits 0 AND produces a
  fresh summary whose harness/name/seed/config SHA/integrity/overall verdict
  match this frozen run (a stale or NO-DATA summary is rejected);
- exit code is 0 only on that verified done path, 1 on any failure/timeout/
  aggregate error/NO-DATA/invalid summary, 2 when pod info is missing.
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
        BASELINE_ARM,
        EXPECTED_HARNESS,
        EXPECTED_NAME,
        EXPECTED_SEED,
        EXPECTED_TTL_HOURS,
        EXPECTED_WORKSPACE,
        PRIMARY_CANDIDATE_ARM,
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
        BASELINE_ARM,
        EXPECTED_HARNESS,
        EXPECTED_NAME,
        EXPECTED_SEED,
        EXPECTED_TTL_HOURS,
        EXPECTED_WORKSPACE,
        PRIMARY_CANDIDATE_ARM,
    )

CONFIG_FILENAME = "modern_deltanet_screen_config.json"
RUNNER_FILENAME = "modern_deltanet_screen_runner.py"
SCHEMA_FILENAME = "modern_deltanet_screen_schema.py"
SHARED_SCHEMA_FILENAME = "arch2_confirmation_schema.py"
DEFAULT_REMOTE_TAR = "/workspace/moderndeltanet_screen_results.tar.gz"
DEFAULT_POD_INFO_NAME = "lium_moderndeltanet_screen.json"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _atomic_write_json(path: Path, obj: dict) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n",
                   encoding="utf-8")
    os.replace(tmp, path)


def _unlink_if_exists(path: Path, log_fn=None) -> None:
    try:
        if path.exists():
            path.unlink()
    except Exception as exc:  # noqa: BLE001
        if log_fn is not None:
            log_fn(f"unlink failed path={path} err={exc!r}")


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


def summary_problems(summary_obj, config_path: str | Path) -> list[str]:
    """Fail-closed identity/integrity validation of a fresh aggregate summary."""
    problems: list[str] = []
    if not isinstance(summary_obj, dict):
        return ["summary is not a JSON object"]
    if summary_obj.get("harness") != EXPECTED_HARNESS:
        problems.append(
            f"summary harness={summary_obj.get('harness')!r} expected "
            f"{EXPECTED_HARNESS!r}")
    if summary_obj.get("name") != EXPECTED_NAME:
        problems.append(
            f"summary name={summary_obj.get('name')!r} expected "
            f"{EXPECTED_NAME!r}")
    if summary_obj.get("seed") != EXPECTED_SEED:
        problems.append(
            f"summary seed={summary_obj.get('seed')!r} expected "
            f"{EXPECTED_SEED}")
    if summary_obj.get("primary_candidate_arm") != PRIMARY_CANDIDATE_ARM:
        problems.append(
            "summary primary_candidate_arm="
            f"{summary_obj.get('primary_candidate_arm')!r} expected "
            f"{PRIMARY_CANDIDATE_ARM!r}")
    if summary_obj.get("baseline_arm") != BASELINE_ARM:
        problems.append(
            f"summary baseline_arm={summary_obj.get('baseline_arm')!r} "
            f"expected {BASELINE_ARM!r}")
    cfg_path = Path(config_path)
    if not cfg_path.is_file():
        problems.append(f"config missing for summary identity: {cfg_path}")
    else:
        want_sha = sha256_file(cfg_path)
        if summary_obj.get("config_sha256") != want_sha:
            problems.append(
                f"summary config_sha256={summary_obj.get('config_sha256')!r} "
                f"expected {want_sha!r}")
    if summary_obj.get("integrity_ok") is not True:
        problems.append(
            f"summary integrity_ok={summary_obj.get('integrity_ok')!r} "
            "must be true")
    if summary_obj.get("problems") not in ([], None):
        problems.append("summary problems must be empty")
    cfg_val = summary_obj.get("config_validation")
    if not isinstance(cfg_val, dict) or cfg_val.get("ok") is not True:
        problems.append("summary config_validation.ok must be true")
    overall = summary_obj.get("overall")
    if not isinstance(overall, dict):
        problems.append("summary overall missing or not object")
    else:
        verdict = overall.get("verdict")
        if verdict not in ("PASS", "FAIL"):
            problems.append(
                f"summary overall.verdict={verdict!r} expected PASS or FAIL")
        if not isinstance(overall.get("gate_pass"), bool):
            problems.append("summary overall.gate_pass must be boolean")
        if verdict == "PASS" and overall.get("gate_pass") is not True:
            problems.append("summary PASS must have gate_pass=true")
        if verdict == "FAIL" and overall.get("gate_pass") is not False:
            problems.append("summary FAIL must have gate_pass=false")
    if not isinstance(summary_obj.get("aggregate"), dict):
        problems.append("summary aggregate missing or not object")
    return problems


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
                    help="accepted for compatibility; pod removal is always "
                         "attempted on failure/timeout")
    return ap.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    pod_info = Path(args.pod_info)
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

    # Clear stale result files before starting a new watch. This prevents a
    # previous done/failed/summary from masquerading as the current result.
    for stale in (done_path, fail_path, summary_path, manifest_path,
                  agg_log):
        _unlink_if_exists(stale, log)

    if not pod_info.is_file():
        # Remove stale success/result files from the fresh out_dir before
        # reporting the missing pod-info failure.
        for stale in (done_path, fail_path, summary_path):
            _unlink_if_exists(stale, log)
        _atomic_write_json(fail_path, {
            "ts": now_utc(), "harness": EXPECTED_HARNESS,
            "reason": "pod_info_missing", "detail": str(pod_info),
            "pod": None, "ip": None,
        })
        log(f"pod info not found: {pod_info}")
        return 2

    ip, port, pod_id, name = load_info(pod_info)
    kh = str(Path(args.known_hosts_dir).expanduser() / pod_id)
    key = str(Path(args.ssh_key).expanduser())
    remote_root = args.remote_root.rstrip("/")
    pod_removed = False

    def remove_pod(reason: str) -> None:
        nonlocal pod_removed
        if pod_removed:
            log(f"pod removal already attempted ({reason})")
            return
        pod_removed = True
        try:
            rr = run([args.lium_bin, "rm", name, "-y"], timeout=60)
            log(f"lium rm ({reason}) rc={rr.returncode} "
                f"out={(rr.stdout + rr.stderr).strip()[:200]}")
        except subprocess.TimeoutExpired:
            log(f"lium rm ({reason}) timeout")
        except Exception as exc:  # noqa: BLE001
            log(f"lium rm ({reason}) error {exc!r}")

    def fail(reason: str, detail: str | None = None, **extra) -> int:
        # Never leave a stale done/summary next to a failure result.
        for stale in (done_path, summary_path):
            _unlink_if_exists(stale, log)
        remove_pod(reason)
        msg = {"ts": now_utc(), "harness": EXPECTED_HARNESS,
               "reason": reason, "detail": detail,
               "pod": name, "ip": ip, **extra}
        _atomic_write_json(fail_path, msg)
        log(f"WATCH_FAILED reason={reason} detail={detail!r}")
        return 1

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
            return fail("runner_failed", "runner status state=failed",
                        status=st)
        time.sleep(args.poll_seconds)

    if final_state != "done":
        return fail("watch_timeout", "watch deadline reached",
                    status=last_status)

    log("RUN_DONE downloading artifacts")
    tar_cmd = build_remote_tar_command(remote_root, args.remote_tar)
    try:
        r = run(ssh_cmd(key, ip, port, kh, tar_cmd), timeout=600)
    except subprocess.TimeoutExpired as exc:
        return fail("remote_tar_timeout", str(exc))
    except Exception as exc:  # noqa: BLE001
        return fail("remote_tar_error", repr(exc))
    if r.returncode != 0:
        return fail("remote_tar_failed",
                    r.stderr.strip()[:500], returncode=r.returncode)
    if art_tar.exists():
        try:
            art_tar.unlink()
        except Exception as exc:  # noqa: BLE001
            return fail("stale_tar_unlink_failed", repr(exc))
    try:
        r = run(scp_cmd(key, ip, port, kh, args.remote_tar, str(art_tar)),
                timeout=1800)
    except subprocess.TimeoutExpired as exc:
        return fail("scp_timeout", str(exc))
    except Exception as exc:  # noqa: BLE001
        return fail("scp_error", repr(exc))
    if r.returncode != 0:
        return fail("scp_failed", r.stderr.strip()[:500],
                    returncode=r.returncode)
    log(f"download ok bytes={art_tar.stat().st_size}")

    try:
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
        _atomic_write_json(manifest_path, {
            "harness": EXPECTED_HARNESS,
            "count": len(recs),
            "bytes": sum(x["bytes"] for x in recs),
            "files": recs,
        })
    except Exception as exc:  # noqa: BLE001
        return fail("extract_failed", repr(exc))
    log(f"extracted files={len(recs)} bytes={sum(x['bytes'] for x in recs)}")

    remove_pod("download_ok")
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
    # Ensure no stale summary can be accepted as the current aggregate result.
    for stale in (summary_path, agg_log):
        _unlink_if_exists(stale, log)
    agg_rc = None
    try:
        ra = run(agg, timeout=1200)
        agg_log.write_text((ra.stdout or "") + "\n" + (ra.stderr or ""),
                           encoding="utf-8")
        log(f"aggregate rc={ra.returncode}")
        agg_rc = ra.returncode
    except subprocess.TimeoutExpired as exc:
        return fail("aggregate_timeout", str(exc), aggregate_rc=None)
    except Exception as exc:  # noqa: BLE001
        return fail("aggregate_error", repr(exc), aggregate_rc=None)
    if agg_rc != 0:
        detail = ((ra.stdout or "") + "\n" + (ra.stderr or "")).strip()[:500]
        return fail("aggregate_failed", detail, aggregate_rc=agg_rc)

    if not summary_path.is_file():
        return fail("summary_missing", str(summary_path),
                    aggregate_rc=agg_rc)
    try:
        summary_obj = json.loads(summary_path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        return fail("summary_corrupt", repr(exc), aggregate_rc=agg_rc)
    problems = summary_problems(summary_obj, args.config)
    if problems:
        return fail("summary_invalid", "; ".join(problems),
                    aggregate_rc=agg_rc, problems=problems)

    _unlink_if_exists(fail_path, log)
    done = {
        "ts": now_utc(),
        "harness": EXPECTED_HARNESS,
        "name": EXPECTED_NAME,
        "seed": EXPECTED_SEED,
        "primary_candidate_arm": summary_obj.get("primary_candidate_arm"),
        "pod": name,
        "ip": ip,
        "artifact_files": len(recs),
        "artifact_bytes": sum(x["bytes"] for x in recs),
        "summary_exists": summary_path.exists(),
        "summary_harness": summary_obj.get("harness"),
        "summary_overall": summary_obj.get("overall"),
        "summary_aggregate": summary_obj.get("aggregate"),
        "summary_config_sha256": summary_obj.get("config_sha256"),
        "aggregate_rc": agg_rc,
        "pod_removed_attempted": pod_removed,
        "pod_ps": ps,
    }
    _atomic_write_json(done_path, done)
    log("WATCH_DONE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
