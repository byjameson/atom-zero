"""Deterministic bundle builder / verifier for the scale-protocol-126m package.

Assembles the frozen configs, umbrellas, eval manifest (+ source manifest),
frozen slice .bin files, tokenizer, pinned source closure (base commit
aebfc3f3) and harness modules into ``/workspace/scale126m`` layout, generates
``check_env.py``, per-phase start/status wrappers for the launcher
``x_run_combo_pod.ps1``, and writes ``pins.json`` plus a deterministic
gzip-compressed tar.  No 12GB corpus is included.  Rebuilds are byte-identical
until any bundled byte changes (sorted entries, mtime 0, uid/gid 0, no build
timestamp in tar/pins).

Local-only; S0 is CPU-only and does not launch pods.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for _p in (str(ROOT), str(ROOT / "src"), str(ROOT / "research")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import scale_protocol_schema as schema  # noqa: E402

HARNESS_FILES = [
    "scale_protocol_schema.py",
    "scale_protocol_sampler.py",
    "scale_protocol_eval.py",
    "scale_protocol_train.py",
    "scale_protocol_runner.py",
    "scale_protocol_aggregate.py",
    "scale_protocol_watch.py",
    "build_scale_protocol_bundle.py",
]
SLICE_FILES = [f"research/scale_protocol_eval_slices/{n}.bin"
               for n in schema.ALL_EVAL_SLICES]
PHASE_MIN_FREE = {"s1": 18.0, "s1_lr002": 18.0, "s1_lr001": 18.0}


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return schema.sha256_file(path)


def git_out(root: Path, args: list[str]) -> str:
    res = subprocess.run(["git", "-C", str(root)] + args, capture_output=True,
                         text=True, encoding="utf-8", errors="replace")
    if res.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {res.stderr.strip()}")
    return res.stdout.strip()


def phase_start_name(phase_arg: str) -> str:
    return f"start_scale_protocol_{phase_arg}.sh"


def phase_status_name(phase_arg: str) -> str:
    return f"status_scale_protocol_{phase_arg}.py"


def render_start_script(phase_arg: str) -> str:
    key = phase_arg
    return f"""#!/bin/bash
# Launcher-compatible start wrapper for scale-protocol phase {key}.
# Usage (x_run_combo_pod.ps1): bash {phase_start_name(phase_arg)}  (no args)
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
export PYTHONIOENCODING=utf-8
WS={schema.WORKSPACE}
cd "$WS"
python check_env.py --bundle "$WS" --pins "$WS/pins.json" --phase {key}
nohup python research/scale_protocol_runner.py --phase {key} --workspace "$WS" > "runner_{key}.out" 2>&1 &
PID=$!
echo "STARTED_PID $PID PHASE_KEY {key} WORKSPACE $WS"
exit 0
"""


STATUS_TEMPLATE = '''"""Print scale-protocol pod status, inventories and runner tail.

Launcher-compatible: python {name} --workspace {workspace}
Defaults embedded: phase_key={phase_arg!r}, workspace={workspace!r}.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

DEFAULT_WORKSPACE = {workspace!r}
DEFAULT_PHASE_KEY = {phase_arg!r}


