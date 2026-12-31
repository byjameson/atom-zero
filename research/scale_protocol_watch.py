"""Fail-closed Lium watcher for one frozen scale-protocol phase.

The launcher (``x_run_combo_pod.ps1``) rents the pod, uploads/extracts the
bundle, starts ``start_*.sh`` and writes a pod-info JSON file.  This watcher
is run locally afterwards:

  python research/scale_protocol_watch.py --phase s2_126m \
      --pod-info <lium_up_...json> --out-dir <archive_dir>

It polls SSH status/logs, verifies corpus SHA/disk evidence recorded in status,
monitors non-finite loss / loss divergence / tok-s collapse, enforces the
frozen TTL and spend caps, downloads only result JSONs/logs and (when needed)
the final slim checkpoint (~1.6 GB, verified by SHA-256), destroys the pod
immediately with ``lium rm --name-only <huid> -y`` and verifies absence from
``lium ps --json`` before writing an archive receipt.  Pre-completion failures
abort and destroy the pod; post-completion download/verification failures
preserve the pod (and any remote checkpoint) for recovery unless
``--destroy-on-failed`` is passed.  It never claims success without verified
pod absence.  No tuning on frozen eval.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
import tarfile
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for _p in (str(ROOT), str(ROOT / "src"), str(ROOT / "research")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import scale_protocol_schema as schema  # noqa: E402
import scale_protocol_aggregate as aggregate  # noqa: E402

WATCH_SCHEMA = "atomzero.scale_protocol.watch_receipt.v1"
PHASE_GROUPS = {"s1": ("s1_lr002", "s1_lr001")}
ALL_PHASES = list(schema.PHASE_KEYS) + ["s1"]


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _atomic_write_json(path: Path, obj: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n",
                   encoding="utf-8")
    os.replace(tmp, path)


def safe_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(8 << 20), b""):
            h.update(block)
    return h.hexdigest()


def run_cmd(cmd: list[str], timeout: int = 120) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(cmd, capture_output=True, text=True,
                              encoding="utf-8", errors="replace",
                              timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        return subprocess.CompletedProcess(
            cmd, returncode=124,
            stdout=(exc.stdout or "") if isinstance(exc.stdout, str) else "",
            stderr=f"timeout after {timeout}s")
    except Exception as exc:  # noqa: BLE001
        return subprocess.CompletedProcess(cmd, returncode=127, stdout="",
                                           stderr=repr(exc))


def load_pod_info(path: Path) -> dict:
    """Load launcher pod-info JSON tolerating UTF-8 BOM.

    Windows PowerShell 5.1 ``Set-Content -Encoding UTF8`` writes a UTF-8 BOM;
    accepted shapes are the ``{"pod": {...}}`` wrapper written by the launcher
    helper, a single-pod JSON list, or a direct pod object.
    """
    if not path.is_file():
        raise ValueError(f"pod info missing: {path}")
    try:
        obj = json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception as exc:  # noqa: BLE001
        raise ValueError(f"pod info unreadable JSON in {path}: {exc!r}") from exc
    pod = None
    if isinstance(obj, dict) and "pod" in obj:
        pod = obj.get("pod")
        if not isinstance(pod, dict):
            raise ValueError(f"pod info wrapper 'pod' must be a JSON object in {path}")
    elif isinstance(obj, list):
        if len(obj) != 1:
            raise ValueError(
                f"pod info JSON list must contain exactly 1 pod, got {len(obj)} in {path}")
        pod = obj[0]
        if not isinstance(pod, dict):
            raise ValueError(f"pod info list entry must be a JSON object in {path}")
    elif isinstance(obj, dict):
        pod = obj
    else:
        raise ValueError(f"unrecognized pod info JSON in {path}")
    ports = pod.get("ports") if isinstance(pod.get("ports"), dict) else {}
    port = ports.get("22", ports.get(22))
    if port is None and pod.get("port") is not None:
        port = pod.get("port")
    if isinstance(port, dict):
        port = port.get("host") or port.get("port")
    try:
        port_int = int(port) if port is not None else None
    except (TypeError, ValueError) as exc:
        raise ValueError(f"pod info invalid ssh port {port!r} in {path}") from exc
    name = pod.get("name")
    if isinstance(name, str):
        name = name.strip()
    ip = pod.get("ip")
    pod_id = str(pod.get("id")) if pod.get("id") is not None else None
    huid = pod.get("huid") or pod.get("id")
    info = {
        "name": name,
        "pod_id": pod_id,
        "huid": str(huid) if huid is not None else None,
        "ip": ip,
        "port": port_int,
        "price_per_hour": pod.get("price_per_hour"),
        "raw": pod,
    }
    if not all(isinstance(info[k], str) and info[k].strip()
               for k in ("name", "pod_id", "huid", "ip")) \
            or not info["port"] or info["port"] <= 0:
        raise ValueError(f"pod info incomplete identity/ssh fields: {info}")
    return info


def ssh_base(key: str, ip: str, port: int, known_hosts: str) -> list[str]:
    return ["ssh", "-i", str(key), "-p", str(port),
            "-o", "StrictHostKeyChecking=accept-new",
            "-o", f"UserKnownHostsFile={known_hosts}",
            "-o", "ConnectTimeout=20", "-o", "BatchMode=yes",
            f"root@{ip}"]


def scp_base(key: str, ip: str, port: int, known_hosts: str) -> list[str]:
    return ["scp", "-i", str(key), "-P", str(port),
            "-o", "StrictHostKeyChecking=accept-new",
            "-o", f"UserKnownHostsFile={known_hosts}",
            "-o", "ConnectTimeout=20", "-o", "BatchMode=yes"]


def pod_status(lium_bin: str, timeout: int = 40) -> tuple[list | None, str]:
    r = run_cmd([lium_bin, "ps", "--json"], timeout=timeout)
    raw = (r.stdout or "").strip()
    if r.returncode != 0:
        return None, f"rc={r.returncode} stderr={r.stderr[:300]} stdout={raw[:300]}"
    if not raw:
        return None, "empty lium ps --json stdout"
    try:
        pods = json.loads(raw)
    except Exception as exc:  # noqa: BLE001
        return None, f"invalid json: {exc!r}; raw={raw[:300]}"
    if not isinstance(pods, list):
        return None, f"expected list, got {type(pods).__name__}"
    return pods, raw


def pod_matches(pod: dict, name: str, pod_id: str, huid: str) -> bool:
    vals = {str(pod.get(k)).strip() for k in ("id", "huid", "name")
            if pod.get(k) is not None}
    return bool(vals & {str(name), str(pod_id), str(huid)})


def pod_absent_from_ps(pods: list | None, name: str, pod_id: str,
                       huid: str) -> bool:
    if pods is None:
        return False
    for pod in pods:
        if isinstance(pod, dict) and pod_matches(pod, name, pod_id, huid):
            return False
    return True


def validate_status_doc(status: object, status_key: str,
                        cfg: dict) -> tuple[list[str], str | None]:
    """Validate identity/schema of a status JSON document; returns (problems, state)."""
    probs: list[str] = []
    if not isinstance(status, dict):
        return ["status not object"], None
    if status.get("schema") != "atomzero.scale_protocol.status.v1":
        probs.append("status schema mismatch")
    if status.get("phase_key") != status_key:
        probs.append(
            f"status phase_key={status.get('phase_key')!r} != {status_key!r}")
    if status.get("seed") != cfg["seed"]:
        probs.append(f"status seed={status.get('seed')!r} != {cfg['seed']!r}")
    if status_key != "s1" and status.get("name") != cfg["name"]:
        probs.append("status name mismatch")
    state = status.get("state")
    if not isinstance(state, str) or not state:
        probs.append("status state missing/invalid")
    return probs, state if isinstance(state, str) else None


def status_is_complete(status: object) -> bool:
    """Watcher terminal completion check: authoritative state == complete."""
    return isinstance(status, dict) and status.get("state") == "complete"


def find_unique_pod_by_name(pods: list | None, name: str) -> tuple[dict | None, str]:
    """Return (pod, status) for exact-name matching pods from lium ps --json."""
    if pods is None:
        return None, "ps_unavailable"
    matches = [p for p in pods
               if isinstance(p, dict) and str(p.get("name") or "").strip() == str(name)]
    if len(matches) == 1:
        return matches[0], "unique"
    if not matches:
        return None, "absent"
    return None, f"ambiguous: {len(matches)} pods named {name!r}"


def best_effort_pod_info_cleanup(lium_bin: str, expected_name: str,
                                 log=None) -> dict:
    """Cleanup orphan pod when pod-info JSON is missing/unreadable.

    Only touches a pod when exactly one pod in ``lium ps --json`` has the
    frozen expected pod name (no identity ambiguity).  Verifies absence after
    ``lium rm --name-only <huid> -y``.
    """
    out = {
        "attempted": False,
        "removed_verified": False,
        "matched_unique_pod": False,
        "warning": "",
        "identity": {},
        "pod_state": {
            "removed_attempted": False,
            "removed_verified": False,
            "rm_attempts": [],
            "ps_diag": "",
            "lium_ps_absent": None,
        },
    }
    pods, diag = pod_status(lium_bin)
    out["pod_state"]["ps_diag"] = diag
    pod, why = find_unique_pod_by_name(pods, expected_name)
    if pod is None:
        out["warning"] = (
            f"pod_info_error cleanup: no unique pod named {expected_name!r} "
            f"in lium ps ({why}); no pod touched")
        if log:
            log("WARNING " + out["warning"])
        if why == "absent":
            out["pod_state"]["lium_ps_absent"] = True
        return out
    name = str(pod.get("name") or expected_name)
    pod_id = str(pod.get("id")) if pod.get("id") is not None else ""
    huid = str(pod.get("huid") or pod.get("id") or "")
    if not pod_id or not huid:
        out["warning"] = (
            f"pod_info_error cleanup: matched pod {name!r} lacks id/huid in lium ps; "
            "no pod touched (manual cleanup required)")
        if log:
            log("WARNING " + out["warning"])
        return out
    out["matched_unique_pod"] = True
    out["identity"] = {
        "name": name, "pod_id": pod_id, "huid": huid,
        "ip": pod.get("ip"),
        "port": None,
        "price_per_hour": pod.get("price_per_hour"),
    }
    out["attempted"] = True
    out["pod_state"]["removed_attempted"] = True
    for attempt in range(1, 5):
        r = run_cmd([lium_bin, "rm", "--name-only", huid, "-y"], timeout=60)
        text = ((r.stdout or "") + (r.stderr or "")).strip()
        out["pod_state"]["rm_attempts"].append({
            "reason": "pod_info_error_cleanup", "attempt": attempt,
            "target": huid, "returncode": r.returncode, "output": text[:300]})
        if log:
            log(f"pod_info_error cleanup lium rm attempt={attempt} target={huid} "
                f"rc={r.returncode} out={text[:160]}")
        if r.returncode == 0 or "removed" in text.lower():
            break
        time.sleep(0.5 * attempt)
    for attempt in range(1, 6):
        pods2, diag2 = pod_status(lium_bin)
        out["pod_state"]["ps_diag"] = diag2
        absent = pod_absent_from_ps(pods2, name, pod_id, huid)
        if log:
            log(f"pod_info_error cleanup lium ps attempt={attempt} absent={absent} "
                f"diag={diag2[:160]}")
        if absent:
            out["pod_state"]["removed_verified"] = True
            out["pod_state"]["lium_ps_absent"] = True
            out["removed_verified"] = True
            return out
        time.sleep(0.5 * attempt)
    out["pod_state"]["lium_ps_absent"] = False
    out["warning"] = (
        f"pod_info_error cleanup: removal of unique pod {name!r} ({huid}) "
        "could NOT be verified in lium ps --json; manual cleanup required")
    if log:
        log("WARNING " + out["warning"])
    return out


def parse_probe_output(text: str) -> dict:
    out = {"status": None, "status_error": None, "log_tail": "",
           "train_rows": [], "raw": text[-4000:]}
    m = re.search(r"===STATUS===\n(.*?)\n===END_STATUS===", text, re.S)
    if m:
        raw = m.group(1).strip()
        if raw:
            try:
                obj = json.loads(raw)
                if isinstance(obj, dict):
                    out["status"] = obj
                else:
                    out["status_error"] = "status not object"
            except Exception as exc:  # noqa: BLE001
                out["status_error"] = f"invalid status json: {exc!r}"
    m = re.search(r"===LOG===\n(.*?)\n===TRAIN===", text, re.S)
    if m:
        lines = [ln for ln in m.group(1).splitlines() if ln.strip()]
        out["log_tail"] = "\n".join(lines[-60:])
    m = re.search(r"===TRAIN===\n(.*?)\n===PROBE_END===", text, re.S)
    if m:
        rows = []
        for ln in m.group(1).splitlines():
            ln = ln.strip()
            if not ln or ln.startswith("==="):
                continue
            if not ln.startswith("{"):
                continue
            try:
                obj = json.loads(ln)
            except Exception:  # noqa: BLE001
                continue
            if isinstance(obj, dict):
                rows.append(obj)
        out["train_rows"] = rows[-200:]
    return out


def check_rows_health(rows: list[dict], is_s1: bool) -> str | None:
    best = None
    bad_loss_streak = 0
    bad_tok_streak = 0
    tok_hist = []
    for row in rows:
        step = row.get("step", 0)
        loss = row.get("loss")
        tok_s = row.get("tok_s")
        if loss is not None:
            if not schema.is_finite_number(loss):
                return "non_finite_train_loss"
            loss = float(loss)
            if loss > 30.0:
                return "loss_divergence_abs"
            if best is not None and step > 50 and loss > max(2.0 * best, best + 5.0):
                bad_loss_streak += 1
                if bad_loss_streak >= 3:
                    return "loss_divergence"
            else:
                bad_loss_streak = 0
            best = loss if best is None else min(best, loss)
        if row.get("val_loss") is not None:
            if not schema.is_finite_number(row.get("val_loss")):
                return "non_finite_val_loss"
            if float(row["val_loss"]) > 30.0:
                return "loss_divergence_val"
        if tok_s is not None:
            if not schema.is_finite_number(tok_s):
                return "non_finite_tok_s"
            tok_s = float(tok_s)
            tok_hist.append(tok_s)
            if is_s1 and step > 10 and tok_s < 40000.0:
                bad_tok_streak += 1
                if bad_tok_streak >= 2:
                    return "tok_s_below_40000"
            else:
                bad_tok_streak = 0
            if (not is_s1) and step > 20 and len(tok_hist) >= 5:
                # Long S2 runs can be thermally throttled on rented 4090s (observed
                # steady 25-55k tok/s while loss kept decreasing). Only abort on a
                # true near-stall; a 40k floor culled healthy progress.
                if sum(tok_hist[-5:]) / 5.0 < 20000.0:
                    return "tok_s_collapse_5_interval_mean"
    return None


def parse_args(argv=None) -> argparse.Namespace:
    env = os.environ
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--phase", required=True, choices=ALL_PHASES)
    ap.add_argument("--pod-info", default=env.get("SCALE_PROTOCOL_POD_INFO", ""))
    ap.add_argument("--out-dir", default="")
    ap.add_argument("--remote-root", default=schema.WORKSPACE)
    ap.add_argument("--remote-tar", default="")
    ap.add_argument("--poll-seconds", type=float, default=30.0)
    ap.add_argument("--timeout-hours", type=float, default=0.0)
    ap.add_argument("--ssh-key",
                    default=str(Path("~/.ssh/id_ed25519").expanduser()))
    ap.add_argument("--known-hosts-dir",
                    default=str(Path("~/.lium/known_hosts").expanduser()))
    ap.add_argument("--lium-bin", default=env.get("SCALE_PROTOCOL_LIUM_BIN", "lium"))
    ap.add_argument("--python", default=sys.executable)
    ap.add_argument("--aggregate-script", default="")
    ap.add_argument("--local-workspace", default=str(ROOT))
    ap.add_argument("--baseline-artifacts-root", default="")
    ap.add_argument("--variant-126m", default="")
    ap.add_argument("--variant-s4", default="")
    ap.add_argument("--baseline-phase", default="s2_126m")
    ap.add_argument("--destroy-on-failed", action="store_true")
    ap.add_argument("--recover-local", action="store_true")
    args = ap.parse_args(argv)
    # Resolve configs + defaults
    ws = Path(args.local_workspace).resolve()
    args._workspace = ws
    configs = aggregate.load_all_configs(ws)
    if args.phase == "s1":
        pks = list(PHASE_GROUPS["s1"])
        status_key = "s1"
        args._phase_key = "s1"
        cfg0 = configs["s1_lr002"]
    else:
        pks = [args.phase]
        status_key = args.phase
        args._phase_key = args.phase
        cfg0 = configs[args.phase]
    args._configs = configs
    args._phase_keys = pks
    args._cfg0 = cfg0
    args._status_key = status_key
    if not args.remote_root:
        args.remote_root = cfg0["runner"]["workspace"]
    if args.remote_root != cfg0["runner"]["workspace"]:
        ap.error(f"--remote-root {args.remote_root!r} != frozen workspace "
                 f"{cfg0['runner']['workspace']!r}")
    ttl_max = float(cfg0["budget"]["ttl_hours"])
    if args.timeout_hours and args.timeout_hours > ttl_max + 1e-9:
        ap.error(f"--timeout-hours {args.timeout_hours} exceeds frozen TTL {ttl_max}")
    if not args.timeout_hours:
        args.timeout_hours = ttl_max
    tmp_root = Path(os.environ.get("TEMP", os.environ.get("TMP", "."))) / "opencode" / "scale_protocol_watch"
    if not args.out_dir:
        group = "s1" if args.phase == "s1" else args.phase.split("_")[0]
        args.out_dir = str(tmp_root / group)
    if not args.pod_info:
        args.pod_info = str(tmp_root / args.phase / "lium_up_pod.json")
    if not args.remote_tar:
        args.remote_tar = f"{args.remote_root.rstrip('/')}/scale_protocol_results_{args.phase}.tar.gz"
    if not args.aggregate_script:
        args.aggregate_script = str(ws / "research" / "scale_protocol_aggregate.py")
    return args


def _safe_extract(tar_path: Path, dest: Path) -> list[Path]:
    dest.mkdir(parents=True, exist_ok=True)
    files = []
    with tarfile.open(tar_path, "r:gz") as tf:
        for member in tf.getmembers():
            name = member.name
            if "\\" in name:
                raise ValueError(f"unsafe tar member: {name!r}")
            parts = [p for p in name.split("/") if p not in ("", ".")]
            if (not parts or name.startswith("/")
                    or any(p == ".." or ":" in p for p in parts)):
                raise ValueError(f"unsafe tar member: {name!r}")
            target = dest.joinpath(*parts)
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            if not member.isreg():
                raise ValueError(f"unsafe tar member: {name!r}")
            target.parent.mkdir(parents=True, exist_ok=True)
            fh = tf.extractfile(member)
            if fh is None:
                raise ValueError(f"cannot read tar member {name}")
            target.write_bytes(fh.read())
            files.append(target)
    return files


def _file_manifest(root: Path, paths: list[Path]) -> list[dict]:
    out = []
    for p in sorted(paths):
        if p.is_file():
            out.append({"path": p.relative_to(root).as_posix(),
                        "bytes": p.stat().st_size,
                        "sha256": safe_sha256(p)})
    return out


def _console_safe(line: str, encoding: str | None) -> str:
    """Make a UTF-8 log line printable on a legacy console (e.g. cp1254)."""
    enc = encoding or "utf-8"
    return line.encode(enc, errors="backslashreplace").decode(
        enc, errors="replace")


def _resolve_remote_path(remote_root: str, remote: str) -> str:
    """Resolve a remote path against remote_root unless it is absolute."""
    if remote.startswith("/"):
        return remote
    return remote_root.rstrip("/") + "/" + remote.lstrip("/")


def main(argv=None) -> int:
    args = parse_args(argv)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    cfg0 = args._cfg0
    pks = args._phase_keys
    status_key = args._status_key
    prefix = args.phase
    log_path = out_dir / f"{prefix}_watch.log"
    done_path = out_dir / f"{prefix}_watch_done.json"
    fail_path = out_dir / f"{prefix}_watch_failed.json"
    receipt_dir = out_dir / "receipts"
    archive_dir = out_dir / "archive"

    def log(msg: str) -> None:
        line = f"[{now_utc()}] {msg}"
        enc = getattr(sys.stdout, "encoding", None) or "utf-8"
        print(_console_safe(line, enc), flush=True)
        with log_path.open("a", encoding="utf-8", newline="\n") as fh:
            fh.write(line + "\n")

    identity = {"name": None, "pod_id": None, "huid": None, "ip": None,
                "port": None, "price_per_hour": None}
    pod_state = {"removed_attempted": False, "removed_verified": False,
                 "rm_attempts": [], "ps_diag": "", "lium_ps_absent": None}
    monitor = {"polls": 0, "ssh_errors": 0, "peak_tok_s": None,
               "min_tok_s": None, "last_step": 0, "last_loss": None,
               "states_seen": [], "corpus_verified": False,
               "ridge_checks": []}

    def write_receipt(status: str, **extra) -> dict:
        receipt = {
            "schema": WATCH_SCHEMA,
            "harness": schema.EXPECTED_HARNESS,
            "phase": args.phase,
            "phase_keys": pks,
            "status_key": status_key,
            "config_name": cfg0["name"],
            "config_sha256": schema.EXPECTED_CONFIG_RAW_SHA256[pks[0]],
            "seed": cfg0["seed"],
            "created_utc": now_utc(),
            "status": status,
            "pod": identity,
            "pod_removed_attempted": pod_state["removed_attempted"],
            "pod_removed_verified": pod_state["removed_verified"],
            "lium_ps_absent": pod_state["lium_ps_absent"],
            "rm_attempts": pod_state["rm_attempts"],
            "lium_ps_diag": pod_state["ps_diag"][-1000:],
            "monitor": monitor,
            "budget": {
                "cap_usd": cfg0["budget"]["cap_usd"],
                "ttl_hours": cfg0["budget"]["ttl_hours"],
                "watcher_timeout_hours": args.timeout_hours,
            },
            "no_tuning_on_frozen_eval": True,
            "claims": "none: screen/protocol only; no capability/ASI/release claim",
            **extra,
        }
        receipt_dir.mkdir(parents=True, exist_ok=True)
        rp = receipt_dir / f"{prefix}_receipt.json"
        _atomic_write_json(rp, receipt)
        receipt["receipt_path"] = str(rp)
        _atomic_write_json(rp, receipt)
        if status == "complete":
            _atomic_write_json(done_path, receipt)
        else:
            _atomic_write_json(fail_path, receipt)
        return receipt

    def remove_pod(reason: str) -> bool:
        pod_state["removed_attempted"] = True
        if pod_state["removed_verified"]:
            return True
        huid = str(identity.get("huid") or "")
        name = str(identity.get("name") or "")
        pod_id = str(identity.get("pod_id") or "")
        if not all(x.strip() for x in (huid, name, pod_id)):
            log(f"remove_pod: missing identity ({reason})")
            return False
        for attempt in range(1, 5):
            r = run_cmd([args.lium_bin, "rm", "--name-only", huid, "-y"],
                        timeout=60)
            out = ((r.stdout or "") + (r.stderr or "")).strip()
            pod_state["rm_attempts"].append({
                "reason": reason, "attempt": attempt, "target": huid,
                "returncode": r.returncode, "output": out[:300]})
            log(f"lium rm ({reason}) attempt={attempt} target={huid} rc={r.returncode} out={out[:160]}")
            if r.returncode == 0 or "removed" in out.lower():
                break
            time.sleep(0.5 * attempt)
        for attempt in range(1, 6):
            pods, diag = pod_status(args.lium_bin)
            pod_state["ps_diag"] = diag
            absent = pod_absent_from_ps(pods, name, pod_id, huid)
            log(f"lium ps check ({reason}) attempt={attempt} absent={absent} "
                f"diag={diag[:160]}")
            if absent:
                pod_state["removed_verified"] = True
                pod_state["lium_ps_absent"] = True
                return True
            time.sleep(0.5 * attempt)
        pod_state["lium_ps_absent"] = False
        log(f"pod removal NOT verified ({reason})")
        return False

    def ssh_exec(remote: str, timeout: int = 60) -> tuple[int, str]:
        if not identity["ip"] or not identity["port"]:
            return 255, "no ssh identity"
        kh = str(Path(args.known_hosts_dir) / str(identity["pod_id"]))
        cmd = ssh_base(args.ssh_key, identity["ip"], int(identity["port"]), kh)
        r = run_cmd(cmd + [remote], timeout=timeout)
        return r.returncode, (r.stdout or "") + (r.stderr or "")

    def scp_download(remote: str, local: Path, timeout: int = 3600) -> bool:
        local.parent.mkdir(parents=True, exist_ok=True)
        remote = _resolve_remote_path(args.remote_root, remote)
        kh = str(Path(args.known_hosts_dir) / str(identity["pod_id"]))
        base = scp_base(args.ssh_key, identity["ip"], int(identity["port"]), kh)
        r = run_cmd(base + [f"root@{identity['ip']}:{remote}", str(local)],
                    timeout=timeout)
        if r.returncode != 0:
            log(f"scp failed {remote}: {(r.stderr or r.stdout)[:300]}")
            return False
        return local.is_file()

    def probe_remote() -> dict:
        root = shlex.quote(args.remote_root)
        sf = shlex.quote(f"status_{status_key}.json")
        remote = (
            f"cd {root} 2>/dev/null || exit 0; "
            f"echo '===STATUS==='; cat {sf} 2>/dev/null; echo '===END_STATUS==='; "
            "echo '===LOG==='; tail -n 60 runner.log 2>/dev/null; "
            "echo '===TRAIN==='; "
            "for f in checkpoints/*/train_log.jsonl; do "
            "[ -f \"$f\" ] && echo \"===FILE:$f===\" && tail -n 40 \"$f\"; done; "
            "echo '===PROBE_END==='")
        rc, out = ssh_exec(remote, timeout=60)
        if rc != 0:
            return {"ssh_rc": rc, "ssh_error": out[-500:], "status": None,
                    "status_error": f"ssh rc={rc}", "train_rows": [],
                    "log_tail": ""}
        parsed = parse_probe_output(out)
        parsed["ssh_rc"] = 0
        return parsed

    def kill_remote(reason: str) -> None:
        log(f"aborting remote runner ({reason})")
        try:
            ssh_exec("pkill -f scale_protocol_train.py 2>/dev/null; "
                     "pkill -f train_dense_lm.py 2>/dev/null; "
                     "pkill -f scale_protocol_runner.py 2>/dev/null; "
                     "sleep 1; echo KILLED", timeout=30)
        except Exception as exc:  # noqa: BLE001
            log(f"kill_remote error: {exc!r}")

    def download_diagnostics(tag: str) -> list[dict]:
        """Best-effort logs/status/artifacts without checkpoints."""
        root = args.remote_root
        remote_tar = f"{root.rstrip('/')}/scale_protocol_diag_{prefix}_{tag}.tar.gz"
        cmd = (
            f"cd {shlex.quote(root)} && "
            "set --; "
            "[ -d artifacts ] && set -- \"$@\" artifacts; "
            f"[ -f status_{status_key}.json ] && set -- \"$@\" status_{status_key}.json; "
            "[ -f runner.log ] && set -- \"$@\" runner.log; "
            "[ -f runner.prev.log ] && set -- \"$@\" runner.prev.log; "
            "[ $# -gt 0 ] && tar -czf " + shlex.quote(remote_tar) +
            " --exclude='*.pt' --exclude='*.pt.tmp' \"$@\" && echo DIAG_TAR_OK")
        rc, out = ssh_exec(cmd, timeout=120)
        if rc != 0 or "DIAG_TAR_OK" not in out:
            log(f"diagnostics tar not created rc={rc} out={out[-200:]}")
            return []
        local_tar = out_dir / f"{prefix}_diagnostics_{tag}.tar.gz"
        if not scp_download(remote_tar, local_tar, timeout=600):
            return []
        diag_dir = out_dir / f"diagnostics_{tag}"
        try:
            if diag_dir.exists():
                import shutil
                shutil.rmtree(diag_dir)
            files = _safe_extract(local_tar, diag_dir)
            log(f"diagnostics downloaded files={len(files)} bytes={local_tar.stat().st_size}")
            return [{"path": str(p.relative_to(out_dir)).replace("\\", "/"),
                     "bytes": p.stat().st_size, "sha256": safe_sha256(p)}
                    for p in files]
        except Exception as exc:  # noqa: BLE001
            log(f"diagnostics extract failed: {exc!r}")
            return []

    def fail_flow(reason: str, detail: str = "", tag: str = "failed",
                  preserve_pod: bool = False) -> int:
        preserve = bool(preserve_pod and not args.destroy_on_failed)
        if not preserve:
            kill_remote(reason)
        diag_files = download_diagnostics(tag)
        if not preserve and (identity.get("huid") or identity.get("pod_id")):
            remove_pod(reason)
        extra = {}
        if preserve:
            extra = {
                "pod_preserved_for_recovery": True,
                "pod_preserved_reason": reason,
                "remote_root": args.remote_root,
                "recovery_hint": (
                    "Remote pod was intentionally left running to avoid data "
                    "loss after a post-completion download/verification failure; "
                    "retry download or clean up explicitly with lium rm."
                ),
            }
            log(f"pod PRESERVED for recovery reason={reason} "
                f"huid={identity.get('huid')} remote_root={args.remote_root}")
        receipt = write_receipt(
            "failed", reason=reason, detail=detail,
            diagnostics_files=diag_files,
            **extra,
            finished_utc=now_utc())
        log(f"WATCH_FAILED reason={reason} detail={detail[:300]} "
            f"preserved={preserve} removed_verified={pod_state['removed_verified']}")
        return 1

    # Phase/config setup
    log(f"watch start phase={args.phase} out_dir={out_dir} "
        f"remote_root={args.remote_root} timeout_hours={args.timeout_hours} "
        f"cap_usd={cfg0['budget']['cap_usd']}")
    for stale in (done_path, fail_path):
        if stale.exists():
            stale.unlink()

    # Resolve pod identity (unless recover-local)
    if not args.recover_local:
        try:
            info = load_pod_info(Path(args.pod_info))
        except Exception as exc:  # noqa: BLE001
            log(f"cannot load pod info: {exc!r}")
            cleanup = best_effort_pod_info_cleanup(
                args.lium_bin, cfg0["budget"]["pod_name"], log)
            if cleanup.get("identity"):
                identity.update(cleanup["identity"])
            for key in ("removed_attempted", "removed_verified", "rm_attempts",
                        "ps_diag", "lium_ps_absent"):
                pod_state[key] = cleanup["pod_state"][key]
            write_receipt(
                "failed", reason="pod_info_error", detail=str(exc),
                pod_info_cleanup={
                    "attempted": cleanup["attempted"],
                    "matched_unique_pod": cleanup["matched_unique_pod"],
                    "removed_verified": cleanup["removed_verified"],
                    "warning": cleanup["warning"],
                },
                finished_utc=now_utc())
            return 1
        identity.update({k: info[k] for k in ("name", "pod_id", "huid", "ip",
                                              "port", "price_per_hour")})
        expected_name = cfg0["budget"]["pod_name"]
        if identity["name"] != expected_name:
            # Do not touch an unrelated pod; fail closed without rm.
            write_receipt("failed", reason="pod_name_mismatch",
                          detail=f"pod name {identity['name']!r} != frozen "
                                 f"{expected_name!r}")
            log("WATCH_FAILED pod_name_mismatch (no pod touched)")
            return 1
        # Confirm pod visible in lium ps initially (identity check)
        pods, diag = pod_status(args.lium_bin)
        if pods is None:
            return fail_flow("lium_ps_initial_error", diag)
        if pod_absent_from_ps(pods, identity["name"], identity["pod_id"],
                              identity["huid"]):
            return fail_flow("pod_absent_at_watch_start",
                             "pod not present in lium ps --json at watcher start")
        log(f"pod identity verified name={identity['name']} id={identity['pod_id']} "
            f"huid={identity['huid']} ip={identity['ip']} port={identity['port']} "
            f"price={identity.get('price_per_hour')}")
    else:
        # recover-local: identify pod from pod info if available, verify absence
        try:
            info = load_pod_info(Path(args.pod_info))
            identity.update({k: info[k] for k in ("name", "pod_id", "huid", "ip",
                                                  "port", "price_per_hour")})
        except Exception as exc:  # noqa: BLE001
            log(f"recover_local: pod info unavailable ({exc}); "
                "using lium ps only to verify no matching pod")

    start_time = time.time()
    price = identity.get("price_per_hour")
    if not schema.is_finite_number(price) or float(price) <= 0:
        price = float(cfg0["budget"]["price_planning_usd_per_hour"])
    price = float(price)
    cap_usd = float(cfg0["budget"]["cap_usd"])
    max_hours = min(float(args.timeout_hours), cap_usd / price if price > 0 else 1e9)

    if args.recover_local:
        # Verify pod absence (if identity incomplete, check pod name in ps)
        pods, diag = pod_status(args.lium_bin)
        name = identity.get("name") or cfg0["budget"]["pod_name"]
        pod_id = identity.get("pod_id") or ""
        huid = identity.get("huid") or ""
        absent = (pods is not None and not any(
            isinstance(p, dict) and str(p.get("name")) == str(name) for p in pods))
        pod_state["lium_ps_absent"] = absent
        pod_state["removed_verified"] = absent
        pod_state["ps_diag"] = diag
        if not absent:
            return fail_flow("recover_local_pod_still_present",
                             "pod still present; refusing recovery")
        log("recover_local: pod absence verified")
    else:
        # Poll loop
        while True:
            elapsed = time.time() - start_time
            hours = elapsed / 3600.0
            if hours >= max_hours:
                reason = ("ttl_exceeded" if max_hours >= float(args.timeout_hours) - 1e-9
                          else "spend_cap_reached")
                return fail_flow(reason, f"elapsed_hours={hours:.3f} "
                                         f"max_hours={max_hours:.3f} price={price}")
            probe = probe_remote()
            monitor["polls"] += 1
            if probe.get("ssh_rc", 0) != 0:
                monitor["ssh_errors"] += 1
                log(f"poll={monitor['polls']} ssh_rc={probe.get('ssh_rc')} "
                    f"err={probe.get('ssh_error', '')[:160]}")
                # If pod vanished from lium ps while not complete => fail closed
                if monitor["ssh_errors"] >= 3:
                    pods, diag = pod_status(args.lium_bin)
                    if pod_absent_from_ps(pods, identity["name"],
                                          identity["pod_id"], identity["huid"]):
                        pod_state["removed_verified"] = True
                        pod_state["lium_ps_absent"] = True
                        pod_state["ps_diag"] = diag
                        return fail_flow("pod_absent_before_completion",
                                         "SSH unreachable and pod absent from lium ps")
                time.sleep(args.poll_seconds)
                continue
            monitor["ssh_errors"] = 0
            status = probe.get("status")
            if status is None:
                log(f"poll={monitor['polls']} waiting: "
                    f"{probe.get('status_error')}")
                time.sleep(args.poll_seconds)
                continue
            # Validate status identity/schema
            probs, state_name = validate_status_doc(status, status_key, cfg0)
            if state_name not in monitor["states_seen"]:
                monitor["states_seen"].append(state_name)
            if probs:
                return fail_flow("status_validation_failed", "; ".join(probs))
            if state_name in ("training", "evaluating", "complete"):
                # Require fail-closed corpus verification evidence
                if not (status.get("corpus_verified") is True
                        and status.get("corpus_sha256") == schema.EXPECTED_CORPUS_SHA256
                        and status.get("corpus_bytes") == schema.EXPECTED_CORPUS_BYTES
                        and status.get("corpus_tokens") == schema.EXPECTED_CORPUS_TOKENS
                        and isinstance(status.get("corpus_token_min_id"), int)
                        and 0 <= status.get("corpus_token_min_id", -1)
                        and 0 <= status.get("corpus_token_max_id", -1) < schema.EXPECTED_VOCAB):
                    return fail_flow(
                        "corpus_verification_evidence_missing",
                        f"state={state_name} corpus fields missing/mismatch")
                if not monitor["corpus_verified"]:
                    monitor["corpus_verified"] = True
                    monitor["ridge_checks"].append({
                        "corpus_verified": True,
                        "corpus_sha256": status.get("corpus_sha256"),
                        "free_disk_gb": status.get("free_disk_gb"),
                    })
                min_free = float(cfg0["budget"]["min_free_disk_gb"])
                if status.get("free_disk_gb") is not None \
                        and float(status["free_disk_gb"]) < min_free:
                    return fail_flow(
                        "free_disk_below_required",
                        f"free_disk_gb={status.get('free_disk_gb')} < {min_free}")
            rows = probe.get("train_rows") or []
            is_s1 = args.phase == "s1"
            h = check_rows_health(rows, is_s1)
            if rows:
                last = rows[-1]
                if schema.is_finite_number(last.get("tok_s")):
                    ts = float(last["tok_s"])
                    monitor["peak_tok_s"] = (ts if monitor["peak_tok_s"] is None
                                             else max(monitor["peak_tok_s"], ts))
                    monitor["min_tok_s"] = (ts if monitor["min_tok_s"] is None
                                            else min(monitor["min_tok_s"], ts))
                if last.get("step") is not None:
                    monitor["last_step"] = last.get("step")
                if last.get("loss") is not None:
                    monitor["last_loss"] = last.get("loss")
            if h:
                return fail_flow(f"health_{h}",
                                 f"train_log health rule triggered: {h}; "
                                 f"last_step={monitor['last_step']}")
            if state_name == "failed":
                return fail_flow("runner_failed",
                                 str(status.get("error") or status.get("stage")))
            if state_name == "complete" and status_is_complete(status):
                log(f"runner complete status={status_key} step={status.get('step')} "
                    f"elapsed_hours={hours:.3f}")
                break
            if monitor["polls"] == 1 or monitor["polls"] % 10 == 0:
                log(f"poll={monitor['polls']} state={state_name} "
                    f"step={status.get('step')} loss={status.get('loss')} "
                    f"tok_s={status.get('tok_s')} peak_gpu_mib={status.get('peak_gpu_mib')} "
                    f"elapsed_hours={hours:.3f}")
            time.sleep(args.poll_seconds)

    # ---- Local verification / download phase ----
    result: dict = {"reason": None}
    if not args.recover_local:
        # Verify required remote files before tar/checkpoint
        required = [f"artifacts/{status_key}/summary.json",
                    f"status_{status_key}.json"] if status_key == "s1" else [
            f"artifacts/{status_key}/run.json",
            f"artifacts/{status_key}/eval.json",
            f"artifacts/{status_key}/summary.json",
            f"artifacts/{status_key}/checkpoint_meta.json",
            f"status_{status_key}.json",
        ]
        if status_key == "s1":
            required += ["artifacts/s1/s1_decision.json",
                         "artifacts/s1_lr002/run.json",
                         "artifacts/s1_lr002/eval.json",
                         "artifacts/s1_lr002/summary.json"]
        checkpoint_needed = False
        if status_key != "s1":
            cp = cfg0.get("checkpoint_preserve") or {}
            checkpoint_needed = bool(cp.get("watcher_downloads_final_slim_checkpoint"))
            if checkpoint_needed:
                required.append(f"checkpoints/{status_key}/model.pt")
        check_cmd = (f"cd {shlex.quote(args.remote_root)} && "
                     + " && ".join(f"test -s {shlex.quote(f)}" for f in required)
                     + " && echo REQUIRED_OK")
        rc, out = ssh_exec(check_cmd, timeout=60)
        if rc != 0 or "REQUIRED_OK" not in out:
            return fail_flow("remote_required_files_missing",
                             f"rc={rc} out={out[-300:]}",
                             preserve_pod=True)
        # Remote artifacts tar (JSONs/logs only; checkpoints excluded)
        if status_key == "s1":
            paths = ("paths='artifacts/s1 status_s1.json runner.log'; "
                     "for d in artifacts/s1_lr002 artifacts/s1_lr001 artifacts/preflight_s1.json; do "
                     "[ -e \"$d\" ] && paths=\"$paths $d\"; done; "
                     "tar -czf " + shlex.quote(args.remote_tar) + " $paths && echo TAR_OK")
        else:
            pk = status_key
            paths = (f"paths='artifacts/{pk} status_{pk}.json runner.log'; "
                     f"for d in artifacts/preflight_{pk}.json; do "
                     "[ -e \"$d\" ] && paths=\"$paths $d\"; done; "
                     "tar -czf " + shlex.quote(args.remote_tar) + " $paths && echo TAR_OK")
        rc, out = ssh_exec(f"cd {shlex.quote(args.remote_root)} && {paths}",
                           timeout=120)
        if rc != 0 or "TAR_OK" not in out:
            return fail_flow("remote_artifacts_tar_failed",
                             f"rc={rc} out={out[-300:]}", preserve_pod=True)
        local_tar = out_dir / f"{prefix}_results.tar.gz"
        if not scp_download(args.remote_tar, local_tar, timeout=600):
            return fail_flow("artifacts_download_failed", "scp result tar failed",
                             preserve_pod=True)
        archive_dir.mkdir(parents=True, exist_ok=True)
        try:
            files = _safe_extract(local_tar, archive_dir)
        except Exception as exc:  # noqa: BLE001
            return fail_flow("artifacts_extract_failed", str(exc),
                             preserve_pod=True)
        downloaded = _file_manifest(out_dir, [local_tar] + files)
        # Verify local artifacts via schema/aggregate
        try:
            local_probs = []
            cfg_list = [args._configs[pk] for pk in pks]
            if status_key != "s1":
                cfg = args._configs[status_key]
                art = aggregate._load_phase_artifacts(archive_dir / "artifacts", status_key)
                local_probs.extend(art.get("problems", []))
                if art.get("run") is not None:
                    local_probs.extend(schema.validate_run_result(art["run"], cfg))
                if art.get("eval") is not None:
                    local_probs.extend(schema.validate_eval_result(art["eval"], cfg))
                if art.get("run") is None or art.get("eval") is None:
                    local_probs.append("missing run/eval after download")
                if not local_probs:
                    result["run"] = art["run"]
                    result["eval"] = art["eval"]
            else:
                for pk in pks:
                    art = aggregate._load_phase_artifacts(archive_dir / "artifacts", pk)
                    if art.get("run") is not None:
                        local_probs.extend(f"{pk}: {p}" for p in
                                           schema.validate_run_result(art["run"], args._configs[pk]))
                    if art.get("eval") is not None:
                        local_probs.extend(f"{pk}: {p}" for p in
                                           schema.validate_eval_result(art["eval"], args._configs[pk]))
            if local_probs:
                return fail_flow("local_artifact_validation_failed",
                                 "; ".join(local_probs), preserve_pod=True)
            # Checkpoint download if needed
            if checkpoint_needed:
                pk = status_key
                meta_path = archive_dir / "artifacts" / pk / "checkpoint_meta.json"
                meta = schema.strict_json_loads(meta_path.read_bytes(), "checkpoint_meta")
                local_ckpt = out_dir / "checkpoints" / pk / "model.pt"
                ok = False
                if (local_ckpt.is_file()
                        and local_ckpt.stat().st_size == meta.get("bytes")
                        and safe_sha256(local_ckpt) == meta.get("sha256")):
                    log(f"checkpoint reuse verified local={local_ckpt} "
                        f"bytes={local_ckpt.stat().st_size} sha256={meta.get('sha256')}")
                    ok = True
                for attempt in range(1, 4):
                    if ok:
                        break
                    if scp_download(f"checkpoints/{pk}/model.pt", local_ckpt,
                                    timeout=7200):
                        if (local_ckpt.stat().st_size == meta.get("bytes")
                                and safe_sha256(local_ckpt) == meta.get("sha256")):
                            ok = True
                            break
                        log(f"checkpoint verify mismatch attempt={attempt} resetting")
                        local_ckpt.unlink(missing_ok=True)
                if not ok:
                    return fail_flow("checkpoint_download_verify_failed",
                                     "final slim checkpoint missing/sha mismatch",
                                     preserve_pod=True)
                cp_meta_dir = out_dir / "checkpoints" / pk
                (cp_meta_dir / "checkpoint_meta.json").write_text(
                    json.dumps(meta, indent=2, sort_keys=True) + "\n",
                    encoding="utf-8")
                result["checkpoint"] = {
                    "path": str(local_ckpt), "bytes": local_ckpt.stat().st_size,
                    "sha256": meta.get("sha256"), "step": meta.get("step"),
                    "seen": meta.get("seen"),
                }
                downloaded = _file_manifest(out_dir, [local_tar, local_ckpt,
                                                      cp_meta_dir / "checkpoint_meta.json"] + files)
        except Exception as exc:  # noqa: BLE001
            return fail_flow("local_validation_exception", repr(exc),
                             preserve_pod=True)
        result["downloaded_files"] = downloaded
        # Destroy pod immediately now that artifacts (+checkpoint) are verified.
        if not remove_pod("download_verified"):
            rec = write_receipt("failed", reason="pod_removal_not_verified",
                                detail="lium ps absence could not be verified",
                                downloaded_files=downloaded,
                                finished_utc=now_utc())
            log("WATCH_FAILED pod_removal_not_verified")
            return 1
    else:
        result["downloaded_files"] = []

    # ---- Local aggregate (after pod destroyed) ----
    agg_out = out_dir / f"aggregate_{args.phase}.json"
    agg_result = None
    agg_error = None
    try:
        art_root = archive_dir / "artifacts"
        if args.phase == "s1":
            agg_result = aggregate.aggregate_s1(art_root, args._configs)
            # Check on-pod decision consistency if present
            dec_path = art_root / "s1" / "s1_decision.json"
            if dec_path.is_file():
                dec = schema.strict_json_loads(dec_path.read_bytes(), "s1_decision")
                if dec.get("selected_muon_lr") != agg_result.get("selected_muon_lr") \
                        or dec.get("status") != agg_result.get("status"):
                    agg_error = "on-pod s1_decision mismatch with offline aggregate"
        elif args.phase in ("s2_63m", "s3_63m", "s2_126m", "s2_126m_lr001",
                            "s3_126m", "s3_126m_lr001"):
            phase = "s2" if args.phase.startswith("s2_") else "s3"
            if args.phase.endswith("_63m"):
                # validate single 63M artifact; pair gate computed when 126M arrives
                cfg = args._configs[args.phase]
                art = aggregate._load_phase_artifacts(art_root, args.phase)
                probs = art.get("problems", [])
                if art.get("run") is not None:
                    probs += schema.validate_run_result(art["run"], cfg)
                if art.get("eval") is not None:
                    probs += schema.validate_eval_result(art["eval"], cfg)
                agg_result = {
                    "phase": phase, "phase_key": args.phase,
                    "result": "PHASE_VALID_PENDING_PAIR" if not probs else "NO-DATA",
                    "problems": probs, "gate": None,
                    "note": "63M control validated; paired gate computed when 126M artifact is archived under same out-dir",
                }
            else:
                variant = args.phase
                if args.variant_126m and args.variant_126m != variant:
                    variant = args.variant_126m
                agg_result = aggregate.aggregate_paired(
                    art_root, args._configs, phase=phase, variant_126m=variant,
                    require_summary=False)
        elif args.phase.startswith("s4_"):
            variant = args.phase
            if args.variant_s4:
                variant = args.variant_s4
            base_root = Path(args.baseline_artifacts_root) if args.baseline_artifacts_root \
                else out_dir.parent / "s2" / "archive" / "artifacts"
            agg_result = aggregate.aggregate_s4(
                art_root, args._configs, variant=variant,
                baseline_phase=args.baseline_phase,
                baseline_artifacts_root=base_root)
        if agg_result is not None:
            _atomic_write_json(agg_out, agg_result)
    except Exception as exc:  # noqa: BLE001
        agg_error = f"aggregate failed: {exc!r}"
    receipt = write_receipt(
        "complete",
        downloaded_files=result.get("downloaded_files", []),
        checkpoint=result.get("checkpoint"),
        aggregate_path=str(agg_out) if agg_result is not None else None,
        aggregate_result=(agg_result or {}).get("result") if agg_result else None,
        aggregate_problems=(agg_result or {}).get("problems") if agg_result else None,
        aggregate_error=agg_error,
        aggregate_gate=(agg_result or {}).get("gate") if agg_result else None,
        aggregate_resume_binding=(agg_result or {}).get("resume_binding") if agg_result else None,
        finished_utc=now_utc())
    log(f"WATCH_COMPLETE phase={args.phase} result={receipt.get('aggregate_result')} "
        f"removed_verified={pod_state['removed_verified']} "
        f"receipt={receipt['receipt_path']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
