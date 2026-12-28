"""Local fail-closed watcher for the pre-registered 3-seed paired modern-block
retention/non-inferiority confirmation on a single Lium pod.

Self-contained (standard library + the frozen confirmation schema). Polls the
pod's ``/workspace/modernretention/status.json`` and driver liveness over ssh,
waits for the explicit ``state=done`` completion marker with all 12 paired runs
(modern_full, loo_rmsnorm, loo_value_residual, loo_both for seeds
20270108-20270110) complete and no failures, verifies every expected remote
run.json/eval.json/checkpoint/train+eval log exists, downloads the artifacts
tar via scp (excluding large checkpoint weights ``artifacts/*/ckpt/model*.pt``
to keep the download small; final checkpoints stay on the pod until download
and validation complete), extracts safely (rejecting traversal/absolute paths,
links and devices), writes a hashed manifest, validates all 12 run/eval pairs
fail-closed locally, removes the pod with ``lium rm --name-only <huid> -y``
retries (stable exact huid target) and verifies absence via machine-readable
``lium ps --json`` by exact equality on watched id/huid/name fields (never
table text/substrings; nonzero rc, timeout, empty or malformed JSON is NOT
removed), runs the local aggregate/gate, and writes done/failed JSON plus a
log.

Fail-closed behavior:
- stale done/failed/summary/manifest/aggregate-log files are unlinked at start
  and stale done/summary are cleared before any failure result;
- missing pod info -> failed JSON, exit 2; corrupt/partial/multi-pod pod info
  JSON -> failed JSON, exit 2 without traceback;
- pod absence verification requires rc=0 valid JSON list with no exact
  id/huid/name match; errors/empty/malformed JSON never mark removed_verified;
- status ``state=failed`` -> best-effort diagnostics collection (excluding
  checkpoints), pod removal, failed JSON, exit 1;
- driver dead while incomplete -> best-effort diagnostics collection, pod
  removal, failed JSON, exit 1;
- timeout -> pod removal, failed JSON, exit 1;
- remote tar/scp/aggregate timeouts or exceptions are caught, attempt pod
  removal, clear done/summary, write failed JSON, exit 1;
- done JSON is written only when the remote completion marker and required
  files are complete, extracted artifacts validate (12/12 VALID), pod removal
  is verified and the local aggregate exits 0 with a fresh summary whose
  identity, frozen config/manifest SHA-256 pins, integrity_ok, problems, gate
  condition booleans, contrast decisions and overall verdict are all
  consistent. Otherwise failed JSON and exit 1. Console output is encoded with
  errors='replace' (ASCII-safe for Windows cp1254).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import time
from datetime import datetime, timezone
from pathlib import Path

try:
    from research.modern_retention_confirmation_schema import (
        CANDIDATE_ARMS,
        COMPARATOR_ARM,
        EXPECTED_CONFIG_CANONICAL_SHA256,
        EXPECTED_CONFIG_LF_SHA256,
        EXPECTED_HARNESS,
        EXPECTED_NAME,
        EXPECTED_ROUND,
        EXPECTED_SEEDS,
        EXPECTED_SOURCE_MANIFEST_SHA256,
        EXPECTED_TTL_HOURS,
        EXPECTED_WORKSPACE,
        EXPLORATORY_CANDIDATE_ARM,
        PRIMARY_CANDIDATE_ARMS,
        expected_run_order,
        frozen_config_problems,
        load_config_file,
        run_id_for,
        validate_config,
        validate_run_artifacts,
    )
except ImportError:  # pragma: no cover - direct script execution
    from modern_retention_confirmation_schema import (  # type: ignore
        CANDIDATE_ARMS,
        COMPARATOR_ARM,
        EXPECTED_CONFIG_CANONICAL_SHA256,
        EXPECTED_CONFIG_LF_SHA256,
        EXPECTED_HARNESS,
        EXPECTED_NAME,
        EXPECTED_ROUND,
        EXPECTED_SEEDS,
        EXPECTED_SOURCE_MANIFEST_SHA256,
        EXPECTED_TTL_HOURS,
        EXPECTED_WORKSPACE,
        EXPLORATORY_CANDIDATE_ARM,
        PRIMARY_CANDIDATE_ARMS,
        expected_run_order,
        frozen_config_problems,
        load_config_file,
        run_id_for,
        validate_config,
        validate_run_artifacts,
    )

CONFIG_FILENAME = "modern_retention_confirmation_config.json"
RUNNER_FILENAME = "modern_retention_confirmation_runner.py"
SCHEMA_FILENAME = "modern_retention_confirmation_schema.py"
AGGREGATE_FILENAME = "modern_retention_confirmation_aggregate.py"
WATCH_FILENAME = "modern_retention_confirmation_watch.py"
DEFAULT_REMOTE_TAR = "/workspace/modernretention_results.tar.gz"
DEFAULT_POD_INFO_NAME = "lium_modernretention.json"
PREFIX = "modernretention"
EXCLUDED_PATTERNS = ["artifacts/*/ckpt/model*.pt"]
EXPECTED_RUN_IDS = tuple(
    run_id_for(arm, seed) for arm, seed in expected_run_order())


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def default_tmp() -> Path:
    return Path(os.environ.get(
        "TEMP", os.environ.get("TMP", "C:/Users/biris/AppData/Local/Temp")
    )) / "opencode"


def safe_console_text(msg: str) -> str:
    text = str(msg)
    enc = getattr(sys.stdout, "encoding", None) or "utf-8"
    try:
        return text.encode(enc, errors="replace").decode(enc, errors="replace")
    except Exception:  # noqa: BLE001
        return text.encode("ascii", errors="replace").decode("ascii")


def safe_print(msg: str) -> None:
    print(safe_console_text(msg), flush=True)


def run(cmd: list[str], timeout: int = 120) -> subprocess.CompletedProcess:
    return subprocess.run(
        cmd, capture_output=True, text=True, encoding="utf-8",
        errors="replace", timeout=timeout,
    )


def load_info(path: Path) -> tuple[str, int, str, str, str]:
    """Load a SINGLE-pod info JSON fail-closed.

    Accepted shapes: a single pod object, ``{"pod": <pod>}``, or a
    one-element list ``[<pod>]``. Multi-pod lists are rejected outright (no
    arbitrary selection). Returns ``(ip, port, pod_id, name, huid)`` and
    requires exact non-empty id/huid/name/ip and ssh port 22.
    """
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if isinstance(data, dict) and "pod" in data:
        pod = data["pod"]
        if not isinstance(pod, dict):
            raise ValueError(
                f"pod info wrapper 'pod' must be a JSON object in {path}")
    elif isinstance(data, list):
        if len(data) != 1:
            raise ValueError(
                f"pod info JSON list must contain exactly 1 pod, got "
                f"{len(data)} in {path}; save a single-pod info JSON (e.g. "
                f"`lium ps <pod-name> --json` or a {{'pod': <pod>}} wrapper), "
                f"never a raw multi-pod capture")
        pod = data[0]
        if not isinstance(pod, dict):
            raise ValueError(
                f"pod info list entry must be a JSON object in {path}")
    elif isinstance(data, dict):
        pod = data
    else:
        raise ValueError(f"unrecognized pod info JSON in {path}")

    def required_str(key: str) -> str:
        value = pod.get(key)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(
                f"pod info missing/invalid string field {key!r} in {path}")
        return value

    pod_id = required_str("id")
    huid = required_str("huid")
    name = required_str("name")
    ip = required_str("ip")
    ports = pod.get("ports")
    if not isinstance(ports, dict):
        raise ValueError(f"pod info missing/invalid 'ports' object in {path}")
    port = ports.get("22")
    if port is None:
        port = ports.get(22)
    if isinstance(port, dict):
        inner = port
        port = inner.get("host")
        if port is None:
            port = inner.get("port")
    if port is None or isinstance(port, bool):
        raise ValueError(f"no ssh port 22 in pod info {path}")
    try:
        port_int = int(port)
    except (TypeError, ValueError) as exc:
        raise ValueError(
            f"invalid ssh port 22 {port!r} in pod info {path}") from exc
    if not 1 <= port_int <= 65535:
        raise ValueError(
            f"ssh port 22 out of range ({port_int}) in pod info {path}")
    return ip, port_int, pod_id, name, huid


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


def parse_pods_json(raw: str) -> list[dict]:
    """Parse machine-readable ``lium ps --json`` stdout fail-closed.

    Requires a non-empty JSON list of pod record objects, each carrying string
    identity fields id/huid/name. Table text, folded names, empty output, and
    arbitrary JSON shapes are rejected.
    """
    text = raw if isinstance(raw, str) else ""
    if not text.strip():
        raise ValueError("empty lium ps --json stdout")
    data = json.loads(text)
    if not isinstance(data, list):
        raise ValueError(
            f"expected JSON list from lium ps --json, got "
            f"{type(data).__name__}")
    records: list[dict] = []
    for idx, rec in enumerate(data):
        if not isinstance(rec, dict):
            raise ValueError(f"pod record[{idx}] is not a JSON object")
        for key in ("id", "huid", "name"):
            if key not in rec or not isinstance(rec[key], str):
                raise ValueError(
                    f"pod record[{idx}] missing string identity field {key!r}")
        records.append(rec)
    return records


def pod_status(lium_bin: str, timeout: int = 30
               ) -> tuple[list[dict] | None, str]:
    """Query ``lium ps --json`` fail-closed.

    Returns ``(pods, diagnostic)``; ``pods`` is None on any nonzero returncode,
    exception, timeout, empty stdout or malformed/invalid JSON. Never falls
    back to table text or substring matching.
    """
    try:
        r = run([lium_bin, "ps", "--json"], timeout=timeout)
    except subprocess.TimeoutExpired:
        return None, f"lium ps --json timeout after {timeout}s"
    except Exception as exc:  # noqa: BLE001
        return None, f"lium ps --json error: {exc!r}"
    stdout = r.stdout or ""
    stderr = r.stderr or ""
    diag = (f"rc={r.returncode} stdout={stdout.strip()[:2000]!r} "
            f"stderr={stderr.strip()[:500]!r}")
    if r.returncode != 0:
        return None, f"lium ps --json nonzero rc={r.returncode}: {diag}"
    try:
        pods = parse_pods_json(stdout)
    except Exception as exc:  # noqa: BLE001
        return None, f"lium ps --json invalid: {exc!r}; {diag}"
    return pods, diag


def pod_absent_from_ps(pods, name: str, pod_id: str, huid: str) -> bool:
    """True ONLY for a parsed JSON pod list with no exact identity match.

    Identity comparison is exact equality on id/huid/name (never substring).
    Any non-list, malformed record, or missing watched identity is NOT absent.
    """
    if not isinstance(pods, list):
        return False
    if not all(isinstance(x, str) and x.strip()
               for x in (name, pod_id, huid)):
        return False
    for rec in pods:
        if not isinstance(rec, dict):
            return False
        for key in ("id", "huid", "name"):
            if key not in rec or not isinstance(rec[key], str):
                return False
        if (rec.get("id") == pod_id or rec.get("huid") == huid
                or rec.get("name") == name):
            return False
    return True


def build_remote_tar_command(remote_root: str, remote_tar: str) -> str:
    """Remote tar command: exclude checkpoint weights, keep metadata/evidence."""
    return (
        f"tar -czf {remote_tar} "
        f"--exclude='artifacts/*/ckpt/model*.pt' -C {remote_root} "
        f"artifacts status.json runner.out driver.pid "
        f"research/{CONFIG_FILENAME} "
        f"research/{RUNNER_FILENAME} "
        f"research/{SCHEMA_FILENAME} "
        f"research/{AGGREGATE_FILENAME} "
        f"research/{WATCH_FILENAME} "
        f"pins.json"
    )


def build_diagnostics_tar_command(remote_root: str,
                                  diag_tar: str) -> str:
    return (
        f"tar -czf {diag_tar} --ignore-failed-read "
        f"--exclude='artifacts/*/ckpt/model*.pt' -C {remote_root} "
        f"artifacts status.json runner.out driver.pid "
        f"research/{CONFIG_FILENAME} "
        f"research/{RUNNER_FILENAME} "
        f"research/{SCHEMA_FILENAME} "
        f"research/{AGGREGATE_FILENAME} "
        f"research/{WATCH_FILENAME} "
        f"pins.json"
    )


def safe_extract_tar(tar_path: Path, dest_dir: Path) -> list[Path]:
    """Extract only safe regular files/dirs; reject traversal, links, devices.

    Rejects absolute paths, drive/ADS names, any ``..`` path component, and
    symlink/hardlink/device/fifo/other special members. Returns extracted
    regular file paths.
    """
    dest_root = Path(dest_dir).resolve()
    dest_root.mkdir(parents=True, exist_ok=True)
    extracted: list[Path] = []
    with tarfile.open(tar_path, "r:gz") as tf:
        for member in tf.getmembers():
            name = member.name
            if not isinstance(name, str) or not name or "\x00" in name:
                raise ValueError(f"unsafe tar member name {name!r}")
            if name.startswith(("/", "\\")) or re.match(r"^[A-Za-z]:", name):
                raise ValueError(
                    f"absolute tar member path rejected: {name!r}")
            parts = [p for p in re.split(r"[\\/]+", name)
                     if p not in ("", ".")]
            if not parts or any(p == ".." for p in parts):
                raise ValueError(
                    f"path traversal tar member rejected: {name!r}")
            if any(":" in p for p in parts):
                raise ValueError(
                    f"drive/stream tar member rejected: {name!r}")
            if member.issym() or member.islnk() or member.isdev():
                raise ValueError(
                    f"link/device tar member rejected: {name!r} "
                    f"type={member.type!r}")
            if not (member.isreg() or member.isdir()):
                raise ValueError(
                    f"unsupported tar member type rejected: {name!r} "
                    f"type={member.type!r}")
            target = dest_root.joinpath(*parts)
            try:
                target.resolve().relative_to(dest_root)
            except Exception as exc:  # noqa: BLE001
                raise ValueError(
                    f"tar member escapes destination: {name!r}") from exc
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            src_fh = tf.extractfile(member)
            if src_fh is None:
                raise ValueError(f"cannot read tar member {name!r}")
            with src_fh, target.open("wb") as out_fh:
                shutil.copyfileobj(src_fh, out_fh)
            extracted.append(target)
    return extracted


def build_remote_required_files_command(remote_root: str) -> str:
    expected = [
        "status.json",
        "artifacts/pod_summary.json",
        "artifacts/corpus_meta.json",
        "pins.json",
        f"research/{CONFIG_FILENAME}",
        f"research/{RUNNER_FILENAME}",
        f"research/{SCHEMA_FILENAME}",
        f"research/{AGGREGATE_FILENAME}",
        f"research/{WATCH_FILENAME}",
    ]
    for run_id in EXPECTED_RUN_IDS:
        for fname in ("run.json", "eval.json", "ckpt/model.pt",
                      "train_console.log", "eval_console.log"):
            expected.append(f"artifacts/{run_id}/{fname}")
    root = remote_root.rstrip("/")
    checks = []
    for rel in expected:
        checks.append(f"if [ ! -f {root}/{rel} ]; then echo MISSING:{rel}; fi")
    return " ; ".join(checks)


def status_probe_command(remote_root: str) -> str:
    root = remote_root.rstrip("/")
    return (
        f"cat {root}/status.json 2>/dev/null; "
        "printf '\\n__DRIVER_ALIVE__='; "
        f"if [ -f {root}/driver.pid ] && "
        f"kill -0 \"$(cat {root}/driver.pid)\" 2>/dev/null; "
        "then printf '1'; else printf '0'; fi; printf '\\n'"
    )


def parse_status_probe(stdout: str) -> tuple[dict | None, int | None]:
    text = stdout or ""
    lines = text.splitlines()
    alive = None
    status_lines = []
    for line in lines:
        if line.startswith("__DRIVER_ALIVE__="):
            token = line.split("=", 1)[1].strip()
            alive = 1 if token == "1" else 0
        else:
            status_lines.append(line)
    status_text = "\n".join(status_lines).strip()
    st = None
    if status_text:
        try:
            loaded = json.loads(status_text)
            if isinstance(loaded, dict):
                st = loaded
        except Exception:  # noqa: BLE001
            st = None
    return st, alive


def summary_problems(summary_obj, config_path: str | Path) -> list[str]:
    """Fail-closed identity/integrity/gate consistency check of a summary."""
    problems: list[str] = []
    if not isinstance(summary_obj, dict):
        return ["summary is not a JSON object"]
    if summary_obj.get("harness") != EXPECTED_HARNESS:
        problems.append(
            f"summary harness={summary_obj.get('harness')!r} expected "
            f"{EXPECTED_HARNESS!r}")
    if summary_obj.get("round") != EXPECTED_ROUND:
        problems.append(
            f"summary round={summary_obj.get('round')!r} expected "
            f"{EXPECTED_ROUND!r}")
    if summary_obj.get("name") != EXPECTED_NAME:
        problems.append(
            f"summary name={summary_obj.get('name')!r} expected "
            f"{EXPECTED_NAME!r}")
    if summary_obj.get("seeds") != list(EXPECTED_SEEDS):
        problems.append(
            f"summary seeds={summary_obj.get('seeds')!r} expected "
            f"{list(EXPECTED_SEEDS)!r}")
    if summary_obj.get("comparator_arm") != COMPARATOR_ARM:
        problems.append(
            f"summary comparator_arm={summary_obj.get('comparator_arm')!r} "
            f"expected {COMPARATOR_ARM!r}")
    if summary_obj.get("candidate_arms") != list(CANDIDATE_ARMS):
        problems.append("summary candidate_arms mismatch")
    if summary_obj.get("primary_candidate_arms") != list(
            PRIMARY_CANDIDATE_ARMS):
        problems.append("summary primary_candidate_arms mismatch")
    if summary_obj.get("exploratory_candidate_arm") != (
            EXPLORATORY_CANDIDATE_ARM):
        problems.append("summary exploratory_candidate_arm mismatch")
    cfg_path = Path(config_path)
    if not cfg_path.is_file():
        problems.append(f"config missing for summary identity: {cfg_path}")
    else:
        want_sha = hashlib.sha256(cfg_path.read_bytes()).hexdigest()
        if summary_obj.get("config_sha256") != want_sha:
            problems.append(
                f"summary config_sha256={summary_obj.get('config_sha256')!r} "
                f"expected {want_sha!r}")
    if summary_obj.get("config_sha256_lf") != EXPECTED_CONFIG_LF_SHA256:
        problems.append(
            "summary config_sha256_lf="
            f"{summary_obj.get('config_sha256_lf')!r} expected "
            f"{EXPECTED_CONFIG_LF_SHA256!r}")
    if summary_obj.get("config_canonical_sha256") != (
            EXPECTED_CONFIG_CANONICAL_SHA256):
        problems.append(
            "summary config_canonical_sha256="
            f"{summary_obj.get('config_canonical_sha256')!r} expected "
            f"{EXPECTED_CONFIG_CANONICAL_SHA256!r}")
    if summary_obj.get("source_manifest_sha256") != (
            EXPECTED_SOURCE_MANIFEST_SHA256):
        problems.append(
            "summary source_manifest_sha256="
            f"{summary_obj.get('source_manifest_sha256')!r} expected "
            f"{EXPECTED_SOURCE_MANIFEST_SHA256!r}")
    if summary_obj.get("integrity_ok") is not True:
        problems.append(
            f"summary integrity_ok={summary_obj.get('integrity_ok')!r} "
            "must be true")
    if summary_obj.get("integrity_status") != "VALID":
        problems.append("summary integrity_status must be VALID")
    if summary_obj.get("problems") not in ([], None):
        problems.append("summary problems must be empty")
    cfg_val = summary_obj.get("config_validation")
    if not isinstance(cfg_val, dict) or cfg_val.get("ok") is not True:
        problems.append("summary config_validation.ok must be true")
    else:
        for key in ("config_sha256_lf_match",
                    "config_canonical_sha256_match",
                    "source_manifest_sha256_match"):
            if cfg_val.get(key) is not True:
                problems.append(f"summary config_validation.{key} must be true")
    runs = summary_obj.get("runs")
    if not isinstance(runs, dict) or set(runs) != set(EXPECTED_RUN_IDS):
        problems.append(
            "summary runs must contain exactly the 12 expected run ids")
    else:
        for rid in EXPECTED_RUN_IDS:
            rec = runs.get(rid)
            if not isinstance(rec, dict) or rec.get("valid") is not True \
                    or rec.get("status") != "VALID":
                problems.append(f"summary run {rid} must be VALID")
    per_seed = summary_obj.get("per_seed")
    if not isinstance(per_seed, dict) \
            or set(per_seed) != {str(s) for s in EXPECTED_SEEDS}:
        problems.append("summary per_seed must contain exactly the 3 seeds")
    else:
        for seed in EXPECTED_SEEDS:
            rec = per_seed.get(str(seed))
            if not isinstance(rec, dict) or rec.get("status") != "VALID" \
                    or rec.get("all_four_runs_valid") is not True \
                    or rec.get("comparator_valid") is not True:
                problems.append(f"summary per_seed[{seed}] must be VALID")
            elif not isinstance(rec.get("candidates"), dict) \
                    or set(rec["candidates"]) != set(CANDIDATE_ARMS) \
                    or any(c.get("valid") is not True
                           or c.get("status") != "VALID"
                           for c in rec["candidates"].values()):
                problems.append(
                    f"summary per_seed[{seed}] candidates must be VALID")
    agg = summary_obj.get("aggregate")
    if not isinstance(agg, dict):
        problems.append("summary aggregate missing or not object")
    else:
        if agg.get("n_runs_total") != 12 or agg.get("n_runs_valid") != 12:
            problems.append("summary aggregate must report 12/12 valid runs")
        if agg.get("n_seeds") != 3 or agg.get("n_seeds_valid") != 3:
            problems.append("summary aggregate must report 3/3 valid seeds")
    contrasts = summary_obj.get("contrasts")
    decisions: dict[str, str] = {}
    if not isinstance(contrasts, dict) \
            or set(contrasts) != set(CANDIDATE_ARMS):
        problems.append(
            "summary contrasts must contain exactly the 3 candidate arms")
    else:
        for arm in CANDIDATE_ARMS:
            rec = contrasts.get(arm)
            if not isinstance(rec, dict):
                problems.append(f"summary contrast {arm} not object")
                continue
            decision = rec.get("decision")
            if decision not in ("NONINFERIOR", "RETAINED"):
                problems.append(
                    f"summary contrast {arm} decision={decision!r} expected "
                    "NONINFERIOR or RETAINED")
                continue
            decisions[arm] = decision
            if rec.get("status") != decision:
                problems.append(f"summary contrast {arm} status mismatch")
            if rec.get("noninferior") is not (decision == "NONINFERIOR"):
                problems.append(
                    f"summary contrast {arm} noninferior inconsistent")
            if rec.get("gate_pass") is not (decision == "NONINFERIOR"):
                problems.append(
                    f"summary contrast {arm} gate_pass inconsistent")
            if rec.get("retained") is not (decision == "RETAINED"):
                problems.append(
                    f"summary contrast {arm} retained inconsistent")
            if rec.get("supported_for_simplification") is not (
                    decision == "NONINFERIOR"):
                problems.append(
                    f"summary contrast {arm} supported_for_simplification "
                    "inconsistent")
            exploratory = arm == EXPLORATORY_CANDIDATE_ARM
            if rec.get("is_exploratory") is not exploratory:
                problems.append(
                    f"summary contrast {arm} is_exploratory wrong")
            if rec.get("prospective_evidence_only") is not exploratory:
                problems.append(
                    f"summary contrast {arm} prospective_evidence_only wrong")
            want_class = ("exploratory_combined" if exploratory
                          else "primary_retention_candidate")
            if rec.get("classification") != want_class:
                problems.append(
                    f"summary contrast {arm} classification="
                    f"{rec.get('classification')!r} expected {want_class!r}")
            cond = rec.get("conditions")
            if not isinstance(cond, dict):
                problems.append(f"summary contrast {arm} conditions missing")
            else:
                for key in ("all_runs_valid", "all_three_seeds_valid",
                            "all_per_seed_deltas_lte_margin",
                            "mean_delta_lte_margin", "integrity_ok"):
                    if not isinstance(cond.get(key), bool):
                        problems.append(
                            f"summary contrast {arm} conditions.{key} must "
                            "be boolean")
                if decision == "NONINFERIOR":
                    if not all(cond.get(k) is True for k in (
                            "all_runs_valid", "all_three_seeds_valid",
                            "all_per_seed_deltas_lte_margin",
                            "mean_delta_lte_margin", "integrity_ok")):
                        problems.append(
                            f"summary contrast {arm} NONINFERIOR requires "
                            "all conditions true")
                elif decision == "RETAINED":
                    if cond.get("all_runs_valid") is not True \
                            or cond.get("all_three_seeds_valid") is not True \
                            or cond.get("integrity_ok") is not True:
                        problems.append(
                            f"summary contrast {arm} RETAINED requires "
                            "valid integrity and 3 seeds")
                    if cond.get("all_per_seed_deltas_lte_margin") is not False \
                            and cond.get("mean_delta_lte_margin") is not False:
                        problems.append(
                            f"summary contrast {arm} RETAINED requires at "
                            "least one non-inferiority condition false")
            ds = rec.get("per_seed_deltas_nats")
            if not isinstance(ds, list) or len(ds) != 3 \
                    or any(not isinstance(x, (int, float))
                           or isinstance(x, bool) for x in ds):
                problems.append(
                    f"summary contrast {arm} per_seed_deltas_nats invalid")
    overall = summary_obj.get("overall")
    if not isinstance(overall, dict):
        problems.append("summary overall missing or not object")
    else:
        verdict = overall.get("verdict")
        if verdict not in ("ALL_NONINFERIOR", "MIXED", "ALL_RETAINED"):
            problems.append(
                f"summary overall.verdict={verdict!r} expected "
                "ALL_NONINFERIOR/MIXED/ALL_RETAINED")
        if overall.get("integrity_ok") is not True:
            problems.append("summary overall.integrity_ok must be true")
        cond = overall.get("conditions")
        if not isinstance(cond, dict):
            problems.append("summary overall.conditions missing")
        else:
            for key in ("config_valid", "all_12_runs_valid",
                        "all_3_seeds_valid", "no_extra_artifacts",
                        "integrity_ok"):
                if cond.get(key) is not True:
                    problems.append(
                        f"summary overall.conditions.{key} must be true")
        if len(decisions) == len(CANDIDATE_ARMS):
            want_verdict = (
                "ALL_NONINFERIOR"
                if all(v == "NONINFERIOR" for v in decisions.values())
                else "ALL_RETAINED"
                if all(v == "RETAINED" for v in decisions.values())
                else "MIXED")
            if verdict != want_verdict:
                problems.append(
                    f"summary overall.verdict={verdict!r} inconsistent with "
                    f"contrast decisions {decisions!r} (want {want_verdict!r})")
            n_inf = [a for a, v in decisions.items() if v == "NONINFERIOR"]
            n_ret = [a for a, v in decisions.items() if v == "RETAINED"]
            if overall.get("noninferior_candidates") != n_inf:
                problems.append(
                    "summary overall.noninferior_candidates inconsistent")
            if overall.get("retained_candidates") != n_ret:
                problems.append(
                    "summary overall.retained_candidates inconsistent")
            if overall.get("no_data_candidates") != []:
                problems.append(
                    "summary overall.no_data_candidates must be empty")
            prim = overall.get("primary_decisions")
            if not isinstance(prim, dict) or any(
                    prim.get(a) != decisions.get(a)
                    for a in PRIMARY_CANDIDATE_ARMS):
                problems.append(
                    "summary overall.primary_decisions inconsistent")
            if overall.get("exploratory_decision") != decisions.get(
                    EXPLORATORY_CANDIDATE_ARM):
                problems.append(
                    "summary overall.exploratory_decision inconsistent")
    return problems


def _atomic_write_json(path: Path, obj: dict) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=True, indent=2,
                              sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def _unlink_if_exists(path: Path, log_fn=None) -> None:
    try:
        if path.exists():
            path.unlink()
    except Exception as exc:  # noqa: BLE001
        if log_fn is not None:
            log_fn(f"unlink failed path={path} err={exc!r}")


def parse_args(argv=None) -> argparse.Namespace:
    here = Path(__file__).resolve().parent
    tmp = default_tmp()
    env = os.environ
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--pod-info",
        default=env.get("MODERNRETENTION_POD_INFO",
                        str(tmp / DEFAULT_POD_INFO_NAME)),
        help="single-pod JSON file: one pod object, {pod: <pod>} wrapper, or "
             "one-element list from `lium ps <pod> --json` "
             f"(default: <tmp>/{DEFAULT_POD_INFO_NAME})")
    ap.add_argument(
        "--out-dir",
        default=env.get("MODERNRETENTION_WATCH_DIR", ""),
        help="directory for log/artifacts/summary "
             "(default: pod-info directory)")
    ap.add_argument(
        "--remote-root",
        default=env.get("MODERNRETENTION_REMOTE_ROOT",
                        EXPECTED_WORKSPACE))
    ap.add_argument(
        "--remote-tar",
        default=env.get("MODERNRETENTION_REMOTE_TAR",
                        DEFAULT_REMOTE_TAR))
    ap.add_argument(
        "--poll-seconds", type=float,
        default=float(env.get("MODERNRETENTION_POLL_SECONDS", "60")))
    ap.add_argument(
        "--timeout-hours", type=float,
        default=float(env.get("MODERNRETENTION_TIMEOUT_HOURS",
                              str(EXPECTED_TTL_HOURS))))
    ap.add_argument(
        "--ssh-key",
        default=env.get("MODERNRETENTION_SSH_KEY",
                        str(Path("~/.ssh/id_ed25519").expanduser())))
    ap.add_argument(
        "--known-hosts-dir",
        default=env.get("MODERNRETENTION_KNOWN_HOSTS_DIR",
                        str(Path("~/.lium/known_hosts").expanduser())))
    ap.add_argument(
        "--lium-bin", default=env.get("MODERNRETENTION_LIUM_BIN", "lium"))
    ap.add_argument("--python", default=sys.executable)
    ap.add_argument(
        "--aggregate-script",
        default=str(here / AGGREGATE_FILENAME))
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
    log_path = out_dir / f"{PREFIX}_watch.log"
    done_path = out_dir / f"{PREFIX}_watch_done.json"
    fail_path = out_dir / f"{PREFIX}_watch_failed.json"
    art_tar = out_dir / f"{PREFIX}_results.tar.gz"
    art_dir = out_dir / f"{PREFIX}_artifacts"
    diag_tar = out_dir / f"{PREFIX}_diagnostics.tar.gz"
    diag_dir = out_dir / f"{PREFIX}_diagnostics"
    summary_path = out_dir / f"{PREFIX}_summary.json"
    agg_log = out_dir / f"{PREFIX}_aggregate.log"
    manifest_path = out_dir / f"{PREFIX}_artifacts_manifest.json"

    def log(msg: str) -> None:
        line = f"{now_utc()} {msg}"
        safe_print(line)
        with log_path.open("a", encoding="utf-8") as fh:
            fh.write(line + "\n")

    # Clear stale result files before starting a new watch. This prevents a
    # previous done/failed/summary from masquerading as the current result.
    for stale in (done_path, fail_path, summary_path, manifest_path,
                  agg_log, diag_tar):
        _unlink_if_exists(stale, log)

    if not pod_info.is_file():
        for stale in (done_path, fail_path, summary_path):
            _unlink_if_exists(stale, log)
        _atomic_write_json(fail_path, {
            "ts": now_utc(), "harness": EXPECTED_HARNESS,
            "reason": "pod_info_missing", "detail": str(pod_info),
            "pod": None, "ip": None,
        })
        log(f"pod info not found: {pod_info}")
        return 2

    try:
        ip, port, pod_id, name, huid = load_info(pod_info)
    except Exception as exc:  # noqa: BLE001
        for stale in (done_path, fail_path, summary_path):
            _unlink_if_exists(stale, log)
        _atomic_write_json(fail_path, {
            "ts": now_utc(), "harness": EXPECTED_HARNESS,
            "reason": "pod_info_invalid", "detail": repr(exc),
            "pod": None, "ip": None,
        })
        log(f"pod info invalid: {pod_info}: {exc!r}")
        return 2
    kh = str(Path(args.known_hosts_dir).expanduser() / pod_id)
    key = str(Path(args.ssh_key).expanduser())
    remote_root = args.remote_root.rstrip("/")
    pod_state = {
        "removed_attempted": False,
        "removed_verified": False,
        "ps": "",
        "rm_attempts": [],
    }

    def log_pod_ps(ps_text: str) -> None:
        pod_state["ps"] = ps_text
        log("LIUM_PS_AFTER_RM " +
            " | ".join(x.strip() for x in ps_text.splitlines()
                       if x.strip())[:500])

    def remove_pod(reason: str) -> bool:
        pod_state["removed_attempted"] = True
        if pod_state["removed_verified"]:
            log(f"pod removal already verified ({reason})")
            return True
        for attempt in range(1, 4):
            try:
                rr = run([args.lium_bin, "rm", "--name-only", huid, "-y"],
                         timeout=60)
                out = (rr.stdout + rr.stderr).strip()
                pod_state["rm_attempts"].append(
                    {"reason": reason, "attempt": attempt,
                     "target": huid,
                     "returncode": rr.returncode, "output": out[:300]})
                log(f"lium rm ({reason}) attempt={attempt} target={huid} "
                    f"rc={rr.returncode} out={out[:200]}")
                if rr.returncode == 0 or "removed" in out.lower():
                    break
            except subprocess.TimeoutExpired:
                pod_state["rm_attempts"].append(
                    {"reason": reason, "attempt": attempt,
                     "target": huid, "returncode": None, "output": "timeout"})
                log(f"lium rm ({reason}) attempt={attempt} target={huid} "
                    f"timeout")
            except Exception as exc:  # noqa: BLE001
                pod_state["rm_attempts"].append(
                    {"reason": reason, "attempt": attempt,
                     "target": huid, "returncode": None,
                     "output": repr(exc)})
                log(f"lium rm ({reason}) attempt={attempt} target={huid} "
                    f"error {exc!r}")
            time.sleep(0.5 * attempt)
        for attempt in range(1, 4):
            pods, ps_diag = pod_status(args.lium_bin)
            log_pod_ps(ps_diag)
            if pod_absent_from_ps(pods, name, pod_id, huid):
                pod_state["removed_verified"] = True
                log(f"pod absence verified via lium ps --json ({reason})")
                return True
            time.sleep(0.5 * attempt)
        log(f"pod removal NOT verified ({reason})")
        return False

    def collect_diagnostics(reason: str) -> None:
        diag_remote = f"{remote_root}/diagnostics.tar.gz"
        try:
            r = run(ssh_cmd(key, ip, port, kh,
                            build_diagnostics_tar_command(remote_root,
                                                          diag_remote)),
                    timeout=180)
            if r.returncode != 0:
                log(f"diagnostics tar rc={r.returncode} "
                    f"err={r.stderr.strip()[:200]}")
                return
            if diag_tar.exists():
                diag_tar.unlink()
            r2 = run(scp_cmd(key, ip, port, kh, diag_remote, str(diag_tar)),
                     timeout=600)
            if r2.returncode != 0:
                log(f"diagnostics scp rc={r2.returncode} "
                    f"err={r2.stderr.strip()[:200]}")
                return
            if diag_dir.exists():
                shutil.rmtree(diag_dir)
            diag_dir.mkdir(parents=True)
            safe_extract_tar(diag_tar, diag_dir)
            files = sorted(p for p in diag_dir.rglob("*") if p.is_file())
            log(f"diagnostics collected ({reason}) files={len(files)} "
                f"bytes={sum(p.stat().st_size for p in files)}")
        except Exception as exc:  # noqa: BLE001
            log(f"diagnostics collection failed ({reason}): {exc!r}")

    def fail(reason: str, detail: str | None = None, **extra) -> int:
        for stale in (done_path, summary_path):
            _unlink_if_exists(stale, log)
        remove_pod(reason)
        msg = {
            "ts": now_utc(), "harness": EXPECTED_HARNESS,
            "reason": reason, "detail": detail,
            "pod": name, "pod_id": pod_id, "pod_huid": huid, "ip": ip,
            "pod_removed_attempted": pod_state["removed_attempted"],
            "pod_removed_verified": pod_state["removed_verified"],
            "pod_ps": pod_state["ps"],
            "rm_attempts": pod_state["rm_attempts"],
            **extra,
        }
        _atomic_write_json(fail_path, msg)
        log(f"WATCH_FAILED reason={reason} detail={detail!r}")
        return 1

    log(f"WATCH_START harness={EXPECTED_HARNESS} name={EXPECTED_NAME} "
        f"pod={name} id={pod_id} huid={huid} ip={ip} port={port} "
        f"out_dir={out_dir} remote_root={remote_root} "
        f"expected_runs={list(EXPECTED_RUN_IDS)}")

    deadline = time.time() + max(0.01, args.timeout_hours) * 3600.0
    final_state = ""
    last_status = None
    last_alive = None
    while time.time() < deadline:
        try:
            r = run(ssh_cmd(key, ip, port, kh,
                            status_probe_command(remote_root)), timeout=40)
            if r.returncode != 0:
                log(f"status rc={r.returncode} err={r.stderr.strip()[:300]}")
                time.sleep(args.poll_seconds)
                continue
            st, alive = parse_status_probe(r.stdout)
            last_alive = alive
            if st is None:
                log(f"status unparseable alive={alive} "
                    f"out={r.stdout.strip()[:200]!r}")
                if alive == 0:
                    collect_diagnostics("driver_stopped_incomplete")
                    return fail("driver_stopped_incomplete",
                                "status unreadable and driver not alive")
                time.sleep(args.poll_seconds)
                continue
            last_status = st
        except subprocess.TimeoutExpired:
            log("status probe timeout")
            time.sleep(args.poll_seconds)
            continue
        except Exception as exc:  # noqa: BLE001
            log(f"status error {exc!r}")
            time.sleep(args.poll_seconds)
            continue
        state = st.get("state", "")
        log(
            f"state={state} alive={last_alive} run={st.get('run_id')} "
            f"arm={st.get('arm')} seed={st.get('seed')} step={st.get('step')} "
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
            collect_diagnostics("runner_failed")
            return fail("runner_failed", "runner status state=failed",
                        status=st, alive=last_alive)
        if last_alive == 0:
            collect_diagnostics("driver_stopped_incomplete")
            return fail("driver_stopped_incomplete",
                        "driver pid not alive while status incomplete",
                        status=st, alive=last_alive)
        time.sleep(args.poll_seconds)

    if final_state != "done":
        return fail("watch_timeout", "watch deadline reached",
                    status=last_status, alive=last_alive)

    # Verify explicit completion marker identity and required run set.
    status_problems: list[str] = []
    if last_status.get("harness") != EXPECTED_HARNESS:
        status_problems.append(
            f"status harness={last_status.get('harness')!r}")
    if last_status.get("name") != EXPECTED_NAME:
        status_problems.append(f"status name={last_status.get('name')!r}")
    if last_status.get("round") != EXPECTED_ROUND:
        status_problems.append(f"status round={last_status.get('round')!r}")
    if last_status.get("seeds") != list(EXPECTED_SEEDS):
        status_problems.append(f"status seeds={last_status.get('seeds')!r}")
    if last_status.get("config_sha256_lf") != EXPECTED_CONFIG_LF_SHA256:
        status_problems.append("status config_sha256_lf mismatch")
    if last_status.get("config_canonical_sha256") != (
            EXPECTED_CONFIG_CANONICAL_SHA256):
        status_problems.append("status config_canonical_sha256 mismatch")
    if last_status.get("source_manifest_sha256") != (
            EXPECTED_SOURCE_MANIFEST_SHA256):
        status_problems.append("status source_manifest_sha256 mismatch")
    raw_status_sha = last_status.get("config_sha256")
    if not isinstance(raw_status_sha, str) or len(raw_status_sha) != 64 \
            or any(c not in "0123456789abcdef" for c in raw_status_sha.lower()):
        status_problems.append("status config_sha256 invalid")
    if last_status.get("failed"):
        status_problems.append(
            f"status failed not empty: {last_status.get('failed')!r}")
    if last_status.get("completed_runs") != list(EXPECTED_RUN_IDS):
        status_problems.append(
            "status completed_runs does not equal the 12 expected run ids in "
            f"order: {last_status.get('completed_runs')!r}")
    if last_status.get("total_runs") != len(EXPECTED_RUN_IDS):
        status_problems.append("status total_runs != 12")
    if status_problems:
        return fail("status_completion_invalid", "; ".join(status_problems),
                    status=last_status)

    # Remote required files (including final checkpoints and logs) must all
    # exist before the watcher downloads artifacts and destroys the pod.
    try:
        rr = run(ssh_cmd(key, ip, port, kh,
                         build_remote_required_files_command(remote_root)),
                 timeout=90)
    except subprocess.TimeoutExpired as exc:
        return fail("remote_required_check_timeout", str(exc))
    except Exception as exc:  # noqa: BLE001
        return fail("remote_required_check_error", repr(exc))
    if rr.returncode != 0:
        return fail("remote_required_check_failed",
                    rr.stderr.strip()[:500], returncode=rr.returncode)
    missing = [line.strip()[len("MISSING:"):]
               for line in (rr.stdout or "").splitlines()
               if line.strip().startswith("MISSING:")]
    if missing:
        return fail("remote_required_files_missing", missing[:50],
                    missing_count=len(missing))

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
        safe_extract_tar(art_tar, art_dir)
        files = sorted(p for p in art_dir.rglob("*") if p.is_file())
        recs = [{
            "path": p.relative_to(art_dir).as_posix(),
            "bytes": p.stat().st_size,
            "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
        } for p in files]
        _atomic_write_json(manifest_path, {
            "harness": EXPECTED_HARNESS,
            "round": EXPECTED_ROUND,
            "name": EXPECTED_NAME,
            "seeds": list(EXPECTED_SEEDS),
            "generated_utc": now_utc(),
            "tar_path": str(art_tar),
            "tar_bytes": art_tar.stat().st_size,
            "tar_sha256": hashlib.sha256(art_tar.read_bytes()).hexdigest(),
            "excluded_patterns": list(EXCLUDED_PATTERNS),
            "exclusion_note": (
                "Final checkpoints (artifacts/*/ckpt/model*.pt) are excluded "
                "from the local artifact download by frozen watcher policy; "
                "they remain on the pod until download+validation succeed and "
                "are checked remotely for existence before download."
            ),
            "count": len(recs),
            "bytes": sum(x["bytes"] for x in recs),
            "files": recs,
        })
    except Exception as exc:  # noqa: BLE001
        return fail("extract_failed", repr(exc))
    log(f"extracted files={len(recs)} bytes={sum(x['bytes'] for x in recs)}")

    # Local completeness/validity: status, pod summary, harness pins, logs,
    # 12 run+eval pairs.
    local_problems: list[str] = []
    for rel in (
            "status.json", "artifacts/pod_summary.json", "artifacts/corpus_meta.json",
            "pins.json",
            f"research/{CONFIG_FILENAME}", f"research/{RUNNER_FILENAME}",
            f"research/{SCHEMA_FILENAME}", f"research/{AGGREGATE_FILENAME}",
            f"research/{WATCH_FILENAME}"):
        if not (art_dir / rel).is_file():
            local_problems.append(f"missing extracted {rel}")
    cfg_local, cfg_err = load_config_file(args.config)
    if cfg_err or cfg_local is None:
        local_problems.append(f"local config failed: {cfg_err}")
    else:
        raw_cfg = Path(args.config).read_bytes()
        local_problems.extend(validate_config(cfg_local))
        local_problems.extend(frozen_config_problems(cfg_local, raw_cfg))
    artifacts_subdir = (art_dir / "artifacts"
                        if (art_dir / "artifacts").is_dir() else art_dir)
    if not local_problems and isinstance(cfg_local, dict):
        for arm_name, seed in expected_run_order():
            rid = run_id_for(arm_name, seed)
            rdir = artifacts_subdir / rid
            for fname in ("run.json", "eval.json", "train_console.log",
                          "eval_console.log"):
                if not (rdir / fname).is_file():
                    local_problems.append(f"missing {rid}/{fname}")
            rec = validate_run_artifacts(cfg_local, arm_name, seed, rdir)
            if not rec["valid"]:
                local_problems.extend(rec["problems"])
    if local_problems:
        return fail("artifacts_invalid", "; ".join(local_problems)[:1000],
                    problems=local_problems[:100])

    # Download + local validation complete; only now destroy the pod (final
    # checkpoints stayed on the pod until download completed).
    if not remove_pod("download_ok"):
        return fail("pod_removal_unverified",
                    "lium ps still shows pod or removal not verified",
                    pod_ps=pod_state["ps"])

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
    ra = None
    try:
        ra = run(agg, timeout=1200)
        agg_log.write_text((ra.stdout or "") + "\n" + (ra.stderr or ""),
                           encoding="utf-8")
        log(f"aggregate rc={ra.returncode}")
        agg_rc = ra.returncode
    except subprocess.TimeoutExpired as exc:
        agg_log.write_text(f"aggregate timeout: {exc!r}\n", encoding="utf-8")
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
        "round": EXPECTED_ROUND,
        "name": EXPECTED_NAME,
        "seeds": list(EXPECTED_SEEDS),
        "comparator_arm": summary_obj.get("comparator_arm"),
        "candidate_arms": summary_obj.get("candidate_arms"),
        "primary_candidate_arms": summary_obj.get("primary_candidate_arms"),
        "exploratory_candidate_arm":
            summary_obj.get("exploratory_candidate_arm"),
        "pod": name,
        "pod_id": pod_id,
        "pod_huid": huid,
        "ip": ip,
        "artifact_files": len(recs),
        "artifact_bytes": sum(x["bytes"] for x in recs),
        "artifact_manifest": str(manifest_path),
        "excluded_patterns": list(EXCLUDED_PATTERNS),
        "summary_exists": True,
        "summary_harness": summary_obj.get("harness"),
        "summary_round": summary_obj.get("round"),
        "summary_seeds": summary_obj.get("seeds"),
        "summary_overall": summary_obj.get("overall"),
        "summary_contrasts": summary_obj.get("contrasts"),
        "summary_aggregate": summary_obj.get("aggregate"),
        "summary_config_sha256": summary_obj.get("config_sha256"),
        "summary_config_sha256_lf": summary_obj.get("config_sha256_lf"),
        "summary_source_manifest_sha256":
            summary_obj.get("source_manifest_sha256"),
        "aggregate_rc": agg_rc,
        "pod_removed_attempted": pod_state["removed_attempted"],
        "pod_removed_verified": pod_state["removed_verified"],
        "pod_ps": pod_state["ps"],
        "rm_attempts": pod_state["rm_attempts"],
    }
    _atomic_write_json(done_path, done)
    log("WATCH_DONE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