def _tail(path: Path, n: int = 40) -> str:
    if not path.is_file():
        return ""
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except Exception as exc:  # noqa: BLE001
        return f"<read error: {{exc!r}}>"
    return "\\n".join(lines[-n:])


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--workspace", default=DEFAULT_WORKSPACE)
    ap.add_argument("--phase", default=DEFAULT_PHASE_KEY)
    args = ap.parse_args()
    ws = Path(args.workspace)
    key = args.phase
    status_path = ws / f"status_{{key}}.json"
    status = None
    if status_path.is_file():
        try:
            status = json.loads(status_path.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            status = {{"_error": repr(exc)}}
    art_root = ws / "artifacts"
    artifacts = []
    if art_root.is_dir():
        for p in sorted(art_root.rglob("*")):
            if p.is_file():
                artifacts.append({{"path": p.relative_to(ws).as_posix(),
                                   "bytes": p.stat().st_size}})
    ckpts = []
    ck = ws / "checkpoints"
    if ck.is_dir():
        for p in sorted(ck.rglob("model.pt")):
            ckpts.append({{"path": p.relative_to(ws).as_posix(),
                           "bytes": p.stat().st_size}})
    doc = {{
        "workspace": str(ws),
        "phase_key": key,
        "status_path": str(status_path),
        "status": status,
        "runner_out_tail": _tail(ws / f"runner_{{key}}.out", 40),
        "runner_log_tail": _tail(ws / "runner.log", 40),
        "artifacts": artifacts,
        "checkpoints": ckpts,
        "done_marker": status is not None and status.get("state") == "complete",
        "failed_marker": status is not None and status.get("state") == "failed",
    }}
    print(json.dumps(doc, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''


CHECK_ENV_TEMPLATE = r'''"""Pod-side environment and frozen-pin check for scale-protocol-126m.

Verifies pins.json hashes/sizes and no unpinned files, frozen config raw/LF/
canonical hashes, umbrella/eval/source-slice manifests, tokenizer, seed-scan
receipt, source closure, slice files and model parameter formulas fail-closed.
CPU/local preflight (--skip-cuda --skip-torch) validates manifests/pins and
marks the 12GB corpus remote check required at pod launch; it never downloads
the corpus.  On pod start CUDA/torch/numpy/tokenizers/free-disk are required.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import shutil
import sys
from pathlib import Path

EXPECTED_HARNESS = __HARNESS__
EXPECTED_BASE_COMMIT = __BASE_COMMIT__
CONFIG_FILES = __CONFIG_FILES__
CONFIG_RAW_SHA = __CONFIG_RAW__
CONFIG_LF_SHA = __CONFIG_LF__
CONFIG_CANON_SHA = __CONFIG_CANON__
UMBRELLA_FILE = __UMBRELLA_FILE__
UMBRELLA_RAW_SHA = __UMBRELLA_RAW__
UMBRELLA_CANON_SHA = __UMBRELLA_CANON__
EVAL_MANIFEST = __EVAL_MANIFEST__
EVAL_MANIFEST_SHA = __EVAL_SHA__
EVAL_MANIFEST_CANON = __EVAL_CANON__
SLICES_MANIFEST = __SLICES_MANIFEST__
SLICES_MANIFEST_SHA = __SLICES_SHA__
SEED_RECEIPT = __SEED_RECEIPT__
SEED_RECEIPT_SHA = __SEED_RECEIPT_SHA__
SOURCE_MANIFEST = __SOURCE_MANIFEST__
SOURCE_MANIFEST_SHA = __SOURCE_MANIFEST_SHA__
TOKENIZER_PATH = "data/chat_en_bpe8k.json"
TOKENIZER_SHA = __TOKENIZER_SHA__
TOKENIZER_BYTES = __TOKENIZER_BYTES__
SLICE_SHA = __SLICE_SHA__
SLICE_BYTES = __SLICE_BYTES__
EXPECTED_PARAMS = __EXPECTED_PARAMS__
CORPUS_URL = __CORPUS_URL__
CORPUS_BYTES = __CORPUS_BYTES__
CORPUS_TOKENS = __CORPUS_TOKENS__
CORPUS_SHA = __CORPUS_SHA__
PHASE_MIN_FREE = __PHASE_MIN_FREE__


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def lf_sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def canonical_sha(obj) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def param_formula(vocab, dim, layers, heads, ff):
    per = 4 * dim * dim + 4 * dim + 2 * (dim // heads) + dim * heads + heads + 2 * dim + 3 * dim * ff
    return vocab * dim + layers * per + (layers - 1) + dim


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--bundle", default=str(Path(__file__).resolve().parent))
    ap.add_argument("--pins", default="")
    ap.add_argument("--phase", default="")
    ap.add_argument("--skip-cuda", action="store_true",
                    help="local CPU preflight only; pod start never passes it")
    ap.add_argument("--skip-torch", action="store_true",
                    help="local fast manifest preflight only; skips torch/numpy/tokenizers")
    ap.add_argument("--min-free-gb", type=float, default=0.0)
    args = ap.parse_args()
    bundle = Path(args.bundle).resolve()
    pins_path = Path(args.pins) if args.pins else bundle / "pins.json"
    report = {"ok": True, "bundle": str(bundle), "pins_path": str(pins_path),
              "errors": [], "warnings": [], "pins": {},
              "corpus": {"url": CORPUS_URL, "expected_bytes": CORPUS_BYTES,
                         "expected_tokens": CORPUS_TOKENS,
                         "expected_sha256": CORPUS_SHA,
                         "download_included_in_bundle": False,
                         "remote_check_required_at_pod_launch": True},
              "cpu_only_preflight": bool(args.skip_cuda or args.skip_torch),
              "phase": args.phase or None}
    errs = report["errors"]

    def err(msg):
        errs.append(msg)

    # 1) pins.json: every pinned file matches; no unpinned files (ignoring pycache)
    try:
        pins = json.loads(pins_path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        err(f"cannot read pins: {exc!r}")
        pins = {}
    if not isinstance(pins, dict):
        err("pins.json not an object")
        pins = {}
    if pins.get("harness") != EXPECTED_HARNESS:
        err("pins harness mismatch")
    if pins.get("base_commit") != EXPECTED_BASE_COMMIT:
        err("pins base_commit mismatch")
    files = pins.get("files") if isinstance(pins.get("files"), list) else []
    pinned_paths = set()
    checked = 0
    for item in files:
        if not isinstance(item, dict) or not isinstance(item.get("path"), str):
            err("malformed pins entry")
            continue
        rel = item["path"]
        if rel in pinned_paths:
            err(f"duplicate pin {rel}")
        pinned_paths.add(rel)
        p = bundle / rel
        if not p.is_file():
            err(f"missing pinned file: {rel}")
            continue
        if p.stat().st_size != int(item.get("bytes", -1)):
            err(f"pin bytes mismatch: {rel}")
        if sha256_file(p) != item.get("sha256"):
            err(f"pin sha256 mismatch: {rel}")
        checked += 1
    report["pins"] = {"checked": checked, "expected": len(files),
                      "pins_sha256": sha256_file(pins_path) if pins_path.is_file() else None}
    if checked != len(files):
        err(f"pins checked {checked}/{len(files)}")
    on_disk = set()
    for p in bundle.rglob("*"):
        if p.is_file():
            rel = p.relative_to(bundle).as_posix()
            if rel == "pins.json" or "__pycache__" in p.parts or rel.endswith(".pyc"):
                continue
            on_disk.add(rel)
    extra = sorted(on_disk - pinned_paths)
    if extra:
        err(f"unpinned extra files present: {extra[:10]}")

    # 2) configs raw/LF/canonical hashes + umbrella
    for pk, fname in CONFIG_FILES.items():
        p = bundle / "research" / fname
        if not p.is_file():
            err(f"missing config {fname}")
            continue
        raw = p.read_bytes()
        if hashlib.sha256(raw).hexdigest() != CONFIG_RAW_SHA[pk]:
            err(f"config raw sha256 mismatch: {pk}")
        if hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest() != CONFIG_LF_SHA[pk]:
            err(f"config LF sha256 mismatch: {pk}")
        try:
            cfg = json.loads(raw.decode("utf-8"))
        except Exception as exc:  # noqa: BLE001
            err(f"config json invalid {pk}: {exc!r}")
            continue
        if canonical_sha(cfg) != CONFIG_CANON_SHA[pk]:
            err(f"config canonical sha256 mismatch: {pk}")
        if cfg.get("phase_key") != pk:
            err(f"config phase_key mismatch: {pk}")
        m = cfg.get("model") or {}
        got = param_formula(8192, m.get("dim", 0), m.get("layers", 0),
                            m.get("heads", 0), m.get("ff", 0))
        want = EXPECTED_PARAMS.get(cfg.get("variant"))
        if want is None or got != want:
            err(f"model param formula mismatch {pk}: {got} != {want}")
        if cfg.get("seed") not in (20270317, 20270318, 20270319, 20270320):
            err(f"seed outside frozen allocation: {pk}")
    umb = bundle / "research" / UMBRELLA_FILE
    if not umb.is_file():
        err("missing umbrella config")
    else:
        raw = umb.read_bytes()
        if hashlib.sha256(raw).hexdigest() != UMBRELLA_RAW_SHA:
            err("umbrella raw sha256 mismatch")
        try:
            if canonical_sha(json.loads(raw.decode("utf-8"))) != UMBRELLA_CANON_SHA:
                err("umbrella canonical sha256 mismatch")
        except Exception as exc:  # noqa: BLE001
            err(f"umbrella json invalid: {exc!r}")

    # 3) eval manifest + source slices manifest + slice files
    evp = bundle / "research" / EVAL_MANIFEST
    if not evp.is_file():
        err("eval manifest missing")
    else:
        raw = evp.read_bytes()
        if hashlib.sha256(raw).hexdigest() != EVAL_MANIFEST_SHA:
            err("eval manifest sha256 mismatch")
        try:
            ev = json.loads(raw.decode("utf-8"))
            if canonical_sha(ev) != EVAL_MANIFEST_CANON:
                err("eval manifest canonical sha256 mismatch")
            for name, want_sha in SLICE_SHA.items():
                ent = (ev.get("slices") or {}).get(name) or {}
                if ent.get("sha256") != want_sha:
                    err(f"eval manifest slice pin mismatch: {name}")
                fp = bundle / ent.get("file", f"research/scale_protocol_eval_slices/{name}.bin")
                if not fp.is_file():
                    err(f"slice file missing: {name}")
                else:
                    if fp.stat().st_size != SLICE_BYTES:
                        err(f"slice bytes mismatch: {name}")
                    if sha256_file(fp) != want_sha:
                        err(f"slice sha256 mismatch: {name}")
        except Exception as exc:  # noqa: BLE001
            err(f"eval manifest invalid: {exc!r}")
    smp = bundle / "research" / SLICES_MANIFEST
    if not smp.is_file():
        err("source slices manifest missing")
    elif sha256_file(smp) != SLICES_MANIFEST_SHA:
        err("source slices manifest sha256 mismatch")

    # 4) source closure LF hashes + tokenizer + seed receipt
    src_files = SOURCE_MANIFEST.get("files", {})
    for rel, pin in src_files.items():
        p = bundle / rel
        if not p.is_file():
            err(f"source file missing: {rel}")
        elif lf_sha(p) != pin.get("sha256_lf"):
            err(f"source LF sha256 mismatch: {rel}")
    tok = bundle / TOKENIZER_PATH
    if not tok.is_file():
        err("tokenizer missing")
    else:
        if tok.stat().st_size != TOKENIZER_BYTES:
            err("tokenizer bytes mismatch")
        if sha256_file(tok) != TOKENIZER_SHA:
            err("tokenizer sha256 mismatch")
    sr = bundle / "research" / SEED_RECEIPT
    if not sr.is_file():
        err("seed scan receipt missing")
    else:
        if sha256_file(sr) != SEED_RECEIPT_SHA:
            err("seed scan receipt sha256 mismatch")
        try:
            rec = json.loads(sr.read_text(encoding="utf-8"))
            if rec.get("zero_external_hits") is not True:
                err("seed scan receipt zero_external_hits not true")
            if rec.get("collisions_found") not in ([], None):
                err("seed scan receipt has collisions")
            if rec.get("jepa_overlap") not in ([], None):
                err("seed scan receipt JEPA overlap")
        except Exception as exc:  # noqa: BLE001
            err(f"seed scan receipt invalid: {exc!r}")
    if canonical_sha(SOURCE_MANIFEST) != SOURCE_MANIFEST_SHA:
        err("source manifest canonical sha mismatch")

    # 5) disk free (skip for fast manifest-only local preflight unless requested)
    min_free = float(args.min_free_gb or 0.0)
    if args.phase:
        min_free = max(min_free, float(PHASE_MIN_FREE.get(args.phase, 0.0)))
    if not args.skip_torch and min_free <= 0.0:
        min_free = 16.0
    report["disk"] = {"required_gb": min_free or None, "free_gb": None}
    try:
        free_gb = shutil.disk_usage(bundle).free / (1024 ** 3)
        report["disk"]["free_gb"] = round(free_gb, 2)
        if min_free > 0 and free_gb < min_free:
            err(f"free disk {free_gb:.2f} GiB < required {min_free} GiB")
    except Exception as exc:  # noqa: BLE001
        if not args.skip_torch:
            err(f"disk check failed: {exc!r}")

    # 6) Python/GPU environment (skipped for local CPU fast preflight)
    env_rep = {"skip_cuda": bool(args.skip_cuda), "skip_torch": bool(args.skip_torch),
               "python": platform.python_version()}
    if not args.skip_torch:
        try:
            import numpy
            import torch
            import tokenizers
            env_rep["numpy"] = numpy.__version__
            env_rep["torch"] = torch.__version__
            env_rep["tokenizers"] = tokenizers.__version__
            if not args.skip_cuda:
                avail = torch.cuda.is_available()
                env_rep["cuda_available"] = bool(avail)
                if not avail:
                    err("CUDA is not available on pod")
                else:
                    props = torch.cuda.get_device_properties(0)
                    total_mib = round(props.total_memory / (1024 * 1024), 1)
                    env_rep["gpu_name"] = props.name
                    env_rep["gpu_total_mib"] = total_mib
                    if total_mib < 22000:
                        err(f"GPU total memory {total_mib} MiB < 22000 MiB")
        except Exception as exc:  # noqa: BLE001
            err(f"python/torch environment check failed: {exc!r}")
    report["env"] = env_rep
    report["ok"] = not errs
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
'''


def _render_check_env() -> str:
    subs = {
        "__HARNESS__": json.dumps(schema.EXPECTED_HARNESS),
        "__BASE_COMMIT__": json.dumps(schema.EXPECTED_BASE_COMMIT),
        "__CONFIG_FILES__": json.dumps(schema.EXPECTED_CONFIG_FILE, sort_keys=True),
        "__CONFIG_RAW__": json.dumps(schema.EXPECTED_CONFIG_RAW_SHA256, sort_keys=True),
        "__CONFIG_LF__": json.dumps(schema.EXPECTED_CONFIG_LF_SHA256, sort_keys=True),
        "__CONFIG_CANON__": json.dumps(schema.EXPECTED_CONFIG_CANONICAL_SHA256, sort_keys=True),
        "__UMBRELLA_FILE__": json.dumps(schema.UMBRELLA_CONFIG_FILE),
        "__UMBRELLA_RAW__": json.dumps(schema.EXPECTED_UMBRELLA_RAW_SHA256),
        "__UMBRELLA_CANON__": json.dumps(schema.EXPECTED_UMBRELLA_CANONICAL_SHA256),
        "__EVAL_MANIFEST__": json.dumps(schema.EVAL_MANIFEST_FILE),
        "__EVAL_SHA__": json.dumps(schema.EXPECTED_EVAL_MANIFEST_SHA256),
        "__EVAL_CANON__": json.dumps(schema.EXPECTED_EVAL_MANIFEST_CANONICAL_SHA256),
        "__SLICES_MANIFEST__": json.dumps(schema.SLICES_MANIFEST_FILE),
        "__SLICES_SHA__": json.dumps(schema.EXPECTED_SLICES_MANIFEST_SHA256),
        "__SEED_RECEIPT__": json.dumps(schema.SEED_SCAN_RECEIPT_FILE),
        "__SEED_RECEIPT_SHA__": json.dumps(schema.EXPECTED_SEED_SCAN_RECEIPT_SHA256),
        "__SOURCE_MANIFEST__": json.dumps(schema.EXPECTED_SOURCE_MANIFEST, sort_keys=True),
        "__SOURCE_MANIFEST_SHA__": json.dumps(schema.EXPECTED_SOURCE_MANIFEST_SHA256),
        "__TOKENIZER_SHA__": json.dumps(schema.EXPECTED_TOKENIZER_SHA256),
        "__TOKENIZER_BYTES__": json.dumps(schema.EXPECTED_TOKENIZER_BYTES),
        "__SLICE_SHA__": json.dumps(schema.EXPECTED_SLICE_SHA256, sort_keys=True),
        "__SLICE_BYTES__": json.dumps(schema.SLICE_BYTES),
        "__EXPECTED_PARAMS__": json.dumps({
            "126m": schema.EXPECTED_PARAMS_126M,
            "63m": schema.EXPECTED_PARAMS_63M}),
        "__CORPUS_URL__": json.dumps(schema.CORPUS_URL),
        "__CORPUS_BYTES__": json.dumps(schema.EXPECTED_CORPUS_BYTES),
        "__CORPUS_TOKENS__": json.dumps(schema.EXPECTED_CORPUS_TOKENS),
        "__CORPUS_SHA__": json.dumps(schema.EXPECTED_CORPUS_SHA256),
        "__PHASE_MIN_FREE__": json.dumps({
            "s1": 18.0, "s1_lr002": 18.0, "s1_lr001": 18.0,
            "s2_63m": 16.0, "s3_63m": 16.0,
            "s2_126m": 18.0, "s2_126m_lr001": 18.0,
            "s3_126m": 18.0, "s3_126m_lr001": 18.0,
            "s4_126m": 20.0, "s4_126m_lr001": 20.0}),
    }
    text = CHECK_ENV_TEMPLATE
    for k, v in subs.items():
        text = text.replace(k, v)
    if "__" in text.replace("__init__", "").replace("__main__", ""):
        # allow remaining dunder names in code only; template placeholders must be gone
        leftovers = [tok for tok in subs if tok in text]
        if leftovers:
            raise RuntimeError(f"unreplaced check_env placeholders: {leftovers}")
    return text


def _tar_deterministic(tar_path: Path, out_dir: Path) -> None:
    files = sorted(p for p in out_dir.rglob("*") if p.is_file())
    raw = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0,
                       compresslevel=9) as gz:
        with tarfile.open(fileobj=gz, mode="w") as tf:
            for p in files:
                rel = p.relative_to(out_dir).as_posix()
                data = p.read_bytes()
                ti = tarfile.TarInfo(name=rel)
                ti.size = len(data)
                ti.mtime = 0
                ti.mode = 0o644
                ti.uid = 0
                ti.gid = 0
                ti.uname = ""
                ti.gname = ""
                ti.type = tarfile.REGTYPE
                tf.addfile(ti, io.BytesIO(data))
    tar_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = tar_path.with_suffix(tar_path.suffix + ".tmp")
    tmp.write_bytes(raw.getvalue())
    os.replace(tmp, tar_path)


def build_bundle(worktree: Path, out_dir: Path, tar_path: Path) -> dict:
    worktree = Path(worktree).resolve()
    out_dir = Path(out_dir)
    tar_path = Path(tar_path)
    # Verify everything frozen before copying any bytes.
    probs, configs = schema.validate_all_frozen_configs(worktree)
    if probs:
        raise RuntimeError("frozen config validation failed: " + "; ".join(probs))
    eval_probs, eval_info = schema.validate_eval_manifest_files(worktree)
    if eval_probs:
        raise RuntimeError("eval manifest validation failed: " + "; ".join(eval_probs))
    seed_path = worktree / "research" / schema.SEED_SCAN_RECEIPT_FILE
    if not seed_path.is_file():
        raise RuntimeError(f"seed scan receipt missing: {seed_path}")
    seed_raw = seed_path.read_bytes()
    if schema.EXPECTED_SEED_SCAN_RECEIPT_SHA256 == "PENDING_RECEIPT_SHA256":
        raise RuntimeError("seed scan receipt pin is still pending in schema")
    seed_probs = schema.validate_seed_scan_receipt(
        schema.strict_json_loads(seed_raw, "seed_receipt"), raw=seed_raw)
    if seed_probs:
        raise RuntimeError("seed scan receipt validation failed: " + "; ".join(seed_probs))
    # Source closure: worktree clean for pinned files + blob == base commit.
    source_manifest = schema.EXPECTED_SOURCE_MANIFEST
    if schema.source_manifest_sha256(source_manifest) != schema.EXPECTED_SOURCE_MANIFEST_SHA256:
        raise RuntimeError("source manifest canonical hash mismatch")
    for rel, pin in source_manifest["files"].items():
        src = worktree / rel
        if not src.is_file():
            raise RuntimeError(f"missing source file: {src}")
        expected_blob = git_out(worktree, ["rev-parse", f"{schema.EXPECTED_BASE_COMMIT}:{rel}"])
        actual_blob = git_out(worktree, ["hash-object", str(src)])
        if actual_blob != expected_blob or expected_blob != pin["blob_sha1"]:
            raise RuntimeError(f"source blob mismatch for {rel}")
        if schema.lf_normalized_sha256(src.read_bytes()) != pin["sha256_lf"]:
            raise RuntimeError(f"source LF sha mismatch for {rel}")
        dirty = git_out(worktree, ["status", "--porcelain", "--", rel])
        if dirty:
            raise RuntimeError(f"source file dirty in worktree: {rel}: {dirty}")

    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)
    pins: list[dict] = []

    def copy_file(src: Path, rel_dest: str, source_desc: str,
                  commit: str | None = None, extra: dict | None = None):
        if not src.is_file():
            raise RuntimeError(f"required file missing: {src}")
        dest = out_dir / rel_dest
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dest)
        rec = {
            "path": rel_dest,
            "bytes": dest.stat().st_size,
            "sha256": sha256_file(dest),
            "source": source_desc,
            "source_commit": commit,
        }
        if extra:
            rec.update(extra)
        pins.append(rec)

    # Frozen configs + umbrella + eval/slices manifests + seed receipt
    for pk in schema.PHASE_KEYS:
        fname = schema.EXPECTED_CONFIG_FILE[pk]
        copy_file(worktree / "research" / fname, f"research/{fname}",
                  f"frozen config {fname}")
    copy_file(worktree / "research" / schema.UMBRELLA_CONFIG_FILE,
              f"research/{schema.UMBRELLA_CONFIG_FILE}", "frozen umbrella config")
    copy_file(worktree / "research" / schema.EVAL_MANIFEST_FILE,
              f"research/{schema.EVAL_MANIFEST_FILE}", "frozen scale eval manifest")
    copy_file(worktree / "research" / schema.SLICES_MANIFEST_FILE,
              f"research/{schema.SLICES_MANIFEST_FILE}",
              "frozen JEPA new-direction slices manifest (verbatim)")
    copy_file(seed_path, f"research/{schema.SEED_SCAN_RECEIPT_FILE}",
              "frozen seed scan receipt")
    for rel in SLICE_FILES:
        copy_file(worktree / rel, rel, "frozen eval slice bin")
    # Harness modules
    for name in HARNESS_FILES:
        copy_file(worktree / "research" / name, f"research/{name}",
                  f"package harness {name}")
    # Source closure
    for rel, pin in source_manifest["files"].items():
        copy_file(worktree / rel, rel,
                  f"{schema.EXPECTED_BASE_COMMIT}:{rel}",
                  commit=schema.EXPECTED_BASE_COMMIT,
                  extra={"source_blob_sha1": pin["blob_sha1"],
                         "source_sha256_lf": pin["sha256_lf"]})
    # Tokenizer
    tok_src = worktree / "data" / "chat_en_bpe8k.json"
    if not tok_src.is_file():
        raise RuntimeError(f"tokenizer missing: {tok_src}")
    copy_file(tok_src, "data/chat_en_bpe8k.json", "shared tokenizer")

    # Generated wrappers
    templates: dict[str, str] = {
        "check_env.py": _render_check_env(),
        "start_scale_protocol.sh": (
            "#!/bin/bash\n# generic usage: bash start_scale_protocol.sh <phase>\n"
            "set -euo pipefail\n"
            "if [ $# -lt 1 ]; then echo 'usage: bash start_scale_protocol.sh <phase>'; exit 2; fi\n"
            "exec bash \"start_scale_protocol_$1.sh\"\n"),
        "start_scale_protocol_s1.sh": render_start_script("s1"),
        "status_scale_protocol.py": STATUS_TEMPLATE.format(
            name="status_scale_protocol.py", phase_arg="s1",
            workspace=schema.WORKSPACE),
        "status_scale_protocol_s1.py": STATUS_TEMPLATE.format(
            name="status_scale_protocol_s1.py", phase_arg="s1",
            workspace=schema.WORKSPACE),
    }
    for pk in schema.PHASE_KEYS:
        templates[phase_start_name(pk)] = render_start_script(pk)
        templates[phase_status_name(pk)] = STATUS_TEMPLATE.format(
            name=phase_status_name(pk), phase_arg=pk, workspace=schema.WORKSPACE)
    for name, content in sorted(templates.items()):
        dest = out_dir / name
        dest.write_text(content, encoding="utf-8", newline="\n")
        if name.endswith(".sh"):
            try:
                dest.chmod(0o755)
            except OSError:
                pass
        pins.append({
            "path": name,
            "bytes": dest.stat().st_size,
            "sha256": sha256_file(dest),
            "source": "generated by build_scale_protocol_bundle.py",
            "source_commit": None,
        })

    configs_meta = {}
    for pk in schema.PHASE_KEYS:
        cfg = configs[pk]
        configs_meta[pk] = {
            "config": f"research/{schema.EXPECTED_CONFIG_FILE[pk]}",
            "config_sha256": schema.EXPECTED_CONFIG_RAW_SHA256[pk],
            "config_sha256_lf": schema.EXPECTED_CONFIG_LF_SHA256[pk],
            "config_canonical_sha256": schema.EXPECTED_CONFIG_CANONICAL_SHA256[pk],
            "phase": cfg["phase"],
            "phase_key": pk,
            "name": cfg["name"],
            "seed": cfg["seed"],
            "variant": cfg["variant"],
            "model_params": cfg["model"]["expected_params"],
            "source_manifest_sha256": schema.EXPECTED_SOURCE_MANIFEST_SHA256,
            "eval_manifest_sha256": schema.EXPECTED_EVAL_MANIFEST_SHA256,
            "budget": {"cap_usd": cfg["budget"]["cap_usd"],
                       "ttl_hours": cfg["budget"]["ttl_hours"],
                       "pod_name": cfg["budget"]["pod_name"]},
        }
    pins_doc = {
        "schema_version": 1,
        "harness": schema.EXPECTED_HARNESS,
        "base_commit": schema.EXPECTED_BASE_COMMIT,
        "workspace": schema.WORKSPACE,
        "created_utc": configs["s1_lr002"]["created_utc"],
        "umbrella": {
            "config": f"research/{schema.UMBRELLA_CONFIG_FILE}",
            "config_sha256": schema.EXPECTED_UMBRELLA_RAW_SHA256,
            "config_sha256_lf": schema.EXPECTED_UMBRELLA_LF_SHA256,
            "config_canonical_sha256": schema.EXPECTED_UMBRELLA_CANONICAL_SHA256,
        },
        "configs": configs_meta,
        "eval_manifest": {
            "path": f"research/{schema.EVAL_MANIFEST_FILE}",
            "sha256": schema.EXPECTED_EVAL_MANIFEST_SHA256,
            "canonical_sha256": schema.EXPECTED_EVAL_MANIFEST_CANONICAL_SHA256,
            "source_slices_manifest_sha256": schema.EXPECTED_SLICES_MANIFEST_SHA256,
        },
        "seed_scan": {"path": f"research/{schema.SEED_SCAN_RECEIPT_FILE}",
                      "sha256": schema.EXPECTED_SEED_SCAN_RECEIPT_SHA256},
        "source_manifest_sha256": schema.EXPECTED_SOURCE_MANIFEST_SHA256,
        "tokenizer_sha256": schema.EXPECTED_TOKENIZER_SHA256,
        "files": sorted(pins, key=lambda x: x["path"]),
    }
    pins_path = out_dir / "pins.json"
    pins_path.write_text(json.dumps(pins_doc, ensure_ascii=True, indent=2,
                                    sort_keys=True) + "\n", encoding="utf-8")
    _tar_deterministic(tar_path, out_dir)
    file_manifest = [{"path": p.relative_to(out_dir).as_posix(),
                      "bytes": p.stat().st_size,
                      "sha256": sha256_file(p)}
                     for p in sorted(out_dir.rglob("*")) if p.is_file()]
    return {
        "harness": schema.EXPECTED_HARNESS,
        "workspace": schema.WORKSPACE,
        "bundle_dir": str(out_dir),
        "tar_path": str(tar_path),
        "tar_bytes": tar_path.stat().st_size,
        "tar_sha256": sha256_file(tar_path),
        "pins_path": str(pins_path),
        "pins_sha256": sha256_file(pins_path),
        "pins_count": len(pins_doc["files"]),
        "file_count_in_tar": len(file_manifest),
        "files": file_manifest,
        "configs": configs_meta,
        "eval_manifest_sha256": schema.EXPECTED_EVAL_MANIFEST_SHA256,
        "source_manifest_sha256": schema.EXPECTED_SOURCE_MANIFEST_SHA256,
        "tokenizer_sha256": schema.EXPECTED_TOKENIZER_SHA256,
        "seed_scan_receipt_sha256": schema.EXPECTED_SEED_SCAN_RECEIPT_SHA256,
        "generated_utc": now_utc(),
    }


