"""Local fail-closed watcher for the pre-registered EMA weight-averaging
package (Phase A screen + Phase B paired confirmation, two candidate
configs) on a Lium pod.

Self-contained (standard library + the frozen ema schema). Select
the phase via CLI:
  --phase screen
  --phase confirmation --candidate ema_0p995
  --phase confirmation --candidate ema_0p999
or ``--config PATH``. Output artifacts and done/failed/summary files are
phase-specific so screen and confirmation results never collide.

Behavior summary:
- polls phase-scoped ``status_<phase_key>.json`` and ``driver_<phase_key>.pid``;
- requires explicit ``state=done`` with the exact expected runs in order, empty
  failed map and verified frozen config hashes;
- verifies every expected remote run.json/eval.json/checkpoint/log exists
  (checkpoint model.pt must be non-empty) BEFORE download;
- downloads the phase artifacts tar via scp (excluding checkpoint weights),
  extracts safely, hashes a manifest that records pod identity, validates all
  expected run/eval pairs locally with the same fail-closed schema as the
  aggregate, only then removes the pod (``lium rm --name-only <huid> -y``
  retries + exact ``lium ps --json`` identity absence verification);
- runs the phase aggregate, validates summary identity/integrity/verdict, and
  writes phase-specific done JSON only when aggregate rc=0 and the summary is
  valid; else clears stale done/summary, writes failed JSON and exits 1.
  Screen NO-GO (valid runs, gate_pass=false, selected null) and confirmation
  FAIL (valid runs, gate unmet) complete with rc=0 and done JSON; NO-DATA
  fails closed with rc=1 and pod cleanup. Only a screen summary with
  integrity_ok=true, verdict CANDIDATE_SELECTED, gate_pass=true and
  selected_candidate in the two candidates may launch a confirmation pod;
- failure/timeout paths always attempt pod removal (timeout cleanup policy =
  watcher timeout equals frozen TTL; no idle pods left);
- handles pod already gone: if SSH fails and ``lium ps --json`` proves the
  exact pod is absent, local extracted artifacts+manifest are validated and
  aggregated without the pod; also ``--recover-local`` recovers after a
  watcher crash following pod download/removal without needing the pod
  (identity from manifest, absence re-verified via lium ps --json);
- console output is ASCII-safe for Windows cp1254 (errors='replace'); JSON
  files are written ASCII-escaped and atomically.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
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
    from research.ema_schema import (
        ALL_ARMS,
        CANDIDATES,
        CANDIDATE_TO_ARM,
        CONFIRM_NONINFERIORITY_MARGIN_NATS,
        CONFIRM_SUPERIORITY_THRESHOLD_NATS,
        CONTROL_ARM,
        EXPECTED_ARMS,
        EXPECTED_BASE_COMMIT,
        EXPECTED_CANDIDATE,
        EXPECTED_CONFIG_CANONICAL_SHA256,
        EXPECTED_CONFIG_FILE,
        EXPECTED_CONFIG_LF_SHA256,
        EXPECTED_GATE_TYPE,
        EXPECTED_HARNESS,
        EXPECTED_NAME,
        EXPECTED_PHASE,
        EXPECTED_SEEDS,
        EXPECTED_SOURCE_MANIFEST_SHA256,
        EXPECTED_TTL_HOURS,
        EMA_DECAY_BY_ARM,
        EXPECTED_WORKSPACE,
        PHASE_KEYS,
        PRACTICAL_TIE_THRESHOLD_NATS,
        SCREEN_KEY,
        SCREEN_REPORT_ARMS,
        TIE_BREAK_PRIORITY,
        THRESHOLD_FLOAT_TOL,
        UMBRELLA_CONFIG_FILE,
        artifact_set_problems,
        config_canonical_sha256,
        confirmation_gate,
        expected_run_ids,
        expected_run_order_from_cfg,
        frozen_config_problems,
        lf_normalized_sha256,
        load_config_file,
        load_json_strict,
        resolve_config_path,
        run_id_for,
        screen_selection,
        sha256_bytes,
        source_manifest_sha256,
        validate_config,
        validate_run_artifacts,
    )
except ImportError:  # pragma: no cover - direct script execution
    from ema_schema import (  # type: ignore
        ALL_ARMS,
        CANDIDATES,
        CANDIDATE_TO_ARM,
        CONFIRM_NONINFERIORITY_MARGIN_NATS,
        CONFIRM_SUPERIORITY_THRESHOLD_NATS,
        CONTROL_ARM,
        EXPECTED_ARMS,
        EXPECTED_BASE_COMMIT,
        EXPECTED_CANDIDATE,
        EXPECTED_CONFIG_CANONICAL_SHA256,
        EXPECTED_CONFIG_FILE,
        EXPECTED_CONFIG_LF_SHA256,
        EXPECTED_GATE_TYPE,
        EXPECTED_HARNESS,
        EXPECTED_NAME,
        EXPECTED_PHASE,
        EXPECTED_SEEDS,
        EXPECTED_SOURCE_MANIFEST_SHA256,
        EXPECTED_TTL_HOURS,
        EMA_DECAY_BY_ARM,
        EXPECTED_WORKSPACE,
        PHASE_KEYS,
        PRACTICAL_TIE_THRESHOLD_NATS,
        SCREEN_KEY,
        SCREEN_REPORT_ARMS,
        TIE_BREAK_PRIORITY,
        THRESHOLD_FLOAT_TOL,
        UMBRELLA_CONFIG_FILE,
        artifact_set_problems,
        config_canonical_sha256,
        confirmation_gate,
        expected_run_ids,
        expected_run_order_from_cfg,
        frozen_config_problems,
        lf_normalized_sha256,
        load_config_file,
        load_json_strict,
        resolve_config_path,
        run_id_for,
        screen_selection,
        sha256_bytes,
        source_manifest_sha256,
        validate_config,
        validate_run_artifacts,
    )


EXCLUDED_PATTERNS = [
    "artifacts/*/*/ckpt/model*.pt",
    "artifacts/*/ckpt/model*.pt",
]
RUNNER_NAME = "ema_runner.py"
SCHEMA_NAME = "ema_schema.py"
AGGREGATE_NAME = "ema_aggregate.py"
WATCH_NAME = "ema_watch.py"
SHARED_SCHEMA_NAME = "arch2_confirmation_schema.py"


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
    """Load a SINGLE-pod info JSON fail-closed."""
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
                f"{len(data)} in {path}; save a single-pod info JSON")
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
        port = port.get("host", port.get("port"))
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


def safe_extract_tar(tar_path: Path, dest_dir: Path) -> list[Path]:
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


def build_remote_tar_command(remote_root: str, remote_tar: str,
                             phase_key: str, config_filename: str) -> str:
    root = remote_root.rstrip("/")
    return (
        f"tar -czf {remote_tar} "
        f"--exclude='artifacts/*/*/ckpt/model*.pt' "
        f"--exclude='artifacts/*/ckpt/model*.pt' -C {root} "
        f"artifacts/{phase_key} status_{phase_key}.json "
        f"runner_{phase_key}.out driver_{phase_key}.pid "
        f"research/{config_filename} "
        f"research/{UMBRELLA_CONFIG_FILE} pins.json"
    )


def build_diagnostics_tar_command(remote_root: str, diag_tar: str,
                                  phase_key: str, config_filename: str) -> str:
    root = remote_root.rstrip("/")
    return (
        f"tar -czf {diag_tar} --ignore-failed-read "
        f"--exclude='artifacts/*/*/ckpt/model*.pt' "
        f"--exclude='artifacts/*/ckpt/model*.pt' -C {root} "
        f"artifacts/{phase_key} status_{phase_key}.json "
        f"runner_{phase_key}.out driver_{phase_key}.pid "
        f"research/{config_filename} "
        f"research/{UMBRELLA_CONFIG_FILE} pins.json"
    )


def build_remote_required_files_command(remote_root: str, phase_key: str,
                                        expected_ids: list[str],
                                        config_filename: str) -> str:
    root = remote_root.rstrip("/")
    expected = [
        f"status_{phase_key}.json",
        f"artifacts/{phase_key}/pod_summary.json",
        f"artifacts/{phase_key}/corpus_meta.json",
        "pins.json",
        f"research/{config_filename}",
        f"research/{UMBRELLA_CONFIG_FILE}",
        f"research/{RUNNER_NAME}",
        f"research/{SCHEMA_NAME}",
    ]
    for rid in expected_ids:
        for fname in ("run.json", "eval.json", "ckpt/model.pt",
                      "train_console.log", "eval_console.log"):
            expected.append(f"artifacts/{phase_key}/{rid}/{fname}")
    checks = []
    for rel in expected:
        if rel.endswith("ckpt/model.pt"):
            checks.append(
                f"if [ ! -s {root}/{rel} ]; then echo MISSING:{rel}; fi")
        else:
            checks.append(
                f"if [ ! -f {root}/{rel} ]; then echo MISSING:{rel}; fi")
    return " ; ".join(checks)


def status_probe_command(remote_root: str, phase_key: str) -> str:
    root = remote_root.rstrip("/")
    return (
        f"cat {root}/status_{phase_key}.json 2>/dev/null; "
        "printf '\\n__DRIVER_ALIVE__='; "
        f"if [ -f {root}/driver_{phase_key}.pid ] && "
        f"kill -0 \"$(cat {root}/driver_{phase_key}.pid)\" 2>/dev/null; "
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


def validate_status_document(status_obj, cfg: dict, expected_ids: list[str],
                             require_done: bool = True) -> list[str]:
    problems: list[str] = []
    key = cfg["phase_key"]
    if not isinstance(status_obj, dict):
        return ["status is not a JSON object"]
    if status_obj.get("harness") != EXPECTED_HARNESS:
        problems.append(f"status harness={status_obj.get('harness')!r}")
    if status_obj.get("phase") != EXPECTED_PHASE[key]:
        problems.append(f"status phase={status_obj.get('phase')!r}")
    if status_obj.get("phase_key") != key:
        problems.append(f"status phase_key={status_obj.get('phase_key')!r}")
    if status_obj.get("candidate") != EXPECTED_CANDIDATE[key]:
        problems.append(f"status candidate={status_obj.get('candidate')!r}")
    if status_obj.get("name") != cfg.get("name"):
        problems.append(f"status name={status_obj.get('name')!r}")
    if status_obj.get("round") != cfg.get("round"):
        problems.append(f"status round={status_obj.get('round')!r}")
    if status_obj.get("seeds") != list(cfg.get("seeds", [])):
        problems.append(f"status seeds={status_obj.get('seeds')!r}")
    if status_obj.get("config_sha256_lf") != EXPECTED_CONFIG_LF_SHA256[key]:
        problems.append("status config_sha256_lf mismatch")
    if status_obj.get("config_canonical_sha256") != \
            EXPECTED_CONFIG_CANONICAL_SHA256[key]:
        problems.append("status config_canonical_sha256 mismatch")
    if status_obj.get("source_manifest_sha256") != \
            EXPECTED_SOURCE_MANIFEST_SHA256:
        problems.append("status source_manifest_sha256 mismatch")
    raw_sha = status_obj.get("config_sha256")
    if not (isinstance(raw_sha, str) and len(raw_sha) == 64
            and all(c in "0123456789abcdef" for c in raw_sha.lower())):
        problems.append("status config_sha256 invalid")
    if require_done and status_obj.get("state") != "done":
        problems.append(f"status state={status_obj.get('state')!r} != done")
    if status_obj.get("failed"):
        problems.append(
            f"status failed not empty: {status_obj.get('failed')!r}")
    if status_obj.get("completed_runs") != list(expected_ids):
        problems.append(
            "status completed_runs does not equal expected run ids in order")
    if status_obj.get("total_runs") != len(expected_ids):
        problems.append("status total_runs mismatch")
    return problems


def summary_problems(summary_obj, config_path: str | Path, cfg: dict) -> list[str]:
    """Fail-closed phase-specific summary identity/integrity/gate checks."""
    problems: list[str] = []
    key = cfg.get("phase_key")
    expected_ids = expected_run_ids(cfg)
    if not isinstance(summary_obj, dict):
        return ["summary is not a JSON object"]
    want_phase = {
        "harness": EXPECTED_HARNESS,
        "round": cfg.get("round"),
        "phase": cfg.get("phase"),
        "phase_key": key,
        "candidate": cfg.get("candidate"),
        "name": cfg.get("name"),
        "seeds": list(cfg.get("seeds", [])),
        "arms": list(cfg.get("arms", {}).keys()),
    }
    for field, want in want_phase.items():
        if summary_obj.get(field) != want:
            problems.append(
                f"summary {field}={summary_obj.get(field)!r} expected {want!r}")
    cfg_path = Path(config_path)
    if not cfg_path.is_file():
        problems.append(f"config missing for summary identity: {cfg_path}")
    else:
        want_sha = hashlib.sha256(cfg_path.read_bytes()).hexdigest()
        if summary_obj.get("config_sha256") != want_sha:
            problems.append(
                f"summary config_sha256={summary_obj.get('config_sha256')!r} "
                f"expected {want_sha!r}")
    if summary_obj.get("config_sha256_lf") != EXPECTED_CONFIG_LF_SHA256[key]:
        problems.append("summary config_sha256_lf mismatch")
    if summary_obj.get("config_canonical_sha256") != \
            EXPECTED_CONFIG_CANONICAL_SHA256[key]:
        problems.append("summary config_canonical_sha256 mismatch")
    if summary_obj.get("source_manifest_sha256") != \
            EXPECTED_SOURCE_MANIFEST_SHA256:
        problems.append("summary source_manifest_sha256 mismatch")
    if summary_obj.get("integrity_ok") is not True:
        problems.append("summary integrity_ok must be true")
    if summary_obj.get("problems") not in ([], None):
        problems.append("summary problems must be empty")
    cfg_val = summary_obj.get("config_validation")
    if not isinstance(cfg_val, dict) or cfg_val.get("ok") is not True:
        problems.append("summary config_validation.ok must be true")
    else:
        for flag in ("config_sha256_lf_match",
                     "config_canonical_sha256_match",
                     "source_manifest_sha256_match"):
            if cfg_val.get(flag) is not True:
                problems.append(f"summary config_validation.{flag} not true")
    runs = summary_obj.get("runs")
    if not isinstance(runs, dict) or set(runs) != set(expected_ids):
        problems.append("summary runs must contain exactly the expected run ids")
    else:
        for rid in expected_ids:
            rec = runs.get(rid)
            if not isinstance(rec, dict) or rec.get("valid") is not True \
                    or rec.get("status") != "VALID":
                problems.append(f"summary run {rid} must be VALID")
                continue
            arm = rec.get("arm")
            want_decay = EMA_DECAY_BY_ARM.get(arm)
            if rec.get("ema_decay") != want_decay:
                problems.append(
                    f"summary run {rid} ema_decay={rec.get('ema_decay')!r} "
                    f"expected {want_decay!r}")
            want_used = want_decay is not None
            if rec.get("eval_ema_used") is not want_used \
                    or rec.get("ema_used_for_eval") is not want_used:
                problems.append(
                    f"summary run {rid} eval EMA metadata mismatch")
            if rec.get("checkpoint_ema_state_present") is not want_used:
                problems.append(
                    f"summary run {rid} checkpoint EMA presence mismatch")
    agg = summary_obj.get("aggregate")
    overall = summary_obj.get("overall")
    if not isinstance(overall, dict):
        problems.append("summary overall missing or not object")
        overall = {}
    if not isinstance(agg, dict):
        problems.append("summary aggregate missing or not object")
        agg = {}
    if key == SCREEN_KEY:
        n = 3
        if agg.get("n_runs_total") != n or agg.get("n_runs_valid") != n:
            problems.append("summary aggregate must report 3/3 valid runs")
        if agg.get("n_seeds") != 1:
            problems.append("summary aggregate n_seeds must be 1")
        verdict = overall.get("verdict")
        if verdict not in ("CANDIDATE_SELECTED", "NO-GO"):
            problems.append(
                f"summary overall.verdict={verdict!r} expected "
                "CANDIDATE_SELECTED or NO-GO")
        if not isinstance(overall.get("gate_pass"), bool):
            problems.append("summary overall.gate_pass must be boolean")
        cond = overall.get("conditions")
        if not isinstance(cond, dict):
            problems.append("summary overall.conditions missing")
            cond = {}
        required_flags = (
            "config_valid", "all_3_runs_valid",
            *[f"{arm}_passed" for arm in CANDIDATES],
            "any_candidate_passed", "candidate_selected",
        )
        for flag in required_flags:
            if not isinstance(cond.get(flag), bool):
                problems.append(
                    f"summary overall.conditions.{flag} must be boolean")
        if cond.get("config_valid") is not True \
                or cond.get("all_3_runs_valid") is not True:
            problems.append(
                "summary screen requires config_valid and all_3_runs_valid")
        sel = overall.get("selected_candidate")
        sel_arm = overall.get("selected_arm")
        if sel not in (None, *CANDIDATES):
            problems.append(f"summary selected_candidate={sel!r} invalid")
        if sel is not None and sel_arm != CANDIDATE_TO_ARM.get(sel):
            problems.append("summary selected_arm inconsistent with candidate")
        if agg.get("selected_candidate") != sel \
                or agg.get("selected_arm") != sel_arm:
            problems.append("summary aggregate selected candidate mismatch")
        if agg.get("selection_reason") != overall.get("selection_reason"):
            problems.append("summary selection_reason mismatch")
        if agg.get("verdict") != verdict \
                or agg.get("gate_pass") is not overall.get("gate_pass"):
            problems.append("summary aggregate verdict/gate mismatch")
        tb_overall = overall.get("tie_break")
        tb_agg = agg.get("tie_break")
        if not isinstance(tb_overall, dict) or not isinstance(tb_agg, dict):
            problems.append("summary tie_break fields missing")
            tb_overall = tb_overall if isinstance(tb_overall, dict) else {}
            tb_agg = tb_agg if isinstance(tb_agg, dict) else {}
        else:
            if agg.get("tie_break_applied") != overall.get(
                    "tie_break_applied"):
                problems.append("summary tie_break_applied mismatch")
            for label, tb in (("overall", tb_overall),
                              ("aggregate", tb_agg)):
                if tb.get("threshold_nats") != \
                        PRACTICAL_TIE_THRESHOLD_NATS:
                    problems.append(
                        f"summary {label}.tie_break.threshold_nats mismatch")
                if tb.get("float_tolerance_nats") != THRESHOLD_FLOAT_TOL:
                    problems.append(
                        f"summary {label}.tie_break.float_tolerance mismatch")
                if tb.get("priority") != list(TIE_BREAK_PRIORITY):
                    problems.append(
                        f"summary {label}.tie_break.priority mismatch")
                if tb.get("applied") != overall.get("tie_break_applied"):
                    problems.append(
                        f"summary {label}.tie_break.applied mismatch")
                if tb.get("selected") != sel:
                    problems.append(
                        f"summary {label}.tie_break.selected mismatch")
            if tb_overall.get("min_passing_eval_loss") != \
                    tb_agg.get("min_passing_eval_loss"):
                problems.append(
                    "summary tie_break.min_passing_eval_loss mismatch")
            if tb_overall.get("tied_candidates") != \
                    tb_agg.get("tied_candidates"):
                problems.append(
                    "summary tie_break.tied_candidates mismatch")
        if verdict == "NO-GO":
            if overall.get("gate_pass") is not False \
                    or agg.get("gate_pass") is not False:
                problems.append("summary NO-GO requires gate_pass=false")
            if sel is not None or cond.get("candidate_selected") is not False \
                    or cond.get("any_candidate_passed") is not False:
                problems.append(
                    "summary NO-GO requires no selection and no candidate "
                    "passed")
            for arm in CANDIDATES:
                if cond.get(f"{arm}_passed") is not False:
                    problems.append(
                        f"summary NO-GO requires {arm}_passed=false")
        elif verdict == "CANDIDATE_SELECTED":
            if overall.get("gate_pass") is not True \
                    or agg.get("gate_pass") is not True:
                problems.append(
                    "summary CANDIDATE_SELECTED requires gate_pass=true")
            if sel is None or cond.get("candidate_selected") is not True \
                    or cond.get("any_candidate_passed") is not True:
                problems.append(
                    "summary CANDIDATE_SELECTED requires selected_candidate")
            if sel is not None and cond.get(f"{sel}_passed") is not True:
                problems.append(
                    "summary selected candidate must have passed condition "
                    "true")
            for arm in CANDIDATES:
                if arm != sel and cond.get(f"{arm}_passed") not in (
                        True, False):
                    problems.append(
                        f"summary candidate condition {arm}_passed invalid")
        # Recompute screen selection and tie-break from run losses.
        try:
            seed = int(cfg["seeds"][0])
            lc = runs[run_id_for(CONTROL_ARM, seed)]["final_eval_loss"]
            cand_losses = {
                arm: runs[run_id_for(arm, seed)]["final_eval_loss"]
                for arm in CANDIDATES
            }
            want = screen_selection(lc, cand_losses)
            for arm in CANDIDATES:
                if bool(want["passed"][arm]) != cond.get(
                        f"{arm}_passed"):
                    problems.append(
                        f"summary screen {arm}_passed inconsistent with "
                        "losses")
            if bool(want["passing_candidates"]) != cond.get(
                    "any_candidate_passed"):
                problems.append(
                    "summary screen any_candidate_passed inconsistent with "
                    "losses")
            if want["selected_candidate"] != sel \
                    or want["selected_arm"] != sel_arm:
                problems.append(
                    "summary screen selection inconsistent with losses")
            if verdict != want["verdict"] \
                    or overall.get("gate_pass") is not want["gate_pass"]:
                problems.append(
                    "summary screen verdict/gate inconsistent with losses")
            if overall.get("tie_break_applied") is not bool(
                    want["tie_break_applied"]):
                problems.append(
                    "summary screen tie_break_applied inconsistent with "
                    "losses")
            if tb_overall.get("tied_candidates") != \
                    want["tie_break"]["tied_candidates"]:
                problems.append(
                    "summary screen tied_candidates inconsistent with losses")
            want_min = want["tie_break"]["min_passing_eval_loss"]
            got_min = tb_overall.get("min_passing_eval_loss")
            if (want_min is None) != (got_min is None) or (
                    want_min is not None and got_min is not None
                    and abs(float(got_min) - float(want_min)) > 1e-9):
                problems.append(
                    "summary screen min_passing_eval_loss inconsistent with "
                    "losses")
            if agg.get("passing_candidates") != \
                    want["passing_candidates"]:
                problems.append(
                    "summary aggregate passing_candidates inconsistent")
            if overall.get("passing_candidates") != \
                    want["passing_candidates"]:
                problems.append(
                    "summary overall passing_candidates inconsistent")
            for arm in CANDIDATES:
                rec = (agg.get("candidates") or {}).get(arm)
                if not isinstance(rec, dict):
                    problems.append(
                        f"summary aggregate candidates.{arm} missing")
                    continue
                d = rec.get("delta_vs_control_nats")
                want_d = want["deltas"][arm]
                if d is None or abs(float(d) - want_d) > 1e-9:
                    problems.append(
                        f"summary aggregate candidates.{arm}.delta "
                        "inconsistent")
                if rec.get("passed") is not bool(want["passed"][arm]):
                    problems.append(
                        f"summary aggregate candidates.{arm}.passed "
                        "inconsistent")
            for arm in CANDIDATES:
                rec = (agg.get("candidates") or {}).get(arm)
                want_loss = float(cand_losses[arm])
                if isinstance(rec, dict):
                    got_loss = rec.get("eval_loss")
                    if got_loss is None or abs(
                            float(got_loss) - want_loss) > 1e-9:
                        problems.append(
                            f"summary aggregate candidates.{arm}.eval_loss "
                            "inconsistent")
            if abs(float(agg.get("control_eval_loss")) - float(lc)) > 1e-9:
                problems.append(
                    "summary aggregate control_eval_loss inconsistent")
        except Exception:  # noqa: BLE001
            problems.append("summary screen losses missing for validation")
    else:
        n = 6
        gate_type = EXPECTED_GATE_TYPE[key]
        if agg.get("n_runs_total") != n or agg.get("n_runs_valid") != n:
            problems.append("summary aggregate must report 6/6 valid runs")
        if agg.get("n_seeds") != 3 or agg.get("n_seeds_valid") != 3:
            problems.append("summary aggregate must report 3/3 valid seeds")
        if summary_obj.get("comparator_arm") != CONTROL_ARM:
            problems.append("summary comparator_arm mismatch")
        cand_arm = cfg.get("decision", {}).get("candidate_arm")
        if summary_obj.get("candidate_arm") != cand_arm:
            problems.append("summary candidate_arm mismatch")
        if summary_obj.get("gate_type") != gate_type \
                or overall.get("gate_type") != gate_type \
                or agg.get("gate_type") != gate_type \
                or cfg.get("decision", {}).get("gate_type") != gate_type:
            problems.append("summary gate_type mismatch")
        per_seed = summary_obj.get("per_seed")
        if not isinstance(per_seed, dict) \
                or set(per_seed) != {str(s) for s in cfg["seeds"]}:
            problems.append("summary per_seed must contain exactly the 3 seeds")
        else:
            for seed in cfg["seeds"]:
                rec = per_seed.get(str(seed))
                if not isinstance(rec, dict) or rec.get("status") != "VALID" \
                        or rec.get("both_runs_valid") is not True:
                    problems.append(f"summary per_seed[{seed}] must be VALID")
        verdict = overall.get("verdict")
        if verdict not in ("PASS", "FAIL"):
            problems.append(
                f"summary overall.verdict={verdict!r} expected PASS or FAIL")
        if not isinstance(overall.get("gate_pass"), bool):
            problems.append("summary overall.gate_pass must be boolean")
        cond = overall.get("conditions")
        if not isinstance(cond, dict):
            problems.append("summary overall.conditions missing")
            cond = {}
        required_bools = (
            "config_valid", "all_6_runs_valid", "all_3_seeds_valid",
            "noninferiority_passed", "superiority_passed",
            "all_per_seed_deltas_lte_margin", "mean_delta_lte_margin",
            "all_per_seed_deltas_negative",
            "mean_delta_lte_superiority_threshold", "gate_pass")
        for flag in required_bools:
            if not isinstance(cond.get(flag), bool):
                problems.append(
                    f"summary overall.conditions.{flag} must be boolean")
        if gate_type == "noninferiority":
            applied = ("all_per_seed_deltas_lte_margin",
                       "mean_delta_lte_margin",
                       "noninferiority_passed")
        elif gate_type == "superiority":
            applied = ("all_per_seed_deltas_negative",
                       "mean_delta_lte_superiority_threshold",
                       "superiority_passed")
        else:
            applied = ("all_per_seed_deltas_lte_margin",
                       "mean_delta_lte_margin",
                       "all_per_seed_deltas_negative",
                       "mean_delta_lte_superiority_threshold",
                       "noninferiority_passed",
                       "superiority_passed")
        if verdict == "PASS":
            if overall.get("gate_pass") is not True \
                    or agg.get("gate_pass") is not True:
                problems.append("summary PASS requires gate_pass=true")
            if not all(cond.get(k) is True for k in (
                    "config_valid", "all_6_runs_valid", "all_3_seeds_valid")
                    + applied):
                problems.append(
                    "summary PASS requires all applied gate conditions true")
        elif verdict == "FAIL":
            if overall.get("gate_pass") is not False \
                    or agg.get("gate_pass") is not False:
                problems.append("summary FAIL requires gate_pass=false")
            if cond.get("config_valid") is not True \
                    or cond.get("all_6_runs_valid") is not True \
                    or cond.get("all_3_seeds_valid") is not True:
                problems.append(
                    "summary FAIL requires config_valid, all_6_runs_valid and "
                    "all_3_seeds_valid true")
            if all(cond.get(k) is True for k in applied):
                problems.append(
                    "summary FAIL requires at least one applied gate "
                    "condition false")
        # Recompute the gate from per-seed losses to catch tampered verdicts,
        # conditions or aggregate gates.
        try:
            deltas = []
            for seed in cfg["seeds"]:
                rec = per_seed[str(seed)]
                d = float(rec["candidate_eval_loss"]) - float(
                    rec["comparator_eval_loss"])
                if abs(d - float(
                        rec["delta_candidate_minus_comparator_nats"])) > 1e-9:
                    problems.append(
                        f"summary per_seed[{seed}] delta inconsistent with "
                        "losses")
                deltas.append(d)
            gate = confirmation_gate(gate_type, deltas)
            mean_d = gate["mean_delta_nats"]
            want_conditions = gate["conditions"]
            for flag, want_bool in want_conditions.items():
                if cond.get(flag) is not want_bool \
                        or agg.get(flag) is not want_bool:
                    problems.append(
                        f"summary gate condition {flag} inconsistent with "
                        "per-seed losses")
            if cond.get("noninferiority_passed") is not bool(
                    gate["noninferiority_passed"]) \
                    or agg.get("noninferiority_passed") is not bool(
                        gate["noninferiority_passed"]):
                problems.append(
                    "summary noninferiority_passed inconsistent")
            if cond.get("superiority_passed") is not bool(
                    gate["superiority_passed"]) \
                    or agg.get("superiority_passed") is not bool(
                        gate["superiority_passed"]):
                problems.append("summary superiority_passed inconsistent")
            want_pass = bool(gate["gate_pass"])
            want_verdict = "PASS" if want_pass else "FAIL"
            if cond.get("gate_pass") is not want_pass \
                    or verdict != want_verdict \
                    or overall.get("gate_pass") is not want_pass \
                    or agg.get("gate_pass") is not want_pass:
                problems.append(
                    "summary verdict/gate_pass inconsistent with per-seed "
                    "losses")
            if agg.get("mean_delta_nats") is None or abs(
                    float(agg["mean_delta_nats"]) - float(mean_d)) > 1e-9:
                problems.append(
                    "summary aggregate.mean_delta_nats inconsistent with "
                    "per-seed deltas")
        except Exception:  # noqa: BLE001
            problems.append(
                "summary confirmation losses missing for gate validation")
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
    ap.add_argument("--phase", choices=("screen", "confirmation"),
                    default=None)
    ap.add_argument("--candidate", choices=CANDIDATES,
                    default=None)
    ap.add_argument("--config", default=None)
    ap.add_argument("--pod-info", default=env.get("EMA_POD_INFO", ""))
    ap.add_argument("--out-dir", default=env.get("EMA_WATCH_DIR", ""))
    ap.add_argument("--remote-root",
                    default=env.get("EMA_REMOTE_ROOT", EXPECTED_WORKSPACE))
    ap.add_argument("--remote-tar", default=env.get("EMA_REMOTE_TAR", ""))
    ap.add_argument("--poll-seconds", type=float,
                    default=float(env.get("EMA_POLL_SECONDS", "60")))
    ap.add_argument("--timeout-hours", type=float,
                    default=float(env.get("EMA_TIMEOUT_HOURS", "0")) or None)
    ap.add_argument("--ssh-key",
                    default=env.get("EMA_SSH_KEY",
                                    str(Path("~/.ssh/id_ed25519").expanduser())))
    ap.add_argument("--known-hosts-dir",
                    default=env.get("EMA_KNOWN_HOSTS_DIR",
                                    str(Path("~/.lium/known_hosts").expanduser())))
    ap.add_argument("--lium-bin", default=env.get("EMA_LIUM_BIN", "lium"))
    ap.add_argument("--python", default=sys.executable)
    ap.add_argument("--aggregate-script",
                    default=str(here / AGGREGATE_NAME))
    ap.add_argument("--recover-local", action="store_true",
                    help="skip remote polling; recover aggregate/done from "
                         "existing extracted artifacts + manifest, verifying "
                         "pod absence via lium ps --json")
    ap.add_argument("--destroy-on-failed", action="store_true",
                    help="accepted for compatibility; pod removal is always "
                         "attempted on failure/timeout")
    args = ap.parse_args(argv)
    if args.phase is None and args.candidate is None and args.config is None:
        args.phase = "screen"
    here_base = here
    try:
        cfg_path, key = resolve_config_path(
            args.phase, args.candidate, args.config, here_base)
    except Exception as exc:  # noqa: BLE001
        ap.error(str(exc))
    if key is None:
        # Invalid/missing config: derive a deterministic key for output names.
        if args.config:
            raw_cfg, _ = load_config_file(args.config)
            cand_key = (raw_cfg or {}).get("phase_key") \
                if isinstance(raw_cfg, dict) else None
            if cand_key in PHASE_KEYS:
                key = cand_key
            elif args.phase == "confirmation" and args.candidate:
                key = f"confirmation_{args.candidate}"
            else:
                key = SCREEN_KEY
            cfg_path = Path(args.config)
        else:
            key = (args.phase if args.phase == "screen"
                   else f"confirmation_{args.candidate}")
    prefix = f"ema_{key}"
    if not args.pod_info:
        args.pod_info = str(tmp / f"lium_{prefix}.json")
    if not args.out_dir:
        args.out_dir = str(Path(args.pod_info).parent)
    if args.timeout_hours is None:
        args.timeout_hours = EXPECTED_TTL_HOURS.get(key, 10.0)
    args._phase_key = key
    args._config_path = cfg_path
    args._prefix = prefix
    if not args.remote_tar:
        args.remote_tar = (
            f"{args.remote_root.rstrip('/')}/{prefix}_results.tar.gz")
    return args


def main(argv=None) -> int:
    args = parse_args(argv)
    phase_key = args._phase_key
    config_path = Path(args._config_path)
    prefix = args._prefix
    pod_info = Path(args.pod_info)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    log_path = out_dir / f"{prefix}_watch.log"
    done_path = out_dir / f"{prefix}_watch_done.json"
    fail_path = out_dir / f"{prefix}_watch_failed.json"
    art_tar = out_dir / f"{prefix}_results.tar.gz"
    art_dir = out_dir / f"{prefix}_artifacts"
    diag_tar = out_dir / f"{prefix}_diagnostics.tar.gz"
    diag_dir = out_dir / f"{prefix}_diagnostics"
    summary_path = out_dir / f"{prefix}_summary.json"
    agg_log = out_dir / f"{prefix}_aggregate.log"
    manifest_path = out_dir / f"{prefix}_artifacts_manifest.json"

    def log(msg: str) -> None:
        line = f"{now_utc()} {msg}"
        safe_print(line)
        with log_path.open("a", encoding="utf-8") as fh:
            fh.write(line + "\n")

    # Keep any existing artifact manifest until a new extraction overwrites
    # it: pod-gone / --recover-local paths need the prior manifest to validate
    # extracted artifacts after a watcher crash, and manifest identity/config
    # pins are checked fail-closed before any recovery.
    for stale in (done_path, fail_path, summary_path, agg_log, diag_tar):
        _unlink_if_exists(stale, log)

    # Load + validate the frozen phase config fail-closed.
    cfg = None
    raw_cfg_bytes = None
    cfg_err = None
    if config_path.is_file():
        try:
            raw_cfg_bytes = config_path.read_bytes()
        except Exception as exc:  # noqa: BLE001
            cfg_err = f"cannot read config bytes: {exc!r}"
        if cfg_err is None:
            cfg, cfg_err = load_config_file(config_path)
    else:
        cfg_err = f"config not found: {config_path}"
    cfg_problems: list[str] = []
    if cfg_err is None and isinstance(cfg, dict):
        cfg_problems = validate_config(cfg)
        cfg_problems.extend(
            p for p in frozen_config_problems(cfg, raw_cfg_bytes)
            if p not in cfg_problems)
    elif cfg_err:
        cfg_problems = [cfg_err]
    else:
        cfg_problems = ["config is not a JSON object"]

    pod_state = {
        "removed_attempted": False,
        "removed_verified": False,
        "ps": "",
        "rm_attempts": [],
    }
    identity = {"name": None, "pod_id": None, "huid": None, "ip": None,
                "port": None}

    def write_fail_only(reason: str, detail: str | None = None, **extra) -> int:
        for stale in (done_path, summary_path):
            _unlink_if_exists(stale, log)
        msg = {
            "ts": now_utc(), "harness": EXPECTED_HARNESS,
            "phase": (cfg or {}).get("phase") if isinstance(cfg, dict)
            else EXPECTED_PHASE.get(phase_key),
            "phase_key": phase_key,
            "candidate": (cfg or {}).get("candidate") if isinstance(cfg, dict)
            else EXPECTED_CANDIDATE.get(phase_key),
            "reason": reason, "detail": detail,
            "pod": identity.get("name"), "pod_id": identity.get("pod_id"),
            "pod_huid": identity.get("huid"), "ip": identity.get("ip"),
            "pod_removed_attempted": pod_state["removed_attempted"],
            "pod_removed_verified": pod_state["removed_verified"],
            "pod_ps": pod_state["ps"],
            "rm_attempts": pod_state["rm_attempts"],
            **extra,
        }
        _atomic_write_json(fail_path, msg)
        log(f"WATCH_FAILED reason={reason} detail={detail!r}")
        return 1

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
        huid = identity.get("huid")
        name = identity.get("name")
        pod_id = identity.get("pod_id")
        if not all(isinstance(x, str) and x.strip()
                   for x in (huid, name, pod_id)):
            log(f"pod removal impossible: missing identity ({reason})")
            return False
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
                    "timeout")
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

    def fail(reason: str, detail: str | None = None, **extra) -> int:
        for stale in (done_path, summary_path):
            _unlink_if_exists(stale, log)
        if all(isinstance(identity.get(k), str) and identity[k].strip()
               for k in ("name", "pod_id", "huid")):
            remove_pod(reason)
        msg = {
            "ts": now_utc(), "harness": EXPECTED_HARNESS,
            "phase": (cfg or {}).get("phase") if isinstance(cfg, dict)
            else EXPECTED_PHASE.get(phase_key),
            "phase_key": phase_key,
            "candidate": (cfg or {}).get("candidate") if isinstance(cfg, dict)
            else EXPECTED_CANDIDATE.get(phase_key),
            "reason": reason, "detail": detail,
            "pod": identity.get("name"), "pod_id": identity.get("pod_id"),
            "pod_huid": identity.get("huid"), "ip": identity.get("ip"),
            "pod_removed_attempted": pod_state["removed_attempted"],
            "pod_removed_verified": pod_state["removed_verified"],
            "pod_ps": pod_state["ps"],
            "rm_attempts": pod_state["rm_attempts"],
            **extra,
        }
        _atomic_write_json(fail_path, msg)
        log(f"WATCH_FAILED reason={reason} detail={detail!r}")
        return 1

    # Config/phase mismatch guard.
    if cfg_err is None and isinstance(cfg, dict):
        if cfg.get("phase_key") != phase_key:
            cfg_problems.append(
                f"resolved phase_key {phase_key!r} != config "
                f"{cfg.get('phase_key')!r}")
        if args.phase is not None and args.phase != cfg.get("phase"):
            cfg_problems.append(
                f"--phase {args.phase!r} != config phase {cfg.get('phase')!r}")
        if args.candidate is not None \
                and args.candidate != cfg.get("candidate"):
            cfg_problems.append(
                f"--candidate {args.candidate!r} != config candidate "
                f"{cfg.get('candidate')!r}")

    if args.recover_local:
        if cfg_problems or not isinstance(cfg, dict):
            return write_fail_only(
                "config_invalid", "; ".join(cfg_problems))
        return _recover_local_flow(
            args, cfg, config_path, raw_cfg_bytes,
            out_dir, art_dir, manifest_path, summary_path, agg_log,
            done_path, fail_path, log, identity, pod_state, remove_pod,
            fail, log_pod_ps, require_pod_info=pod_info)

    if not pod_info.is_file():
        for stale in (done_path, summary_path):
            _unlink_if_exists(stale, log)
        _atomic_write_json(fail_path, {
            "ts": now_utc(), "harness": EXPECTED_HARNESS,
            "phase": EXPECTED_PHASE.get(phase_key),
            "phase_key": phase_key,
            "candidate": EXPECTED_CANDIDATE.get(phase_key),
            "reason": "pod_info_missing", "detail": str(pod_info),
            "pod": None, "ip": None,
        })
        log(f"pod info not found: {pod_info}")
        return 2
    try:
        ip, port, pod_id, name, huid = load_info(pod_info)
    except Exception as exc:  # noqa: BLE001
        for stale in (done_path, summary_path):
            _unlink_if_exists(stale, log)
        _atomic_write_json(fail_path, {
            "ts": now_utc(), "harness": EXPECTED_HARNESS,
            "phase": EXPECTED_PHASE.get(phase_key),
            "phase_key": phase_key,
            "candidate": EXPECTED_CANDIDATE.get(phase_key),
            "reason": "pod_info_invalid", "detail": repr(exc),
            "pod": None, "ip": None,
        })
        log(f"pod info invalid: {pod_info}: {exc!r}")
        return 2
    identity.update({"name": name, "pod_id": pod_id, "huid": huid,
                     "ip": ip, "port": port})

    if cfg_problems or not isinstance(cfg, dict):
        return fail("config_invalid", "; ".join(cfg_problems),
                    problems=cfg_problems)

    kh = str(Path(args.known_hosts_dir).expanduser() / pod_id)
    key_file = str(Path(args.ssh_key).expanduser())
    remote_root = args.remote_root.rstrip("/")
    config_filename = config_path.name
    expected_order = expected_run_order_from_cfg(cfg)
    expected_ids = [run_id_for(a, s) for a, s in expected_order]
    config_sha_raw = hashlib.sha256(config_path.read_bytes()).hexdigest()
    config_sha_lf = lf_normalized_sha256(raw_cfg_bytes)

    def collect_diagnostics(reason: str) -> None:
        diag_remote = f"{remote_root}/diagnostics_{phase_key}.tar.gz"
        try:
            r = run(ssh_cmd(
                key_file, ip, port, kh,
                build_diagnostics_tar_command(remote_root, diag_remote,
                                              phase_key, config_filename)),
                timeout=180)
            if r.returncode != 0:
                log(f"diagnostics tar rc={r.returncode} "
                    f"err={r.stderr.strip()[:200]}")
                return
            if diag_tar.exists():
                diag_tar.unlink()
            r2 = run(scp_cmd(key_file, ip, port, kh, diag_remote,
                             str(diag_tar)), timeout=600)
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

    log(f"WATCH_START harness={EXPECTED_HARNESS} phase_key={phase_key} "
        f"candidate={cfg.get('candidate')} name={cfg.get('name')} "
        f"pod={name} id={pod_id} huid={huid} ip={ip} port={port} "
        f"out_dir={out_dir} remote_root={remote_root} "
        f"expected_runs={expected_ids}")

    deadline = time.time() + max(0.01, args.timeout_hours) * 3600.0
    final_state = ""
    last_status = None
    last_alive = None
    pod_gone = False
    while time.time() < deadline:
        try:
            r = run(ssh_cmd(key_file, ip, port, kh,
                            status_probe_command(remote_root, phase_key)),
                    timeout=40)
            if r.returncode != 0:
                log(f"status rc={r.returncode} err={r.stderr.strip()[:300]}")
                pods, ps_diag = pod_status(args.lium_bin)
                if pod_absent_from_ps(pods, name, pod_id, huid):
                    pod_gone = True
                    log("pod absent from lium ps --json during poll")
                    break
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
            pods, _ps_diag = pod_status(args.lium_bin)
            if pod_absent_from_ps(pods, name, pod_id, huid):
                pod_gone = True
                log("pod absent from lium ps --json after probe timeout")
                break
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

    if pod_gone:
        # Pod already gone: recover from local extracted artifacts+manifest if
        # present; verify exact identity absence already proven above.
        if not manifest_path.is_file() or not art_dir.is_dir():
            return fail("pod_already_gone",
                        "pod absent from lium ps --json and no local "
                        "extracted artifacts/manifest to recover")
        pod_state["removed_attempted"] = True
        pod_state["removed_verified"] = True
        log("pod already gone; recovering local artifacts without pod")
        return _finish_from_local(
            args, cfg, config_path, config_sha_raw, config_sha_lf,
            raw_cfg_bytes, art_dir, manifest_path, summary_path, agg_log,
            done_path, fail_path, log, identity, pod_state, expected_ids,
            fail, expect_manifest_identity="matching")

    if final_state != "done":
        return fail("watch_timeout", "watch deadline reached",
                    status=last_status, alive=last_alive)

    status_problems2 = validate_status_document(
        last_status, cfg, expected_ids, require_done=True)
    if status_problems2:
        return fail("status_completion_invalid", "; ".join(status_problems2),
                    status=last_status)

    try:
        rr = run(ssh_cmd(
            key_file, ip, port, kh,
            build_remote_required_files_command(
                remote_root, phase_key, expected_ids, config_filename)),
            timeout=120)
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
    tar_cmd = build_remote_tar_command(
        remote_root, args.remote_tar, phase_key, config_filename)
    try:
        r = run(ssh_cmd(key_file, ip, port, kh, tar_cmd), timeout=600)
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
        r = run(scp_cmd(key_file, ip, port, kh, args.remote_tar,
                        str(art_tar)), timeout=1800)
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
            "phase": cfg.get("phase"),
            "phase_key": phase_key,
            "candidate": cfg.get("candidate"),
            "round": cfg.get("round"),
            "name": cfg.get("name"),
            "seeds": list(cfg.get("seeds", [])),
            "generated_utc": now_utc(),
            "config_sha256": config_sha_raw,
            "config_sha256_lf": config_sha_lf,
            "config_canonical_sha256": config_canonical_sha256(cfg),
            "source_manifest_sha256": EXPECTED_SOURCE_MANIFEST_SHA256,
            "pod": {
                "name": name, "id": pod_id, "huid": huid,
                "ip": ip, "port": port,
            },
            "tar_path": str(art_tar),
            "tar_bytes": art_tar.stat().st_size,
            "tar_sha256": hashlib.sha256(art_tar.read_bytes()).hexdigest(),
            "excluded_patterns": list(EXCLUDED_PATTERNS),
            "exclusion_note": (
                "Final checkpoints (artifacts/<phase_key>/<run_id>/ckpt/"
                "model*.pt) are excluded from the local artifact download by "
                "frozen watcher policy; they remain on the pod until "
                "download+validation succeed and their existence + non-empty "
                "size are checked remotely before download."
            ),
            "count": len(recs),
            "bytes": sum(x["bytes"] for x in recs),
            "files": recs,
        })
    except Exception as exc:  # noqa: BLE001
        return fail("extract_failed", repr(exc))
    log(f"extracted files={len(recs)} bytes={sum(x['bytes'] for x in recs)}")

    local_problems, _sub, _status = validate_local_artifacts(
        cfg, art_dir, expected_ids, config_path)
    if local_problems:
        return fail("artifacts_invalid", "; ".join(local_problems)[:1000],
                    problems=local_problems[:100])

    # Download + local validation complete; only now destroy the pod (final
    # checkpoints stayed on pod until download completed).
    if not remove_pod("download_ok"):
        return fail("pod_removal_unverified",
                    "lium ps still shows pod or removal not verified",
                    pod_ps=pod_state["ps"])

    return _run_aggregate_and_done(
        args, cfg, config_path, config_sha_raw, config_sha_lf,
        art_dir, manifest_path, summary_path, agg_log, done_path, fail_path,
        log, identity, pod_state, expected_ids, list(recs), art_tar,
        fail, recovered_local=False)


def validate_local_artifacts(cfg: dict, art_dir: Path,
                             expected_ids: list[str],
                             config_path: Path
                             ) -> tuple[list[str], Path, dict | None]:
    """Fail-closed local validation of extracted phase artifacts."""
    problems: list[str] = []
    key = cfg["phase_key"]
    artifacts_subdir = art_dir / "artifacts" / key
    if not artifacts_subdir.is_dir():
        # Allow tests that put the run dirs directly in art_dir only when
        # phase layout is absent and no nested artifacts dir exists.
        if (art_dir / "artifacts").exists():
            problems.append(f"missing extracted artifacts/{key} directory")
        else:
            artifacts_subdir = art_dir
    for rel in (f"status_{key}.json", f"artifacts/{key}/pod_summary.json",
                "pins.json"):
        if not (art_dir / rel).is_file():
            problems.append(f"missing extracted {rel}")
    status_obj = None
    status_path = art_dir / f"status_{key}.json"
    if status_path.is_file():
        status_obj, err = load_json_strict(status_path, f"status_{key}.json")
        if err:
            problems.append(err)
        else:
            problems.extend(validate_status_document(
                status_obj, cfg, expected_ids, require_done=True))
    cfg_pin = art_dir / "research" / config_path.name
    if not cfg_pin.is_file():
        problems.append(f"missing extracted research/{config_path.name}")
    else:
        raw = cfg_pin.read_bytes()
        if lf_normalized_sha256(raw) != EXPECTED_CONFIG_LF_SHA256[key]:
            problems.append("extracted config LF sha256 mismatch")
    pins_obj, pins_err = load_json_strict(art_dir / "pins.json",
                                          "extracted pins.json")
    if pins_err:
        problems.append(pins_err)
    elif not isinstance(pins_obj, dict):
        problems.append("extracted pins.json is not an object")
    pod_summary_path = art_dir / "artifacts" / key / "pod_summary.json"
    if pod_summary_path.is_file():
        ps, pserr = load_json_strict(pod_summary_path, "pod_summary.json")
        if pserr:
            problems.append(pserr)
        elif not isinstance(ps, dict):
            problems.append("pod_summary.json is not an object")
        else:
            for field, want in (
                    ("harness", EXPECTED_HARNESS),
                    ("phase_key", key),
                    ("name", cfg.get("name")),
                    ("round", cfg.get("round")),
                    ("seeds", list(cfg.get("seeds", []))),
                    ("completed_runs", list(expected_ids))):
                if ps.get(field) != want:
                    problems.append(f"pod_summary.{field} mismatch")
            if ps.get("failed") not in ({}, None):
                problems.append("pod_summary.failed must be empty")
            if ps.get("final_validation_problems") not in ([], None):
                problems.append("pod_summary.final_validation_problems not empty")
    problems.extend(artifact_set_problems(artifacts_subdir, cfg))
    for arm_name, seed in expected_run_order_from_cfg(cfg):
        rid = run_id_for(arm_name, seed)
        rdir = artifacts_subdir / rid
        for fname in ("run.json", "eval.json", "train_console.log",
                      "eval_console.log"):
            if not (rdir / fname).is_file():
                problems.append(f"missing {rid}/{fname}")
        rec = validate_run_artifacts(cfg, arm_name, seed, rdir)
        if not rec["valid"]:
            problems.extend(rec["problems"])
    return problems, artifacts_subdir, status_obj


def validate_manifest(manifest_obj, cfg: dict, art_dir: Path
                      ) -> list[str]:
    problems: list[str] = []
    if not isinstance(manifest_obj, dict):
        return ["manifest is not a JSON object"]
    key = cfg["phase_key"]
    for field, want in (
            ("harness", EXPECTED_HARNESS),
            ("phase_key", key),
            ("phase", cfg.get("phase")),
            ("candidate", cfg.get("candidate")),
            ("name", cfg.get("name")),
            ("round", cfg.get("round")),
            ("seeds", list(cfg.get("seeds", []))),
            ("config_sha256_lf", EXPECTED_CONFIG_LF_SHA256[key]),
            ("config_canonical_sha256",
             EXPECTED_CONFIG_CANONICAL_SHA256[key]),
            ("source_manifest_sha256", EXPECTED_SOURCE_MANIFEST_SHA256)):
        if manifest_obj.get(field) != want:
            problems.append(f"manifest {field} mismatch")
    files = manifest_obj.get("files")
    if not isinstance(files, list) or not files:
        return problems + ["manifest has no files list"]
    if manifest_obj.get("count") != len(files):
        problems.append("manifest count mismatch")
    checked = 0
    total_bytes = 0
    for item in files:
        if not isinstance(item, dict):
            problems.append("manifest malformed file entry")
            continue
        rel = item.get("path")
        if not isinstance(rel, str) or not rel or ".." in rel.split("/"):
            problems.append("manifest invalid file path")
            continue
        p = art_dir / rel
        if not p.is_file():
            problems.append(f"manifest file missing: {rel}")
            continue
        if p.stat().st_size != item.get("bytes"):
            problems.append(f"manifest file bytes mismatch: {rel}")
        if hashlib.sha256(p.read_bytes()).hexdigest() != item.get("sha256"):
            problems.append(f"manifest file sha256 mismatch: {rel}")
        checked += 1
        total_bytes += p.stat().st_size
    if checked != len(files):
        problems.append(f"manifest checked {checked}/{len(files)} files")
    if manifest_obj.get("bytes") != total_bytes:
        problems.append("manifest total bytes mismatch")
    pod = manifest_obj.get("pod")
    if not isinstance(pod, dict) or not all(
            isinstance(pod.get(k), str) and pod[k].strip()
            for k in ("name", "id", "huid")):
        problems.append("manifest pod identity missing/invalid")
    return problems


def _finish_from_local(args, cfg, config_path, config_sha_raw, config_sha_lf,
                       raw_cfg_bytes, art_dir, manifest_path, summary_path,
                       agg_log, done_path, fail_path, log, identity,
                       pod_state, expected_ids, fail,
                       expect_manifest_identity="matching"):
    manifest_obj, merr = load_json_strict(manifest_path, "manifest")
    if merr:
        return fail("recover_manifest_invalid", merr)
    mprobs = validate_manifest(manifest_obj, cfg, art_dir)
    if mprobs:
        return fail("recover_manifest_invalid", "; ".join(mprobs)[:1000],
                    problems=mprobs[:100])
    if expect_manifest_identity:
        mpod = manifest_obj["pod"]
        if all(isinstance(identity.get(k), str) and identity[k].strip()
               for k in ("name", "pod_id", "huid")):
            if (mpod.get("id") != identity.get("pod_id")
                    or mpod.get("huid") != identity.get("huid")
                    or mpod.get("name") != identity.get("name")):
                return fail("recover_identity_mismatch",
                            "pod info identity differs from manifest pod")
        else:
            identity.update({"name": mpod.get("name"),
                             "pod_id": mpod.get("id"),
                             "huid": mpod.get("huid"),
                             "ip": mpod.get("ip"),
                             "port": mpod.get("port")})
    local_problems, _sub, _st = validate_local_artifacts(
        cfg, art_dir, expected_ids, config_path)
    if local_problems:
        return fail("recover_artifacts_invalid",
                    "; ".join(local_problems)[:1000],
                    problems=local_problems[:100])
    files = manifest_obj.get("files", [])
    recs = [x for x in files if isinstance(x, dict)]
    tar_path = Path(manifest_obj.get("tar_path") or "")
    return _run_aggregate_and_done(
        args, cfg, config_path, config_sha_raw, config_sha_lf,
        art_dir, manifest_path, summary_path, agg_log, done_path, fail_path,
        log, identity, pod_state, expected_ids, recs, tar_path, fail,
        recovered_local=True)


def _recover_local_flow(args, cfg, config_path, raw_cfg_bytes, out_dir,
                        art_dir, manifest_path, summary_path, agg_log,
                        done_path, fail_path, log, identity, pod_state,
                        remove_pod, fail, log_pod_ps,
                        require_pod_info=None):
    """Recover aggregate/done from existing extracted artifacts without pod."""
    key = cfg["phase_key"]
    expected_ids = expected_run_ids(cfg)
    config_sha_raw = hashlib.sha256(config_path.read_bytes()).hexdigest()
    config_sha_lf = lf_normalized_sha256(raw_cfg_bytes)
    # Optional pod info may provide identity; identity must ultimately match
    # the manifest and be verified absent from lium ps --json.
    pod_info_path = Path(args.pod_info)
    if pod_info_path.is_file():
        try:
            ip, port, pod_id, name, huid = load_info(pod_info_path)
            identity.update({"name": name, "pod_id": pod_id, "huid": huid,
                             "ip": ip, "port": port})
        except Exception as exc:  # noqa: BLE001
            return fail("pod_info_invalid", repr(exc))
    if not manifest_path.is_file() or not art_dir.is_dir():
        return fail("recover_local_missing",
                    "manifest or extracted artifacts missing")
    manifest_obj, merr = load_json_strict(manifest_path, "manifest")
    if merr or not isinstance(manifest_obj, dict):
        return fail("recover_manifest_invalid", merr or "not object")
    mpod = manifest_obj.get("pod") if isinstance(
        manifest_obj.get("pod"), dict) else {}
    if not all(isinstance(mpod.get(k), str) and mpod[k].strip()
               for k in ("name", "id", "huid")):
        return fail("recover_manifest_invalid",
                    "manifest pod identity missing")
    if all(isinstance(identity.get(k), str) and identity[k].strip()
           for k in ("name", "pod_id", "huid")):
        if (mpod.get("id") != identity.get("pod_id")
                or mpod.get("huid") != identity.get("huid")
                or mpod.get("name") != identity.get("name")):
            return fail("recover_identity_mismatch",
                        "pod info identity differs from manifest pod")
    else:
        identity.update({"name": mpod.get("name"), "pod_id": mpod.get("id"),
                         "huid": mpod.get("huid"), "ip": mpod.get("ip"),
                         "port": mpod.get("port")})
    log(f"WATCH_RECOVER_LOCAL phase_key={key} pod={identity['name']} "
        f"id={identity['pod_id']} huid={identity['huid']}")
    pods, ps_diag = pod_status(args.lium_bin)
    log_pod_ps(ps_diag)
    if pod_absent_from_ps(pods, identity["name"], identity["pod_id"],
                          identity["huid"]):
        pod_state["removed_attempted"] = True
        pod_state["removed_verified"] = True
        log("pod absence verified via lium ps --json (recover_local)")
    else:
        # Pod may still exist after watcher crash before removal: remove it
        # fail-closed and verify absence.
        if not remove_pod("recover_local"):
            return fail("pod_removal_unverified",
                        "lium ps still shows pod or removal not verified",
                        pod_ps=pod_state["ps"])
    return _finish_from_local(
        args, cfg, config_path, config_sha_raw, config_sha_lf, raw_cfg_bytes,
        art_dir, manifest_path, summary_path, agg_log, done_path, fail_path,
        log, identity, pod_state, expected_ids, fail,
        expect_manifest_identity="matching")


def _run_aggregate_and_done(args, cfg, config_path, config_sha_raw,
                            config_sha_lf, art_dir, manifest_path,
                            summary_path, agg_log, done_path, fail_path, log,
                            identity, pod_state, expected_ids, recs,
                            art_tar, fail, recovered_local: bool = False):
    key = cfg["phase_key"]
    artifacts_subdir = art_dir / "artifacts" / key
    if not artifacts_subdir.is_dir():
        artifacts_subdir = art_dir
    agg = [
        args.python, args.aggregate_script,
        "--artifacts", str(artifacts_subdir),
        "--out", str(summary_path),
        "--config", str(config_path),
    ]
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
    summary_obj, serr = load_json_strict(summary_path, "summary")
    if serr:
        return fail("summary_corrupt", serr, aggregate_rc=agg_rc)
    problems = summary_problems(summary_obj, config_path, cfg)
    if problems:
        return fail("summary_invalid", "; ".join(problems),
                    aggregate_rc=agg_rc, problems=problems)
    _unlink_if_exists(fail_path, log)
    rec_bytes = sum(int(x.get("bytes", 0)) for x in recs)
    done = {
        "ts": now_utc(),
        "harness": EXPECTED_HARNESS,
        "phase": cfg.get("phase"),
        "phase_key": key,
        "candidate": cfg.get("candidate"),
        "round": cfg.get("round"),
        "name": cfg.get("name"),
        "seeds": list(cfg.get("seeds", [])),
        "arms": list(cfg.get("arms", {}).keys()),
        "comparator_arm": summary_obj.get("comparator_arm"),
        "candidate_arm": summary_obj.get("candidate_arm"),
        "pod": identity.get("name"),
        "pod_id": identity.get("pod_id"),
        "pod_huid": identity.get("huid"),
        "ip": identity.get("ip"),
        "artifact_files": len(recs),
        "artifact_bytes": rec_bytes,
        "artifact_manifest": str(manifest_path),
        "excluded_patterns": list(EXCLUDED_PATTERNS),
        "recovered_local": bool(recovered_local),
        "summary_exists": True,
        "summary_harness": summary_obj.get("harness"),
        "summary_phase": summary_obj.get("phase"),
        "summary_phase_key": summary_obj.get("phase_key"),
        "summary_round": summary_obj.get("round"),
        "summary_name": summary_obj.get("name"),
        "summary_seeds": summary_obj.get("seeds"),
        "summary_overall": summary_obj.get("overall"),
        "summary_aggregate": summary_obj.get("aggregate"),
        "summary_selected_candidate": (
            summary_obj.get("overall", {}).get("selected_candidate")
            if isinstance(summary_obj.get("overall"), dict) else None),
        "summary_selected_arm": (
            summary_obj.get("overall", {}).get("selected_arm")
            if isinstance(summary_obj.get("overall"), dict) else None),
        "summary_config_sha256": summary_obj.get("config_sha256"),
        "summary_config_sha256_lf": summary_obj.get("config_sha256_lf"),
        "summary_config_canonical_sha256":
            summary_obj.get("config_canonical_sha256"),
        "summary_source_manifest_sha256":
            summary_obj.get("source_manifest_sha256"),
        "aggregate_rc": agg_rc,
        "pod_removed_attempted": pod_state["removed_attempted"],
        "pod_removed_verified": pod_state["removed_verified"],
        "pod_ps": pod_state["ps"],
        "rm_attempts": pod_state["rm_attempts"],
    }
    _atomic_write_json(done_path, done)
    log("WATCH_DONE" + (" (recovered_local)" if recovered_local else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