def verify_tar(tar_path: Path, sha_record: Path | None = None) -> dict:
    problems: list[str] = []
    tar_path = Path(tar_path)
    if not tar_path.is_file():
        return {"ok": False, "problems": [f"tar missing: {tar_path}"]}
    tar_sha = sha256_file(tar_path)
    tar_bytes = tar_path.stat().st_size
    files: dict[str, bytes] = {}
    names: list[str] = []
    try:
        with tarfile.open(tar_path, "r:gz") as tf:
            for m in tf.getmembers():
                name = m.name
                if not m.isreg():
                    problems.append(f"non-regular tar member {name!r}")
                    continue
                parts = [p for p in name.split("/") if p not in ("", ".")]
                if (not parts or name.startswith(("/", "\\"))
                        or any(p == ".." or ":" in p for p in parts)):
                    problems.append(f"unsafe tar member {name!r}")
                    continue
                fh = tf.extractfile(m)
                if fh is None:
                    problems.append(f"cannot read tar member {name!r}")
                    continue
                files[name] = fh.read()
                names.append(name)
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "problems": [f"cannot read tar: {exc!r}"]}
    if names != sorted(names):
        problems.append("tar entries not sorted")
    if len(names) != len(set(names)):
        problems.append("duplicate tar entries")
    if "pins.json" not in files:
        problems.append("pins.json missing from tar")
        return {"ok": False, "problems": problems, "tar_sha256": tar_sha,
                "tar_bytes": tar_bytes}
    try:
        pins = json.loads(files["pins.json"].decode("utf-8"))
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "problems": problems + [f"bad pins.json: {exc!r}"],
                "tar_sha256": tar_sha, "tar_bytes": tar_bytes}
    pinned = pins.get("files") if isinstance(pins, dict) else None
    if not isinstance(pinned, list) or not pinned:
        problems.append("pins files missing")
        pinned = []
    pinned_paths = set()
    for item in pinned:
        if not isinstance(item, dict) or not isinstance(item.get("path"), str):
            problems.append("malformed pin entry")
            continue
        rel = item["path"]
        pinned_paths.add(rel)
        if rel not in files:
            problems.append(f"pinned file missing from tar: {rel}")
            continue
        if len(files[rel]) != int(item.get("bytes", -1)):
            problems.append(f"pinned bytes mismatch: {rel}")
        if sha256_bytes(files[rel]) != item.get("sha256"):
            problems.append(f"pinned sha mismatch: {rel}")
    extra = sorted(set(files) - pinned_paths - {"pins.json"})
    if extra:
        problems.append(f"unpinned files in tar: {extra}")
    if len(files) - 1 != len(pinned):
        problems.append("pins count != non-pins file count")
    # Verify config/eval/manifest/seed/tokenizer pins from bytes alone
    for pk, fname in schema.EXPECTED_CONFIG_FILE.items():
        rel = f"research/{fname}"
        if rel not in files:
            problems.append(f"config missing from tar: {rel}")
            continue
        raw = files[rel]
        if sha256_bytes(raw) != schema.EXPECTED_CONFIG_RAW_SHA256[pk]:
            problems.append(f"config raw hash mismatch in tar: {pk}")
        if schema.lf_normalized_sha256(raw) != schema.EXPECTED_CONFIG_LF_SHA256[pk]:
            problems.append(f"config LF hash mismatch in tar: {pk}")
        try:
            if schema.canonical_json_sha256(schema.strict_json_loads(raw)) != \
                    schema.EXPECTED_CONFIG_CANONICAL_SHA256[pk]:
                problems.append(f"config canonical hash mismatch in tar: {pk}")
        except Exception as exc:  # noqa: BLE001
            problems.append(f"config parse error in tar {pk}: {exc!r}")
    for rel, want in [
        (f"research/{schema.UMBRELLA_CONFIG_FILE}", schema.EXPECTED_UMBRELLA_RAW_SHA256),
        (f"research/{schema.EVAL_MANIFEST_FILE}", schema.EXPECTED_EVAL_MANIFEST_SHA256),
        (f"research/{schema.SLICES_MANIFEST_FILE}", schema.EXPECTED_SLICES_MANIFEST_SHA256),
        (f"research/{schema.SEED_SCAN_RECEIPT_FILE}", schema.EXPECTED_SEED_SCAN_RECEIPT_SHA256),
        ("data/chat_en_bpe8k.json", schema.EXPECTED_TOKENIZER_SHA256),
    ]:
        if rel not in files:
            problems.append(f"missing required tar file: {rel}")
        elif sha256_bytes(files[rel]) != want:
            problems.append(f"tar file hash mismatch: {rel}")
    for name in schema.ALL_EVAL_SLICES:
        rel = schema.SLICE_FILES[name]
        if rel not in files:
            problems.append(f"missing slice in tar: {rel}")
        elif sha256_bytes(files[rel]) != schema.EXPECTED_SLICE_SHA256[name]:
            problems.append(f"slice hash mismatch in tar: {name}")
    for rel, pin in schema.EXPECTED_SOURCE_MANIFEST["files"].items():
        if rel not in files:
            problems.append(f"missing source in tar: {rel}")
        elif schema.lf_normalized_sha256(files[rel]) != pin["sha256_lf"]:
            problems.append(f"source LF hash mismatch in tar: {rel}")
    expected_tar_sha = None
    if sha_record is not None:
        if not Path(sha_record).is_file():
            problems.append(f"sha record missing: {sha_record}")
        else:
            m = __import__("re").search(r"sha256=([0-9a-f]{64})",
                                        Path(sha_record).read_text(encoding="utf-8"))
            if not m:
                problems.append("sha record missing sha256=")
            else:
                expected_tar_sha = m.group(1)
                if expected_tar_sha != tar_sha:
                    problems.append("tar sha256 != sha record")
    return {
        "ok": not problems,
        "problems": problems,
        "tar_path": str(tar_path),
        "tar_sha256": tar_sha,
        "tar_bytes": tar_bytes,
        "file_count": len(files),
        "pins_count": len(pinned),
        "expected_tar_sha256": expected_tar_sha,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--worktree", default=str(ROOT))
    ap.add_argument("--out-dir", default="")
    ap.add_argument("--tar", default="")
    ap.add_argument("--meta-out", default="")
    ap.add_argument("--sha-out", default="")
    ap.add_argument("--verify-tar", default="")
    ap.add_argument("--sha-record", default="")
    args = ap.parse_args(argv)
    if args.verify_tar:
        res = verify_tar(Path(args.verify_tar),
                         Path(args.sha_record) if args.sha_record else None)
        print(json.dumps(res, indent=2, sort_keys=True))
        return 0 if res["ok"] else 2
    tmp_root = Path(os.environ.get("TEMP", os.environ.get("TMP", "."))) / "opencode"
    default_bt = tmp_root / "next_wave_scan_tmp" / "scale_protocol_build_tmp"
    out_dir = Path(args.out_dir) if args.out_dir else default_bt / "scale_protocol_bundle"
    tar_path = Path(args.tar) if args.tar else tmp_root / "scale_protocol_bundle.tar"
    meta_out = Path(args.meta_out) if args.meta_out else default_bt / "scale_protocol_build_meta.json"
    sha_out = Path(args.sha_out) if args.sha_out else default_bt / "scale_protocol_bundle_sha256.txt"
    worktree = Path(args.worktree).resolve()
    result = build_bundle(worktree, out_dir, tar_path)
    meta = {
        "build_result": result,
        "worktree_head": git_out(worktree, ["rev-parse", "HEAD"]),
        "worktree_branch": git_out(worktree, ["rev-parse", "--abbrev-ref", "HEAD"]),
        "generated_utc": now_utc(),
    }
    meta_out.parent.mkdir(parents=True, exist_ok=True)
    meta_out.write_text(json.dumps(meta, indent=2, sort_keys=True) + "\n",
                        encoding="utf-8")
    sha_out.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        f"tar={tar_path}",
        f"bytes={result['tar_bytes']}",
        f"sha256={result['tar_sha256']}",
        f"pins_count={result['pins_count']}",
        f"pins_sha256={result['pins_sha256']}",
        f"pins.json={result['pins_sha256']}  pins.json",
    ]
    for item in result["files"]:
        lines.append(f"{item['sha256']}  {item['path']}")
    sha_out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    summary = {k: result[k] for k in (
        "harness", "workspace", "bundle_dir", "tar_path", "tar_bytes",
        "tar_sha256", "pins_path", "pins_sha256", "pins_count",
        "file_count_in_tar", "eval_manifest_sha256", "source_manifest_sha256",
        "tokenizer_sha256", "seed_scan_receipt_sha256")}
    summary["meta_out"] = str(meta_out)
    summary["sha_out"] = str(sha_out)
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
