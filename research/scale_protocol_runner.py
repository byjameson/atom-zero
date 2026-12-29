"""Pod-side runner for the frozen scale-protocol phases (prepare-only S0).

Supports independent phase/candidate configs:

  python research/scale_protocol_runner.py --phase s1 --workspace /workspace/scale126m
  python research/scale_protocol_runner.py --phase s2_63m --workspace /workspace/scale126m
  python research/scale_protocol_runner.py --phase s2_126m --workspace /workspace/scale126m
  python research/scale_protocol_runner.py --phase s2_126m_lr001 --workspace /workspace/scale126m
  python research/scale_protocol_runner.py --phase s3_63m --workspace /workspace/scale126m
  python research/scale_protocol_runner.py --phase s3_126m --workspace /workspace/scale126m
  python research/scale_protocol_runner.py --phase s3_126m_lr001 --workspace /workspace/scale126m
  python research/scale_protocol_runner.py --phase s4_126m --workspace /workspace/scale126m
  python research/scale_protocol_runner.py --phase s4_126m_lr001 --workspace /workspace/scale126m

``--phase s1`` runs the default lr0.02 arm then the optional lr0.01 dev probe
arm sequentially on one pod (shared corpus download) and writes the frozen
deterministic LR decision to ``artifacts/s1/s1_decision.json``.  Every other
phase runs one frozen config on its own pod; one pod at a time across phases.

``--preflight-only`` is CPU-only, never launches/downloads the 12GB corpus and
never requires a GPU: it validates frozen config hashes/schema, source pins,
bundle pins (if present), eval manifest + slice files + tokenizer hashes,
seed-scan receipt (fail-closed), exact model parameter counts/from_config,
trainer CLI flag acceptance, and a tiny CPU forward/backward/optimizer smoke.
It clearly marks the remote corpus check (size + SHA-256 + token-id range) as
required at pod launch.  Any pin/schema/hash drift fails closed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import shutil
import signal
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for _p in (str(ROOT), str(ROOT / "src"), str(ROOT / "research")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import scale_protocol_schema as schema  # noqa: E402
import scale_protocol_sampler as sampler_mod  # noqa: E402
import scale_protocol_eval as eval_mod  # noqa: E402

RUN_SCHEMA = "atomzero.scale_protocol.run.v1"
STATUS_SCHEMA = "atomzero.scale_protocol.status.v1"
PHASE_GROUPS = {
    "s1": ("s1_lr002", "s1_lr001"),
}
ALL_PHASE_CHOICES = list(schema.PHASE_KEYS) + ["s1"]


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _atomic_write_json(path: str | Path, obj: dict) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n",
                   encoding="utf-8")
    os.replace(tmp, path)


def _append_log(logfile: Path | None, msg: str) -> None:
    line = f"[{now_utc()}] {msg}"
    print(line, flush=True)
    if logfile is not None:
        logfile.parent.mkdir(parents=True, exist_ok=True)
        with logfile.open("a", encoding="utf-8", newline="\n") as fh:
            fh.write(line + "\n")


def _resolve_phase_configs(workspace: Path, phase_arg: str,
                           config_arg: str = "") -> tuple[list[str], str]:
    """Return (phase_keys to run, status_group_key)."""
    if config_arg:
        p = Path(config_arg)
        if not p.is_absolute() and not p.is_file():
            p = workspace / p
        cfg, raw = schema.load_config_file(p)
        pk = cfg.get("phase_key")
        if pk not in schema.PHASE_KEYS:
            raise RuntimeError(f"config phase_key {pk!r} not recognized")
        probs = schema.validate_config(cfg, pk, raw=raw)
        if probs:
            raise RuntimeError("config validation failed: " + "; ".join(probs))
        if phase_arg and phase_arg not in (pk, cfg.get("phase", "")):
            raise RuntimeError(f"--phase {phase_arg!r} does not match config {pk!r}")
        return [pk], pk
    if phase_arg == "s1":
        return list(PHASE_GROUPS["s1"]), "s1"
    if phase_arg in schema.PHASE_KEYS:
        return [phase_arg], phase_arg
    raise RuntimeError(f"unknown --phase {phase_arg!r}")


def load_configs_for_phase(workspace: Path, phase_keys: list[str]) -> dict[str, dict]:
    out = {}
    for pk in phase_keys:
        path = workspace / "research" / schema.EXPECTED_CONFIG_FILE[pk]
        if not path.is_file():
            raise RuntimeError(f"missing frozen config: {path}")
        cfg, raw = schema.load_config_file(path)
        probs = schema.validate_config(cfg, pk, raw=raw)
        if probs:
            raise RuntimeError(f"{pk} config validation failed: " + "; ".join(probs))
        out[pk] = cfg
    return out


def verify_workspace_pins(workspace: Path, require_pins: bool) -> dict:
    """Verify pins.json (bundle) and frozen source/eval/tokenizer files."""
    problems: list[str] = []
    report: dict = {"pins_present": False, "pins_checked": 0,
                    "pins_expected": 0, "problems": problems}
    pins_path = workspace / "pins.json"
    if pins_path.is_file():
        report["pins_present"] = True
        try:
            pins = schema.strict_json_loads(pins_path.read_bytes(), "pins.json")
        except ValueError as exc:
            problems.append(str(exc))
            pins = {}
        if not isinstance(pins, dict):
            problems.append("pins.json must be an object")
            pins = {}
        if pins.get("harness") != schema.EXPECTED_HARNESS:
            problems.append("pins harness mismatch")
        if pins.get("base_commit") != schema.EXPECTED_BASE_COMMIT:
            problems.append("pins base_commit mismatch")
        files = pins.get("files")
        if not isinstance(files, list) or not files:
            problems.append("pins.json files list missing")
            files = []
        report["pins_expected"] = len(files)
        seen = set()
        for item in files:
            if not isinstance(item, dict) or not isinstance(item.get("path"), str):
                problems.append("pins.json malformed entry")
                continue
            rel = item["path"]
            if rel in seen:
                problems.append(f"duplicate pin entry {rel}")
            seen.add(rel)
            p = workspace / rel
            if not p.is_file():
                problems.append(f"pinned file missing: {rel}")
                continue
            if p.stat().st_size != int(item.get("bytes", -1)):
                problems.append(f"pinned file bytes mismatch: {rel}")
            if schema.sha256_file(p) != item.get("sha256"):
                problems.append(f"pinned file sha256 mismatch: {rel}")
            report["pins_checked"] += 1
        if report["pins_checked"] != report["pins_expected"]:
            problems.append(
                f"pins checked {report['pins_checked']}/{report['pins_expected']}")
        # Verify config metadata pins match schema constants
        cfgs = pins.get("configs") or {}
        if not isinstance(cfgs, dict):
            problems.append("pins configs missing")
        else:
            for pk in schema.PHASE_KEYS:
                m = cfgs.get(pk)
                if not isinstance(m, dict):
                    problems.append(f"pins missing config metadata for {pk}")
                    continue
                if m.get("config_sha256") != schema.EXPECTED_CONFIG_RAW_SHA256[pk] \
                        or m.get("config_sha256_lf") != schema.EXPECTED_CONFIG_LF_SHA256[pk] \
                        or m.get("config_canonical_sha256") != schema.EXPECTED_CONFIG_CANONICAL_SHA256[pk]:
                    problems.append(f"pins config hash mismatch for {pk}")
                if m.get("config") != f"research/{schema.EXPECTED_CONFIG_FILE[pk]}":
                    problems.append(f"pins config path mismatch for {pk}")
        if pins.get("umbrella") is not None:
            um = pins["umbrella"]
            if um.get("config_sha256_lf") != schema.EXPECTED_UMBRELLA_LF_SHA256 \
                    or um.get("config_canonical_sha256") != schema.EXPECTED_UMBRELLA_CANONICAL_SHA256:
                problems.append("pins umbrella hash mismatch")
    elif require_pins:
        problems.append("pins.json missing in workspace")

    cfg_probs, _configs = schema.validate_all_frozen_configs(workspace)
    problems.extend(cfg_probs)
    problems.extend(schema.validate_source_files(workspace))
    eval_probs, _info = schema.validate_eval_manifest_files(workspace)
    problems.extend(eval_probs)
    tok = workspace / "data" / "chat_en_bpe8k.json"
    if not tok.is_file():
        problems.append(f"tokenizer missing: {tok}")
    else:
        if tok.stat().st_size != schema.EXPECTED_TOKENIZER_BYTES:
            problems.append("tokenizer bytes mismatch")
        if schema.sha256_file(tok) != schema.EXPECTED_TOKENIZER_SHA256:
            problems.append("tokenizer sha256 mismatch")
    return report


def verify_seed_scan(workspace: Path, cfg: dict) -> dict:
    problems: list[str] = []
    path = workspace / "research" / schema.SEED_SCAN_RECEIPT_FILE
    report = {"path": str(path), "sha256": None, "ok": False,
              "problems": problems}
    if not path.is_file():
        problems.append(f"seed scan receipt missing: {path}")
        return report
    raw = path.read_bytes()
    report["sha256"] = schema.sha256_bytes(raw)
    if schema.EXPECTED_SEED_SCAN_RECEIPT_SHA256 == "PENDING_RECEIPT_SHA256":
        problems.append("seed scan receipt pin is not frozen")
    elif report["sha256"] != schema.EXPECTED_SEED_SCAN_RECEIPT_SHA256:
        problems.append("seed scan receipt sha256 mismatch")
    try:
        receipt = schema.strict_json_loads(raw, "seed_scan_receipt")
    except ValueError as exc:
        problems.append(str(exc))
        receipt = {}
    problems.extend(schema.validate_seed_scan_receipt(
        receipt, raw=raw, expected_sha=schema.EXPECTED_SEED_SCAN_RECEIPT_SHA256))
    if receipt.get("requested_seeds") != schema.SEED_SCAN["requested_seeds"]:
        problems.append("seed scan receipt requested seeds mismatch")
    seed = cfg.get("seed")
    if seed not in schema.SEED_SCAN["fresh_seeds"]:
        problems.append(f"config seed {seed} not in frozen allocation")
    if seed in (20261251, 20261252, 20261253):
        problems.append("config seed collides with JEPA pilot seeds")
    if cfg.get("seed_scan") != schema.SEED_SCAN:
        problems.append("config seed_scan summary mismatch")
    report["ok"] = not problems
    return report


def cpu_model_audit(cfg: dict) -> dict:
    """Exact CPU parameter/config audit for the config's model."""
    problems: list[str] = []
    variant = schema.EXPECTED_PHASE_VARIANT[cfg["phase_key"]]
    spec = schema.MODEL_SPECS[variant]
    m = cfg["model"]
    try:
        formula = schema.param_formula(8192, m["dim"], m["layers"], m["heads"], m["ff"])
        if formula != spec["expected_params"]:
            problems.append(f"formula {formula} != {spec['expected_params']}")
        import torch
        from atomzero.transformer import TransformerLM, transformer_from_config
        model = TransformerLM(
            8192, m["dim"], m["layers"], m["heads"], m["ff"],
            max_seq=512, causal_sdpa=True, modern_block=True)
        params = int(sum(p.numel() for p in model.parameters()))
        if params != spec["expected_params"]:
            problems.append(f"CPU params {params} != {spec['expected_params']}")
        config_dict = model.config_dict()
        if config_dict != spec["expected_config_subset"]:
            problems.append("model.config_dict() != frozen expected_config_subset")
        if model.ttt_config != {"enabled": False}:
            problems.append("TTT unexpectedly enabled")
        if model.uses_hybrid or model.uses_speedrun_tricks:
            problems.append("hybrid/speedrun branch unexpectedly enabled")
        if not model.modern_block or not model.rope or not model.causal_sdpa:
            problems.append("modern_block/rope/causal_sdpa not all enabled")
        if m["dim"] // m["heads"] != 64 or (m["dim"] // m["heads"]) % 2 != 0:
            problems.append("head_dim must be 64 and even for RoPE")
        if m["ff"] % 64 != 0:
            problems.append("ff must be multiple of 64")
        rebuilt = transformer_from_config(config_dict)
        params2 = int(sum(p.numel() for p in rebuilt.parameters()))
        if params2 != spec["expected_params"]:
            problems.append("from_config params mismatch")
        del model, rebuilt
        return {"ok": not problems, "variant": variant, "formula": formula,
                "params": params, "expected_params": spec["expected_params"],
                "config_dict_exact": config_dict == spec["expected_config_subset"],
                "ttt": False, "hybrid": False, "speedrun_tricks": False,
                "causal_sdpa": True, "modern_block": True, "head_dim": 64,
                "ff_multiple_of_64": m["ff"] % 64 == 0,
                "from_config_roundtrip_params": params2,
                "problems": problems}
    except Exception as exc:  # noqa: BLE001
        problems.append(f"CPU model audit failed: {exc!r}")
        return {"ok": False, "variant": variant, "problems": problems}


def cpu_tiny_smoke() -> dict:
    """Small CPU forward/backward/Muon-step smoke with exact recipe flags."""
    problems: list[str] = []
    try:
        import torch
        import torch.nn.functional as F
        from atomzero.transformer import TransformerLM
        from atomzero.muon import build_optimizer
        torch.manual_seed(20270317)
        model = TransformerLM(8192, 64, 2, 4, 128, max_seq=512,
                              causal_sdpa=True, modern_block=True)
        opt = build_optimizer(model, "muon", lr=0.0006,
                              betas=(0.9, 0.95), eps=1e-8, weight_decay=0.1,
                              muon_lr=0.02, muon_momentum=0.95,
                              muon_ns_steps=5, muon_nesterov=True,
                              muon_weight_decay=0.1, muon_scale="standard")
        x = torch.randint(0, 8192, (2, 16))
        y = torch.randint(0, 8192, (2, 16))
        logits = model(x)
        loss = F.cross_entropy(logits.reshape(-1, 8192), y.reshape(-1))
        if not torch.isfinite(loss):
            problems.append("tiny smoke loss not finite")
        loss.backward()
        opt.step()
        finite = all(torch.isfinite(p).all().item() for p in model.parameters())
        if not finite:
            problems.append("tiny smoke produced non-finite parameters")
        return {"ok": not problems, "loss": float(loss.detach()),
                "params": int(sum(p.numel() for p in model.parameters())),
                "device": "cpu", "optimizer_step_finite": finite,
                "problems": problems}
    except Exception as exc:  # noqa: BLE001
        problems.append(f"tiny CPU smoke failed: {exc!r}")
        return {"ok": False, "problems": problems}


def check_cli_acceptance(workspace: Path, cfg: dict) -> dict:
    problems: list[str] = []
    pk = cfg["phase_key"]
    corpus = str(workspace / schema.EXPECTED_CORPUS_RELPATH)
    out = str(workspace / "checkpoints" / pk)
    cli = schema.build_trainer_cli(
        cfg, corpus_path=corpus, out_dir=out,
        batch=schema.BATCH_PRIMARY, grad_accum=schema.GRAD_ACCUM_PRIMARY)
    try:
        import research.train_dense_lm as tdl
        parsed = tdl.build_parser().parse_args(cli)
        if parsed.optimizer != "muon" or parsed.muon_lr != schema.EXPECTED_PHASE_MUON_LR[pk]:
            problems.append("parsed optimizer/muon_lr mismatch")
        if parsed.batch != 32 or parsed.grad_accum != 8:
            problems.append("parsed batch/grad_accum mismatch")
        if parsed.steps != schema.EXPECTED_PHASE_STEPS[pk] or parsed.total_steps != schema.EXPECTED_PHASE_STEPS[pk]:
            problems.append("parsed steps/total_steps mismatch")
        if parsed.dim != cfg["model"]["dim"] or parsed.layers != cfg["model"]["layers"] \
                or parsed.heads != cfg["model"]["heads"] or parsed.ff != cfg["model"]["ff"]:
            problems.append("parsed model geometry mismatch")
        if parsed.seed != cfg["seed"] or parsed.lr != schema.ADAMW_LR \
                or parsed.warmup != schema.WARMUP_STEPS or parsed.save_every != 500:
            problems.append("parsed seed/lr/warmup/save-every mismatch")
        if bool(parsed.ttt_layers) or parsed.ttt_every or parsed.memory_module != "none" \
                or parsed.speedrun_tricks or parsed.smear_gate or parsed.unet_skips \
                or parsed.bigram_hash or parsed.linear_attn_ratio != 0.0 or parsed.hybrid_layers:
            problems.append("forbidden TTT/speedrun/hybrid flag parsed enabled")
        if bool(parsed.resume) != bool(pk.startswith("s4_")):
            problems.append("parsed --resume mismatch")
        if parsed.no_checkpoint is not True or parsed.causal_sdpa is not True \
                or parsed.modern_block is not True:
            problems.append("parsed --no-checkpoint/--causal-sdpa/--modern-block mismatch")
        env = dict(os.environ)
        env["PYTHONPATH"] = os.pathsep.join(
            [str(workspace), str(workspace / "src"), env.get("PYTHONPATH", "")])
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        for script, required in [
            ("research/train_dense_lm.py",
             ["--modern-block", "--causal-sdpa", "--optimizer", "--muon-lr",
              "--muon-momentum", "--muon-ns-steps", "--muon-wd", "--muon-scale",
              "--no-checkpoint", "--total-steps", "--resume", "--save-every"]),
            ("research/eval_pretrain.py",
             ["--checkpoint", "--corpus", "--tokenizer", "--seq", "--windows",
              "--device", "--out"]),
        ]:
            res = subprocess.run(
                [sys.executable, str(workspace / script), "--help"],
                cwd=str(workspace), env=env, capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=120)
            if res.returncode != 0:
                problems.append(f"{script} --help rc={res.returncode}")
                continue
            text = (res.stdout or "") + "\n" + (res.stderr or "")
            for flag in required:
                if flag not in text:
                    problems.append(f"{script} --help missing flag {flag}")
        cli_probs = []
    except Exception as exc:  # noqa: BLE001
        problems.append(f"CLI acceptance check failed: {exc!r}")
        cli_probs = [str(exc)]
        cli = []
    return {"ok": not problems, "cli": cli, "problems": problems}


def verify_eval_config_for_phase(workspace: Path, cfg: dict) -> dict:
    problems: list[str] = []
    try:
        manifest, sha = eval_mod.validate_manifest_for_eval(workspace)
        if sha != schema.EXPECTED_EVAL_MANIFEST_SHA256:
            problems.append("eval manifest sha mismatch")
        probs, info = schema.validate_eval_slice_files(workspace, manifest)
        problems.extend(probs)
        tok = workspace / "data" / "chat_en_bpe8k.json"
        if not tok.is_file():
            problems.append("tokenizer missing")
        return {"ok": not problems, "eval_manifest_sha256": sha,
                "slices_verified": len(info), "slice_info": info,
                "problems": problems}
    except Exception as exc:  # noqa: BLE001
        problems.append(str(exc))
        return {"ok": False, "problems": problems}


def preflight_cpu(workspace: Path, phase_keys: list[str],
                  require_pins: bool = False) -> dict:
    """CPU-only preflight; never downloads corpus or requires GPU."""
    report: dict = {
        "schema": "atomzero.scale_protocol.preflight.v1",
        "ok": True,
        "cpu_only": True,
        "workspace": str(workspace),
        "phase_keys": list(phase_keys),
        "pins": {},
        "seed_scan": {},
        "model_audit": {},
        "eval": {},
        "cli": {},
        "cpu_smoke": {},
        "corpus": {},
        "resume_checkpoint": {},
        "errors": [],
        "warnings": [],
        "pod_launched": False,
    }
    errors = report["errors"]
    try:
        configs = load_configs_for_phase(workspace, phase_keys)
        report["umbrella_present"] = (workspace / "research" / schema.UMBRELLA_CONFIG_FILE).is_file()
        if report["umbrella_present"]:
            up = workspace / "research" / schema.UMBRELLA_CONFIG_FILE
            umb, raw = schema.load_config_file(up)
            probs = schema.validate_umbrella(umb, raw=raw)
            if probs:
                errors.extend(f"umbrella: {p}" for p in probs)
        pins_rep = verify_workspace_pins(workspace, require_pins=require_pins)
        report["pins"] = {k: v for k, v in pins_rep.items() if k != "problems"}
        if not pins_rep["pins_present"]:
            report["warnings"].append(
                "pins.json not present (worktree preflight); frozen hashes verified directly")
        for p in pins_rep["problems"]:
            errors.append(f"pins: {p}")
        eval_rep = verify_eval_config_for_phase(workspace, configs[phase_keys[0]])
        report["eval"] = {k: v for k, v in eval_rep.items() if k != "problems"}
        report["eval"]["failed_problems"] = eval_rep["problems"]
        for p in eval_rep["problems"]:
            errors.append(f"eval: {p}")
        # seed scan fail-closed (once per phase config)
        report["seed_scan"] = {}
        for pk, cfg in configs.items():
            ss = verify_seed_scan(workspace, cfg)
            report["seed_scan"][pk] = {k: v for k, v in ss.items() if k != "problems"}
            if ss["problems"]:
                errors.extend(f"{pk} seed_scan: {p}" for p in ss["problems"])
        for pk, cfg in configs.items():
            variant = schema.EXPECTED_PHASE_VARIANT[pk]
            if variant in report["model_audit"]:
                audit = report["model_audit"][variant]
            else:
                audit = cpu_model_audit(cfg)
                report["model_audit"][variant] = audit
            report["model_audit"][pk] = audit
            if not audit["ok"]:
                errors.extend(f"{pk} model_audit: {p}" for p in audit["problems"])
            cli = check_cli_acceptance(workspace, cfg)
            report["cli"][pk] = cli
            if not cli["ok"]:
                errors.extend(f"{pk} cli: {p}" for p in cli["problems"])
        report["cpu_smoke"] = cpu_tiny_smoke()
        if not report["cpu_smoke"].get("ok"):
            errors.extend(f"cpu_smoke: {p}" for p in report["cpu_smoke"].get("problems", []))
        # S4 resume handoff: a preplaced S2 checkpoint+meta pair is validated
        # fail-closed here.  A missing pair is allowed in CPU/S0 preflight
        # (marked required at pod launch); the pod runner validates/stages it
        # before corpus download and fails closed if still absent/invalid.
        for pk, cfg in configs.items():
            if not pk.startswith("s4_"):
                continue
            rep = _inspect_preplaced_resume_checkpoint(cfg, workspace)
            report["resume_checkpoint"][pk] = rep
            if rep.get("present") and not rep.get("ok"):
                errors.extend(f"{pk} resume_checkpoint: {p}" for p in rep["problems"])
            elif not rep.get("present"):
                report["warnings"].append(
                    f"{pk}: S2 step-19317 resume checkpoint not preplaced in "
                    "checkpoints/resume/; required (with checkpoint_meta.json) at pod "
                    "launch or via private HF_TOKEN")
        corpus = workspace / schema.EXPECTED_CORPUS_RELPATH
        local_present = corpus.is_file()
        report["corpus"] = {
            "url": schema.CORPUS_URL,
            "expected_bytes": schema.EXPECTED_CORPUS_BYTES,
            "expected_tokens": schema.EXPECTED_CORPUS_TOKENS,
            "expected_sha256": schema.EXPECTED_CORPUS_SHA256,
            "local_path": str(corpus),
            "local_present": local_present,
            "local_size": corpus.stat().st_size if local_present else None,
            "local_verified": False,
            "remote_check_required": True,
            "remote_check_scope": (
                "at pod launch before training: exact size 12,000,007,500 B, "
                "streaming SHA-256 76503c41...b7b0e, chunked uint16 token-id "
                "range [0,8192); S0 local preflight does not download 12GB"),
        }
        if local_present:
            # Never hash 12GB in preflight-only; mark as requiring pod verify.
            report["corpus"]["local_verified"] = False
            report["warnings"].append(
                "local corpus file present but not hashed in CPU preflight; "
                "pod launch performs fail-closed size/SHA/token-range verification")
    except Exception as exc:  # noqa: BLE001
        errors.append(f"preflight exception: {exc!r}")
    report["ok"] = not errors
    return report


# ---------------------------------------------------------------------------
# Pod-side corpus verification / download
# ---------------------------------------------------------------------------
def verify_corpus_file(path: Path, logfile: Path | None = None) -> dict:
    """Fail-closed size + streaming SHA-256 + uint16 token-id range check."""
    import numpy as np
    if not path.is_file():
        raise RuntimeError(f"corpus missing: {path}")
    size = path.stat().st_size
    if size != schema.EXPECTED_CORPUS_BYTES:
        raise RuntimeError(
            f"corpus size {size} != {schema.EXPECTED_CORPUS_BYTES}")
    if size % 2 != 0:
        raise RuntimeError("corpus byte size not even (uint16)")
    h = hashlib.sha256()
    t0 = time.time()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(8 << 20), b""):
            h.update(block)
    sha = h.hexdigest()
    if sha != schema.EXPECTED_CORPUS_SHA256:
        raise RuntimeError(
            f"corpus sha256 {sha} != {schema.EXPECTED_CORPUS_SHA256}")
    data = np.memmap(path, dtype="<u2", mode="r")
    if int(len(data)) != schema.EXPECTED_CORPUS_TOKENS:
        raise RuntimeError(
            f"corpus tokens {len(data)} != {schema.EXPECTED_CORPUS_TOKENS}")
    min_id, max_id = 65535, 0
    chunk = 16_000_000
    for start in range(0, len(data), chunk):
        block = np.asarray(data[start:start + chunk])
        if block.size == 0:
            continue
        bmin = int(block.min())
        bmax = int(block.max())
        if bmin < min_id:
            min_id = bmin
        if bmax > max_id:
            max_id = bmax
    if min_id < 0 or max_id >= schema.EXPECTED_VOCAB:
        raise RuntimeError(
            f"corpus token id range [{min_id},{max_id}] outside [0,8192)")
    _append_log(logfile, f"corpus verified size={size} sha256={sha} "
                         f"tokens={len(data)} min_id={min_id} max_id={max_id} "
                         f"elapsed_s={time.time()-t0:.1f}")
    return {"size": size, "sha256": sha, "tokens": int(len(data)),
            "min_id": min_id, "max_id": max_id,
            "elapsed_s": round(time.time() - t0, 2)}


def download_and_verify_corpus(workspace: Path, logfile: Path | None = None,
                               status_cb=None) -> dict:
    """Download corpus-v6 on pod (never in S0), verify fail-closed."""
    dest = workspace / schema.EXPECTED_CORPUS_RELPATH
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.is_file():
        try:
            return verify_corpus_file(dest, logfile)
        except Exception as exc:  # noqa: BLE001
            _append_log(logfile, f"existing corpus failed verify ({exc}); redownloading")
            dest.unlink()
    import urllib.request
    part = dest.with_suffix(".bin.part")
    for attempt in range(1, 5):
        try:
            have = part.stat().st_size if part.is_file() else 0
            headers = {"User-Agent": "atomzero-scale-protocol/1.0"}
            if have > 0:
                headers["Range"] = f"bytes={have}-"
            req = urllib.request.Request(schema.CORPUS_URL, headers=headers)
            if status_cb:
                status_cb("downloading", {"download_bytes": have})
            _append_log(logfile, f"corpus download attempt={attempt} have={have}")
            with urllib.request.urlopen(req, timeout=120) as resp:
                mode = "ab" if (have > 0 and getattr(resp, "status", 200) == 206) else "wb"
                if mode == "wb":
                    have = 0
                with part.open(mode) as fh:
                    last_log = time.time()
                    while True:
                        block = resp.read(8 << 20)
                        if not block:
                            break
                        fh.write(block)
                        have += len(block)
                        if time.time() - last_log > 15:
                            if status_cb:
                                status_cb("downloading", {"download_bytes": have})
                            _append_log(logfile, f"corpus download bytes={have}")
                            last_log = time.time()
            if part.stat().st_size != schema.EXPECTED_CORPUS_BYTES:
                raise RuntimeError(
                    f"partial download size {part.stat().st_size} != "
                    f"{schema.EXPECTED_CORPUS_BYTES}")
            os.replace(part, dest)
            return verify_corpus_file(dest, logfile)
        except Exception as exc:  # noqa: BLE001
            _append_log(logfile, f"corpus download attempt={attempt} failed: {exc!r}")
            if attempt == 4:
                raise
            time.sleep(5 * attempt)
    raise RuntimeError("corpus download exhausted retries")


# ---------------------------------------------------------------------------
# Health monitoring / trainer subprocess
# ---------------------------------------------------------------------------
def _sample_gpu_memory_mib() -> float | None:
    try:
        res = subprocess.run(
            ["nvidia-smi", "--query-gpu=memory.used",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=5)
        if res.returncode != 0:
            return None
        vals = [float(x.strip()) for x in res.stdout.splitlines() if x.strip()]
        return max(vals) if vals else None
    except Exception:  # noqa: BLE001
        return None


def _read_train_rows(log_path: Path) -> list[dict]:
    rows = []
    if not log_path.is_file():
        return rows
    try:
        text = log_path.read_text(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        return rows
    for line in text.splitlines()[-500:]:
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except Exception:  # noqa: BLE001
            continue
        if isinstance(obj, dict):
            rows.append(obj)
    return rows


def check_health_rows(rows: list[dict], cfg: dict) -> tuple[str | None, dict]:
    """Apply frozen non-finite / loss-divergence / tok-s collapse rules."""
    min_tok_s = 40000.0
    is_s1 = cfg["phase_key"].startswith("s1_")
    losses = []
    best = None
    bad_loss_streak = 0
    bad_tok_streak = 0
    tok_hist = []
    last = {}
    for row in rows:
        step = row.get("step", 0)
        loss = row.get("loss")
        tok_s = row.get("tok_s")
        if loss is not None:
            if not schema.is_finite_number(loss):
                return "non_finite_train_loss", {"step": step, "loss": loss}
            loss = float(loss)
            if loss > 30.0:
                return "loss_divergence_abs", {"step": step, "loss": loss}
            if best is not None and step > 50 and loss > max(2.0 * best, best + 5.0):
                bad_loss_streak += 1
                if bad_loss_streak >= 3:
                    return "loss_divergence", {"step": step, "loss": loss,
                                               "best_loss": best}
            else:
                bad_loss_streak = 0
            best = loss if best is None else min(best, loss)
            losses.append(loss)
        if row.get("val_loss") is not None:
            if not schema.is_finite_number(row.get("val_loss")):
                return "non_finite_val_loss", {"step": step}
            if float(row["val_loss"]) > 30.0:
                return "loss_divergence_val", {"step": step, "val_loss": row["val_loss"]}
        if tok_s is not None:
            if not schema.is_finite_number(tok_s):
                return "non_finite_tok_s", {"step": step, "tok_s": tok_s}
            tok_s = float(tok_s)
            tok_hist.append(tok_s)
            if is_s1 and step > 10 and tok_s < min_tok_s:
                bad_tok_streak += 1
                if bad_tok_streak >= 2:
                    return "tok_s_below_40000", {"step": step, "tok_s": tok_s}
            else:
                bad_tok_streak = 0
            if (not is_s1) and step > 20 and len(tok_hist) >= 5:
                mean5 = sum(tok_hist[-5:]) / 5.0
                if mean5 < min_tok_s:
                    return "tok_s_collapse_5_interval_mean", {
                        "step": step, "mean_tok_s": mean5}
        last = {"step": step, "loss": loss, "tok_s": tok_s}
    return None, {"last": last, "best_loss": best}


def run_training_attempt(cfg: dict, workspace: Path, out_dir: Path,
                         artifacts_dir: Path, batch_path: dict,
                         logfile: Path | None, status_cb=None,
                         allow_fallback_trigger: bool = False,
                         resume_stage_cb=None) -> dict:
    """Run one trainer attempt; detect OOM/memory trigger/abort; no retry here.

    Returns dict with returncode, trigger, abort, peak_gpu_mib, last_rows.
    """
    pk = cfg["phase_key"]
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)
    if resume_stage_cb is not None and batch_path.get("_attempt", 0) > 0:
        resume_stage_cb()
    batch = int(batch_path["batch"])
    grad_accum = int(batch_path["grad_accum"])
    cli = schema.build_trainer_cli(
        cfg, corpus_path=str(workspace / schema.EXPECTED_CORPUS_RELPATH),
        out_dir=str(out_dir), batch=batch, grad_accum=grad_accum)
    sampler_report = artifacts_dir / f"sampler_{batch_path['name']}.json"
    wrapper_cmd = [
        sys.executable, str(workspace / "research" / "scale_protocol_train.py"),
        "--workspace", str(workspace),
        "--eval-manifest", f"research/{schema.EVAL_MANIFEST_FILE}",
        "--expected-eval-manifest-sha256", schema.EXPECTED_EVAL_MANIFEST_SHA256,
        "--sampler-report", str(sampler_report),
        "--",
    ] + cli
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join(
        [str(workspace), str(workspace / "src"), env.get("PYTHONPATH", "")])
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    console = artifacts_dir / f"train_{batch_path['name']}.out"
    log_path = out_dir / "train_log.jsonl"
    _append_log(logfile, f"trainer start pk={pk} batch_path={batch_path['name']} "
                         f"batch={batch} grad_accum={grad_accum} cmd={' '.join(wrapper_cmd)}")
    trigger = cfg["batch_paths"]["fallback_trigger"]
    mem_threshold = float(trigger["peak_gpu_memory_mib_threshold"])
    mem_samples_needed = int(trigger["consecutive_memory_samples"])
    eval_window_steps = int(trigger["evaluate_window_steps"])
    t0 = time.time()
    peak_gpu = None
    trigger_reason = None
    abort_reason = None
    with console.open("w", encoding="utf-8", newline="\n") as cf:
        proc = subprocess.Popen(
            wrapper_cmd, cwd=str(workspace), env=env,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
            encoding="utf-8", errors="replace", bufsize=1)

        def _reader():
            try:
                for line in proc.stdout:  # type: ignore[union-attr]
                    cf.write(line)
                    cf.flush()
            except Exception:  # noqa: BLE001
                pass

        th = threading.Thread(target=_reader, daemon=True)
        th.start()
        consecutive_hi = 0
        last_status = 0.0
        while proc.poll() is None:
            time.sleep(1.0)
            mem = _sample_gpu_memory_mib()
            if mem is not None:
                peak_gpu = mem if peak_gpu is None else max(peak_gpu, mem)
            rows = _read_train_rows(log_path)
            last_step = int(rows[-1].get("step", 0)) if rows else 0
            abort, detail = check_health_rows(rows, cfg)
            if abort:
                abort_reason = abort
                _append_log(logfile, f"ABORT {abort} detail={detail}; terminating trainer")
                try:
                    proc.terminate()
                    proc.wait(timeout=15)
                except Exception:  # noqa: BLE001
                    proc.kill()
                break
            if allow_fallback_trigger and mem is not None:
                in_window = (last_step <= eval_window_steps)
                if in_window and mem >= mem_threshold:
                    consecutive_hi += 1
                else:
                    consecutive_hi = 0
                if consecutive_hi >= mem_samples_needed and in_window:
                    trigger_reason = "peak_gpu_memory_mib_threshold"
                    _append_log(
                        logfile,
                        f"FALLBACK_TRIGGER {trigger_reason} mem={mem} "
                        f"threshold={mem_threshold} last_step={last_step}")
                    try:
                        proc.terminate()
                        proc.wait(timeout=15)
                    except Exception:  # noqa: BLE001
                        proc.kill()
                    break
            elapsed = time.time() - t0
            if elapsed > float(cfg["budget"]["ttl_hours"]) * 3600.0:
                abort_reason = "ttl_exceeded_runner"
                _append_log(logfile, f"ABORT {abort_reason}; terminating trainer")
                try:
                    proc.terminate()
                    proc.wait(timeout=15)
                except Exception:  # noqa: BLE001
                    proc.kill()
                break
            if status_cb and time.time() - last_status >= 5.0:
                rows2 = _read_train_rows(log_path)
                last = rows2[-1] if rows2 else {}
                status_cb("training", {
                    "current_batch_path": batch_path["name"],
                    "step": last.get("step", 0),
                    "total_steps": cfg["recipe"]["total_steps"],
                    "loss": last.get("loss"),
                    "tok_s": last.get("tok_s"),
                    "peak_gpu_mib": peak_gpu,
                    "elapsed_s": round(elapsed, 1),
                })
                last_status = time.time()
        try:
            proc.wait(timeout=30)
        except Exception:  # noqa: BLE001
            proc.kill()
        th.join(timeout=5)
    rc = proc.returncode
    output = console.read_text(encoding="utf-8", errors="replace")
    low = output.lower()
    if rc != 0 and rc is not None and ("out of memory" in low or "cuda oom" in low):
        if allow_fallback_trigger and trigger_reason is None:
            trigger_reason = "cuda_oom"
    if rc != 0 and trigger_reason is None and abort_reason is None:
        if "non_finite" in low or "abort" in low and "non_finite" in low:
            abort_reason = "non_finite_trainer_abort"
        elif "out of memory" in low:
            abort_reason = "unrecoverable_oom"
    _append_log(
        logfile,
        f"trainer exit rc={rc} batch_path={batch_path['name']} "
        f"trigger={trigger_reason} abort={abort_reason} peak_gpu_mib={peak_gpu} "
        f"elapsed_s={round(time.time()-t0,1)}")
    rows = _read_train_rows(log_path)
    last = rows[-1] if rows else {}
    return {
        "returncode": rc,
        "batch_path": batch_path["name"],
        "trigger": trigger_reason,
        "abort": abort_reason,
        "peak_gpu_mib": peak_gpu,
        "elapsed_s": round(time.time() - t0, 2),
        "last_log_row": last,
        "train_rows": len(rows),
        "sampler_report": str(sampler_report) if sampler_report.is_file() else None,
        "console_log": str(console),
    }


def evaluate_final_checkpoint(cfg: dict, workspace: Path, out_dir: Path,
                              artifacts_dir: Path, phase_key: str,
                              logfile: Path | None = None) -> dict:
    pk = phase_key
    cfg_path = workspace / "research" / schema.EXPECTED_CONFIG_FILE[pk]
    eval_out = artifacts_dir / "eval.json"
    cmd = [
        sys.executable, str(workspace / "research" / "scale_protocol_eval.py"),
        "--workspace", str(workspace),
        "--checkpoint", str(out_dir / "model.pt"),
        "--tokenizer", "data/chat_en_bpe8k.json",
        "--config", str(cfg_path),
        "--phase-key", pk,
        "--device", "cuda",
        "--out", str(eval_out),
    ]
    if cfg["eval"]["mode"] == "dev_tail64_only_non_gate":
        cmd += ["--mode", "dev_tail64_only_non_gate",
                "--corpus", "data/corpus_v6_tokens.bin"]
    else:
        cmd += ["--mode", "frozen_scale_slices"]
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join(
        [str(workspace), str(workspace / "src"), env.get("PYTHONPATH", "")])
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    _append_log(logfile, f"eval start pk={pk} cmd={' '.join(cmd)}")
    res = subprocess.run(cmd, cwd=str(workspace), env=env, capture_output=True,
                         text=True, encoding="utf-8", errors="replace",
                         timeout=3600)
    (artifacts_dir / "eval.out").write_text(
        (res.stdout or "") + "\n" + (res.stderr or ""), encoding="utf-8")
    if res.returncode != 0 or not eval_out.is_file():
        raise RuntimeError(
            f"eval failed rc={res.returncode}: {(res.stderr or res.stdout)[-500:]}")
    obj = schema.strict_json_loads(eval_out.read_bytes(), "eval.json")
    probs = schema.validate_eval_result(obj, cfg)
    if probs:
        raise RuntimeError("eval result validation failed: " + "; ".join(probs))
    _append_log(logfile, f"eval ok pk={pk}")
    return obj


def _load_checkpoint_meta_file(path: Path) -> dict:
    if not path.is_file():
        raise RuntimeError(
            f"S2 checkpoint_meta.json missing at {path} (checkpoint identity/sha "
            "binding required; no unbound resume allowed)")
    try:
        obj = schema.strict_json_loads(path.read_bytes(), "checkpoint_meta")
    except Exception as exc:  # noqa: BLE001
        raise RuntimeError(f"cannot parse S2 checkpoint_meta.json {path}: {exc!r}") from exc
    if not isinstance(obj, dict):
        raise RuntimeError(f"S2 checkpoint_meta.json {path} must be a JSON object")
    return obj


def _copy_file_verified(src: Path, dst: Path, expected_sha: str,
                        logfile: Path | None) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(dst.name + ".tmp")
    shutil.copyfile(src, tmp)
    got = schema.sha256_file(tmp)
    if got != expected_sha:
        tmp.unlink(missing_ok=True)
        raise RuntimeError(
            f"resume checkpoint copy sha256 {got} != expected {expected_sha}")
    os.replace(tmp, dst)
    _append_log(logfile, f"resume checkpoint copied {src} -> {dst} sha256={expected_sha}")


def _inspect_preplaced_resume_checkpoint(cfg: dict, workspace: Path) -> dict:
    """Read-only validation of preplaced S2 checkpoint + meta (preflight)."""
    pk = cfg["phase_key"]
    res = cfg.get("resume") or {}
    origin_dir = workspace / "checkpoints" / "resume"
    pt = origin_dir / "model.pt"
    meta_path = origin_dir / "checkpoint_meta.json"
    report = {
        "phase_key": pk,
        "from_phase": res.get("from_phase"),
        "expected_start_step": schema.ISO_TOKEN_STEPS,
        "expected_start_seen": schema.ISO_TOKEN_TOKENS,
        "required_at_pod_launch": True,
        "model_present": pt.is_file(),
        "meta_present": meta_path.is_file(),
        "present": pt.is_file() or meta_path.is_file(),
        "ok": None,
        "problems": [],
        "checkpoint_sha256": None,
        "checkpoint_step": None,
        "checkpoint_seen": None,
        "meta_sha256": None,
    }
    if not report["present"]:
        report["status"] = "not_preplaced_required_at_pod_launch"
        return report
    probs = report["problems"]
    if not pt.is_file():
        probs.append("checkpoints/resume/model.pt missing while checkpoint_meta.json present")
    if not meta_path.is_file():
        probs.append("checkpoints/resume/checkpoint_meta.json missing (sha binding required)")
    if probs:
        report["ok"] = False
        return report
    try:
        meta = _load_checkpoint_meta_file(meta_path)
        report["meta_sha256"] = schema.sha256_file(meta_path)
    except Exception as exc:  # noqa: BLE001
        probs.append(str(exc))
        report["ok"] = False
        return report
    info = eval_mod.checkpoint_info(pt)
    if not info.get("ok"):
        probs.append(f"S4 resume checkpoint unreadable: {info.get('error')}")
        report["ok"] = False
        return report
    report["checkpoint_sha256"] = info.get("sha256")
    report["checkpoint_step"] = info.get("step")
    report["checkpoint_seen"] = info.get("seen")
    probs.extend(schema.validate_s4_resume_checkpoint(info, cfg, meta))
    report["ok"] = not probs
    return report


def _stage_resume_checkpoint(cfg: dict, workspace: Path, out_dir: Path,
                             logfile: Path | None) -> dict:
    """Fail-closed S4 resume checkpoint handoff + metadata/sha binding.

    The resume origin must be the matched S2 126M step-19317 checkpoint with
    its ``checkpoint_meta.json`` (preplaced at ``checkpoints/resume/`` or
    downloaded together from the private HF repo).  The origin checkpoint's
    config/optimizer metadata, step/seen, state presence and file SHA-256 are
    validated against the S2 metadata before any copy/resume.  An existing
    ``out_dir/model.pt`` is accepted only when it is either the byte-identical
    origin or a continuation checkpoint previously bound by
    ``out_dir/resume_origin.json``.
    """
    pk = cfg["phase_key"]
    res = cfg.get("resume") or {}
    if pk not in schema.S4_FROM_PHASE or res.get("enabled") is not True:
        raise RuntimeError(f"{pk} is not an enabled S4 resume phase")
    out_dir.mkdir(parents=True, exist_ok=True)
    origin_dir = workspace / "checkpoints" / "resume"
    origin_pt = origin_dir / "model.pt"
    origin_meta_path = origin_dir / "checkpoint_meta.json"
    # 1) Optional private HF download (pre-registered, private only):
    #    both model.pt and sibling checkpoint_meta.json are required so the
    #    handoff is SHA/config/optimizer-bound exactly like the preplaced path.
    if not origin_pt.is_file() or not origin_meta_path.is_file():
        repo = (res.get("checkpoint_transfer") or {}).get("optional_private_hf_repo")
        rel = (res.get("checkpoint_transfer") or {}).get("private_hf_path")
        token = os.environ.get("HF_TOKEN") or os.environ.get("HUGGING_FACE_HUB_TOKEN")
        if repo and rel and token and not origin_pt.is_file():
            try:
                from huggingface_hub import hf_hub_download
                from pathlib import PurePosixPath
                meta_rel = str(PurePosixPath(rel).parent / "checkpoint_meta.json")
                origin_dir.mkdir(parents=True, exist_ok=True)
                _append_log(
                    logfile,
                    f"S4 resume HF download {repo}/{rel} + {meta_rel}")
                p_model = Path(hf_hub_download(
                    repo_id=repo, filename=rel, repo_type="model",
                    local_dir=str(origin_dir)))
                p_meta = Path(hf_hub_download(
                    repo_id=repo, filename=meta_rel, repo_type="model",
                    local_dir=str(origin_dir)))
                if p_model.resolve() != origin_pt.resolve():
                    shutil.copyfile(p_model, origin_pt)
                if p_meta.resolve() != origin_meta_path.resolve():
                    shutil.copyfile(p_meta, origin_meta_path)
                _append_log(
                    logfile,
                    f"S4 resume HF downloaded model+meta -> {origin_dir}")
            except Exception as exc:  # noqa: BLE001
                raise RuntimeError(
                    f"S4 resume HF download failed (need {repo}/{rel} and "
                    f"{meta_rel}): {exc!r}") from exc
    if not origin_pt.is_file():
        repo = (res.get("checkpoint_transfer") or {}).get("optional_private_hf_repo")
        rel = (res.get("checkpoint_transfer") or {}).get("private_hf_path")
        raise RuntimeError(
            "S4 resume checkpoint missing: place verified S2 step-19317 checkpoint "
            "at checkpoints/resume/model.pt with checkpoints/resume/checkpoint_meta.json "
            "(or provide HF_TOKEN for private repo "
            f"{repo}/{rel} plus sibling checkpoint_meta.json); S2 artifacts/checkpoint "
            "are required")
    meta = _load_checkpoint_meta_file(origin_meta_path)
    # If S2 artifacts are staged alongside, require identical checkpoint meta.
    art_meta_path = workspace / "artifacts" / res["from_phase"] / "checkpoint_meta.json"
    if art_meta_path.is_file():
        art_meta = _load_checkpoint_meta_file(art_meta_path)
        for key in ("schema", "phase_key", "step", "seen", "bytes", "sha256",
                    "params", "config", "optimizer_name", "optimizer_config",
                    "base_lr", "warmup"):
            if art_meta.get(key) != meta.get(key):
                raise RuntimeError(
                    f"preplaced S2 checkpoint_meta.{key} != archived "
                    f"artifacts/{res['from_phase']}/checkpoint_meta.json")
    # 2) Validate origin checkpoint contents + strict S2 meta/sha binding.
    info = eval_mod.checkpoint_info(origin_pt)
    if not info.get("ok"):
        raise RuntimeError(
            f"S4 resume checkpoint unreadable: {info.get('error')}")
    probs = schema.validate_s4_resume_checkpoint(info, cfg, meta)
    if probs:
        raise RuntimeError(
            "S4 resume checkpoint validation failed: " + "; ".join(probs))
    origin_sha = info["sha256"]
    meta_bytes = origin_meta_path.read_bytes()
    origin_record_path = out_dir / "resume_origin.json"
    origin_record = {
        "schema": "atomzero.scale_protocol.resume_origin.v1",
        "phase_key": pk,
        "from_phase": res["from_phase"],
        "origin_checkpoint_sha256": origin_sha,
        "origin_checkpoint_meta_sha256": schema.sha256_bytes(meta_bytes),
        "origin_step": info.get("step"),
        "origin_seen": info.get("seen"),
        "origin_meta_path": "checkpoints/resume/checkpoint_meta.json",
    }
    target = out_dir / "model.pt"
    # 3) Fresh staging: copy origin -> out_dir/model.pt and record provenance.
    if not target.is_file():
        _copy_file_verified(origin_pt, target, origin_sha, logfile)
        _atomic_write_json(origin_record_path, origin_record)
        out_info = dict(info)
        out_info.update({
            "origin_sha256": origin_sha,
            "origin_meta_sha256": origin_record["origin_checkpoint_meta_sha256"],
            "resume_source": "s2_origin",
        })
        _append_log(
            logfile,
            f"S4 resume origin validated step={info['step']} "
            f"sha256={origin_sha} from_phase={res['from_phase']} "
            f"meta_sha256={origin_record['origin_checkpoint_meta_sha256']}")
        return out_info
    # 4) Existing out_dir/model.pt: must be bound to this exact S2 origin.
    if not origin_record_path.is_file():
        raise RuntimeError(
            "existing S4 checkpoint present without resume_origin.json; "
            "refusing unbound resume (clear checkpoints/s4_* and restage)")
    try:
        prior = schema.strict_json_loads(
            origin_record_path.read_bytes(), "resume_origin")
    except Exception as exc:  # noqa: BLE001
        raise RuntimeError(f"cannot parse resume_origin.json: {exc!r}") from exc
    if not isinstance(prior, dict):
        raise RuntimeError("resume_origin.json must be an object")
    for key in ("phase_key", "from_phase", "origin_checkpoint_sha256",
                "origin_checkpoint_meta_sha256", "origin_step", "origin_seen"):
        if prior.get(key) != origin_record.get(key):
            raise RuntimeError(
                f"existing S4 resume provenance mismatch: {key} "
                f"{prior.get(key)!r} != {origin_record.get(key)!r}")
    tinfo = eval_mod.checkpoint_info(target)
    if not tinfo.get("ok"):
        raise RuntimeError(
            f"existing S4 checkpoint unreadable: {tinfo.get('error')}")
    if tinfo.get("sha256") == origin_sha:
        probs = schema.validate_s4_resume_checkpoint(tinfo, cfg, meta)
        source = "s2_origin"
    else:
        probs = schema.validate_s4_continuation_checkpoint(tinfo, cfg)
        source = "s4_intermediate"
    if probs:
        raise RuntimeError(
            "existing S4 checkpoint validation failed: " + "; ".join(probs))
    out_info = dict(tinfo)
    out_info.update({
        "origin_sha256": origin_sha,
        "origin_meta_sha256": origin_record["origin_checkpoint_meta_sha256"],
        "resume_source": source,
    })
    _append_log(
        logfile,
        f"existing S4 checkpoint validated source={source} step={tinfo.get('step')} "
        f"sha256={tinfo.get('sha256')} origin_sha256={origin_sha}")
    return out_info


def _try_upload_checkpoint(cfg: dict, checkpoint: Path, meta: dict,
                           logfile: Path | None,
                           meta_path: Path | None = None) -> dict:
    cp = cfg.get("checkpoint_preserve") or {}
    repo = cp.get("optional_private_hf_repo")
    rel = cp.get("private_hf_path")
    token = os.environ.get("HF_TOKEN") or os.environ.get("HUGGING_FACE_HUB_TOKEN")
    if not token or not repo or not rel:
        return {"attempted": False,
                "reason": "HF_TOKEN absent or repo/path not configured (optional)"}
    try:
        from huggingface_hub import HfApi
        from pathlib import PurePosixPath
        api = HfApi(token=token)
        api.create_repo(repo_id=repo, repo_type="model", private=True, exist_ok=True)
        info = api.upload_file(
            path_or_fileobj=str(checkpoint), path_in_repo=rel, repo_id=repo,
            repo_type="model",
            commit_message=f"scale protocol checkpoint {cfg['phase_key']} step {meta.get('step')}")
        result = {"attempted": True, "ok": True, "repo": repo, "path": rel,
                  "private": True, "sha256": meta.get("sha256"),
                  "revision": getattr(info, "oid", None) or str(info)}
        # Upload the matching checkpoint_meta.json sibling so a later S4 pod
        # can SHA/config/optimizer-bind a private-HF resume download.
        if meta_path is not None and meta_path.is_file():
            meta_rel = str(PurePosixPath(rel).parent / "checkpoint_meta.json")
            if meta_rel.startswith("./"):
                meta_rel = meta_rel[2:]
            meta_info = api.upload_file(
                path_or_fileobj=str(meta_path), path_in_repo=meta_rel,
                repo_id=repo, repo_type="model",
                commit_message=f"scale protocol checkpoint meta {cfg['phase_key']} step {meta.get('step')}")
            result["meta_path"] = meta_rel
            result["meta_sha256"] = schema.sha256_file(meta_path)
            result["meta_revision"] = getattr(meta_info, "oid", None) or str(meta_info)
        else:
            result["meta_path"] = None
            result["meta_upload_skipped"] = "checkpoint_meta.json local path missing"
        _append_log(
            logfile,
            f"checkpoint uploaded private HF {repo}/{rel} sha256={meta.get('sha256')} "
            f"meta={result.get('meta_path')} rev={info}")
        return result
    except Exception as exc:  # noqa: BLE001
        _append_log(logfile, f"checkpoint HF upload optional failed: {exc!r}")
        return {"attempted": True, "ok": False, "repo": repo, "path": rel,
                "error": f"{type(exc).__name__}: {exc}"}


def run_single_phase(cfg: dict, workspace: Path, status_path: Path,
                     artifacts_root: Path, logfile: Path | None,
                     status_cb) -> dict:
    """Run one frozen phase config end-to-end on a pod."""
    pk = cfg["phase_key"]
    artifacts_dir = artifacts_root / pk
    out_dir = workspace / "checkpoints" / pk
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    resuming = bool(cfg["recipe"].get("resume"))
    resume_info = None
    resume_stage_cb = None
    if resuming:
        # Stage/validate once before attempt 0; re-stage from the verified S2
        # origin if primary fallback retries (always bound to step 19317).
        resume_info = _stage_resume_checkpoint(cfg, workspace, out_dir, logfile)

        def _restage():
            if out_dir.exists():
                shutil.rmtree(out_dir)
            _stage_resume_checkpoint(cfg, workspace, out_dir, logfile)
        resume_stage_cb = _restage
    else:
        # fresh run: if a previous complete valid checkpoint exists, reuse? no:
        # fail-closed restart is explicit via clean workspace; remove stale only
        # when primary attempt starts fresh.
        pass

    primary = dict(cfg["batch_paths"]["primary"])
    fallback = dict(cfg["batch_paths"]["fallback"])
    paths = cfg["batch_paths"]
    attempts = []
    # If resuming with pre-staged out/model.pt, attempt 0 uses it; else fresh.
    attempt_plan = [("primary", primary)]
    if pk == "s1_lr002" or True:
        attempt_plan = [("primary", primary), ("fallback", fallback)]
    batch_used = None
    trigger_used = None
    attempt_report = None
    for attempt_idx, (kind, bpath) in enumerate(attempt_plan):
        # For fresh runs remove partial checkpoint dir before each fresh attempt
        if attempt_idx > 0:
            if out_dir.exists():
                shutil.rmtree(out_dir)
            # resume_stage_cb() is invoked by run_training_attempt for
            # attempt_idx > 0 before launching the fallback trainer.
        bp = dict(bpath)
        bp["_attempt"] = attempt_idx
        status_cb("training", {"state": "training", "current_batch_path": bp["name"],
                               "batch_path_kind": kind, "attempt": attempt_idx,
                               "resume_start_step": resume_info.get("step") if resume_info else None})
        r = run_training_attempt(
            cfg, workspace, out_dir, artifacts_dir, bp,
            logfile, status_cb=status_cb,
            allow_fallback_trigger=(attempt_idx == 0),
            resume_stage_cb=resume_stage_cb if resuming else None)
        r["kind"] = kind
        attempts.append(r)
        attempt_report = r
        if attempt_idx == 0 and r["trigger"] in (
                "peak_gpu_memory_mib_threshold", "cuda_oom"):
            trigger_used = {"trigger": r["trigger"], "peak_gpu_mib": r["peak_gpu_mib"],
                            "step_window": paths["fallback_trigger"]["evaluate_window_steps"]}
            _append_log(logfile, f"primary attempt triggered fallback ({r['trigger']}); "
                                 f"restarting same run from scratch with {fallback['name']}")
            # remove primary checkpoint/log artifacts (keep console + report)
            (artifacts_dir / "primary_trigger.json").write_text(
                json.dumps({"trigger": trigger_used, "primary": r}, indent=2,
                           sort_keys=True) + "\n", encoding="utf-8")
            continue
        if r["abort"]:
            raise RuntimeError(f"training abort: {r['abort']}")
        if r["returncode"] != 0:
            raise RuntimeError(
                f"trainer failed rc={r['returncode']} batch_path={bp['name']} "
                f"trigger={r['trigger']}")
        # success
        batch_used = bp["name"]
        break

    if batch_used is None:
        raise RuntimeError("no successful training attempt")

    # Validate final checkpoint metadata (and S4 step/tokens)
    model_pt = out_dir / "model.pt"
    info = eval_mod.checkpoint_info(model_pt)
    probs = schema.validate_checkpoint_metadata(info, cfg)
    if info.get("step") != int(cfg["recipe"]["steps"]):
        probs.append(f"final checkpoint step {info.get('step')} != {cfg['recipe']['steps']}")
    if info.get("seen") != int(EXPECTED_TOKENS_FOR(cfg)):
        probs.append(f"final checkpoint seen {info.get('seen')} != {EXPECTED_TOKENS_FOR(cfg)}")
    if probs:
        raise RuntimeError("final checkpoint validation failed: " + "; ".join(probs))
    sampler_report_path = artifacts_dir / f"sampler_{batch_used}.json"
    if not sampler_report_path.is_file():
        raise RuntimeError(f"sampler report missing: {sampler_report_path}")
    sampler_report = schema.strict_json_loads(
        sampler_report_path.read_bytes(), "sampler_report")
    want_sampler = {
        "total_chunks": schema.TOTAL_CHUNKS, "val_chunks": schema.VAL_CHUNKS,
        "base_train_chunks": schema.BASE_TRAIN_CHUNKS,
        "excluded_chunks": schema.EXCLUDED_CHUNKS,
        "train_chunks": schema.TRAIN_CHUNKS_AFTER_EXCLUSION,
        "per_range_chunks": schema.PER_RANGE_CHUNKS,
        "trailing_remainder_tokens": schema.TRAILING_REMAINDER_TOKENS,
        "eval_manifest_sha256": schema.EXPECTED_EVAL_MANIFEST_SHA256,
        "exclusion_applied": True,
    }
    for k, v in want_sampler.items():
        if sampler_report.get(k) != v:
            probs.append(f"sampler report {k}={sampler_report.get(k)!r} != {v!r}")
    if probs:
        raise RuntimeError("sampler report validation failed: " + "; ".join(probs))

    # eval
    status_cb("evaluating", {"state": "evaluating"})
    eval_obj = evaluate_final_checkpoint(cfg, workspace, out_dir, artifacts_dir,
                                         pk, logfile)
    # Save checkpoint meta + copy train_log/sampler into artifacts
    ckpt_meta = {
        "schema": "atomzero.scale_protocol.checkpoint_meta.v1",
        "phase_key": pk,
        "checkpoint_path": str(model_pt),
        "bytes": model_pt.stat().st_size,
        "sha256": schema.sha256_file(model_pt),
        "step": info.get("step"),
        "seen": info.get("seen"),
        "params": schema.MODEL_SPECS[schema.EXPECTED_PHASE_VARIANT[pk]]["expected_params"],
        "config": info.get("config"),
        "optimizer_name": info.get("optimizer_name"),
        "optimizer_config": info.get("optimizer_config"),
        "base_lr": info.get("base_lr"),
        "warmup": info.get("warmup"),
        "resume_from_phase": cfg["resume"]["from_phase"] if resuming else None,
        "resume_start_step": (resume_info or {}).get("step") if resuming else None,
        "resume_start_sha256": (resume_info or {}).get("sha256") if resuming else None,
        "resume_origin_sha256": (resume_info or {}).get("origin_sha256") if resuming else None,
        "resume_origin_meta_sha256": (resume_info or {}).get("origin_meta_sha256") if resuming else None,
        "resume_source": (resume_info or {}).get("resume_source") if resuming else None,
        "batch_path_used": batch_used,
        "fallback_trigger": trigger_used,
    }
    _atomic_write_json(artifacts_dir / "checkpoint_meta.json", ckpt_meta)
    for src_name, dst_name in (("train_log.jsonl", "train_log.jsonl"),):
        src = out_dir / src_name
        if src.is_file():
            shutil.copyfile(src, artifacts_dir / dst_name)

    upload_rep = _try_upload_checkpoint(
        cfg, model_pt, ckpt_meta, logfile,
        meta_path=artifacts_dir / "checkpoint_meta.json")
    if resuming:
        resume_validation = {
            "enabled": True,
            "from_phase": cfg["resume"]["from_phase"],
            "start_step": schema.ISO_TOKEN_STEPS,
            "start_seen": schema.ISO_TOKEN_TOKENS,
            "start_sha256": resume_info.get("origin_sha256"),
            "origin_meta_sha256": resume_info.get("origin_meta_sha256"),
            "resume_source": resume_info.get("resume_source"),
            "resumed_from_step": (resume_info or {}).get("step"),
            "resumed_from_sha256": (resume_info or {}).get("sha256"),
            "resume_source_path": "checkpoints/resume/model.pt",
            "final_step": info.get("step"),
            "final_seen": info.get("seen"),
            "final_sha256": info.get("sha256"),
        }
    else:
        resume_validation = {"enabled": False}
    run_result = {
        "schema": RUN_SCHEMA,
        "harness": schema.EXPECTED_HARNESS,
        "phase_key": pk,
        "name": cfg["name"],
        "status": "VALID",
        "seed": cfg["seed"],
        "model_variant": schema.EXPECTED_PHASE_VARIANT[pk],
        "expected_params": schema.MODEL_SPECS[schema.EXPECTED_PHASE_VARIANT[pk]]["expected_params"],
        "params": schema.MODEL_SPECS[schema.EXPECTED_PHASE_VARIANT[pk]]["expected_params"],
        "model_config": info.get("config"),
        "muon_lr": schema.EXPECTED_PHASE_MUON_LR[pk],
        "steps_completed": info.get("step"),
        "tokens_seen": info.get("seen"),
        "checkpoint_every_steps": schema.CHECKPOINT_EVERY_STEPS,
        "corpus_sha256": schema.EXPECTED_CORPUS_SHA256,
        "eval_manifest_sha256": schema.EXPECTED_EVAL_MANIFEST_SHA256,
        "eval_manifest_file": f"research/{schema.EVAL_MANIFEST_FILE}",
        "source_manifest_sha256": schema.EXPECTED_SOURCE_MANIFEST_SHA256,
        "config_sha256": schema.EXPECTED_CONFIG_RAW_SHA256[pk],
        "checkpoint": {
            "path": str(model_pt),
            "bytes": ckpt_meta["bytes"],
            "sha256": ckpt_meta["sha256"],
            "step": info.get("step"),
            "seen": info.get("seen"),
            "optimizer_name": info.get("optimizer_name"),
            "optimizer_config": info.get("optimizer_config"),
            "base_lr": info.get("base_lr"),
            "warmup": info.get("warmup"),
            "config": info.get("config"),
        },
        "checkpoint_meta": ckpt_meta,
        "finite": True,
        "batch_path_used": batch_used,
        "batch_path_kind": attempt_report["kind"],
        "fallback_trigger": trigger_used,
        "attempts": attempts,
        "peak_gpu_mib": max([a.get("peak_gpu_mib") or 0 for a in attempts] or [0]) or None,
        "elapsed_s": round(sum(a.get("elapsed_s", 0) for a in attempts), 2),
        "sampler": want_sampler,
        "resume_validation": resume_validation,
        "hf_checkpoint_upload": upload_rep,
        "claims": "none: screen/protocol only; no capability/ASI/release claim",
        "created_utc": now_utc(),
    }
    run_probs = schema.validate_run_result(run_result, cfg)
    if run_probs:
        raise RuntimeError("run result validation failed: " + "; ".join(run_probs))
    _atomic_write_json(artifacts_dir / "run.json", run_result)
    summary = {
        "schema": "atomzero.scale_protocol.summary.v1",
        "phase_key": pk,
        "name": cfg["name"],
        "seed": cfg["seed"],
        "status": "VALID",
        "params": run_result["params"],
        "steps": run_result["steps_completed"],
        "tokens": run_result["tokens_seen"],
        "muon_lr": run_result["muon_lr"],
        "batch_path_used": batch_used,
        "peak_gpu_mib": run_result["peak_gpu_mib"],
        "elapsed_s": run_result["elapsed_s"],
        "eval": {
            "mode": eval_obj["mode"],
            "primary_metric": eval_obj.get("primary_metric"),
            "co_primary_metric": eval_obj.get("co_primary_metric"),
            "dev_tail64": eval_obj.get("dev_tail64"),
            "all_slices": {
                n: {"loss": eval_obj["slice_results"][n]["loss"],
                    "bpb": eval_obj["slice_results"][n]["bpb"],
                    "sha256": eval_obj["slice_results"][n]["verified_sha256"]}
                for n in schema.ALL_EVAL_SLICES
            } if eval_obj.get("mode") == "frozen_scale_slices" else None,
            "eval_manifest_sha256": eval_obj.get("eval_manifest_sha256"),
        },
        "checkpoint_meta": ckpt_meta,
        "hf_checkpoint_upload": upload_rep,
        "no_tuning_on_frozen_eval": True,
        "claims": "none",
        "created_utc": now_utc(),
    }
    _atomic_write_json(artifacts_dir / "summary.json", summary)
    return {"run": run_result, "eval": eval_obj, "summary": summary,
            "checkpoint_meta": ckpt_meta}


def EXPECTED_TOKENS_FOR(cfg: dict) -> int:
    pk = cfg["phase_key"]
    return schema.EXPECTED_PHASE_TOKENS[pk]


def run_s1_group(configs: dict[str, dict], workspace: Path, status_path: Path,
                 artifacts_root: Path, logfile: Path | None,
                 status_cb) -> dict:
    """Run lr0.02 then optional lr0.01 probe sequentially on one pod."""
    artifacts_root.mkdir(parents=True, exist_ok=True)
    results = {}
    failures = {}
    order = ["s1_lr002", "s1_lr001"]
    for pk in order:
        cfg = configs[pk]
        status_cb("training", {"state": "training", "current_arm": pk,
                               "arms_completed": sorted(results.keys()),
                               "arms_failed": sorted(failures.keys())})
        if failures and pk == "s1_lr001":
            # lr002 failure blocks probe
            break
        try:
            out = run_single_phase(cfg, workspace, status_path,
                                   artifacts_root, logfile,
                                   lambda st, extra: status_cb(st, {
                                       **extra, "current_arm": pk,
                                       "arms_completed": sorted(results.keys())}))
            results[pk] = out
        except Exception as exc:  # noqa: BLE001
            failures[pk] = str(exc)
            _append_log(logfile, f"S1 arm {pk} failed: {exc!r}")
            if pk == "s1_lr002":
                break
    # deterministic decision
    lr002 = results.get("s1_lr002", {})
    lr001 = results.get("s1_lr001", {})
    lr002_valid = bool(lr002) and not schema.validate_run_result(lr002["run"], configs["s1_lr002"])
    lr002_eval_ok = bool(lr002) and not schema.validate_eval_result(lr002["eval"], configs["s1_lr002"])
    lr001_valid = bool(lr001) and not schema.validate_run_result(lr001["run"], configs["s1_lr001"])
    lr001_eval_ok = bool(lr001) and not schema.validate_eval_result(lr001["eval"], configs["s1_lr001"])
    lr002_loss = (lr002.get("eval", {}).get("dev_tail64", {}).get("loss")
                  if lr002_eval_ok else None)
    lr001_loss = (lr001.get("eval", {}).get("dev_tail64", {}).get("loss")
                  if lr001_eval_ok else None)
    decision = schema.s1_select_lr(
        lr002_valid=bool(lr002_valid and lr002_eval_ok),
        lr002_finite=schema.is_finite_number(lr002_loss),
        lr002_loss=lr002_loss,
        lr001_valid=bool(lr001_valid and lr001_eval_ok),
        lr001_finite=schema.is_finite_number(lr001_loss),
        lr001_loss=lr001_loss)
    decision.update({
        "schema": "atomzero.scale_protocol.s1_decision.v1",
        "phase": "s1",
        "seed": 20270317,
        "arms": {
            "s1_lr002": {"valid": bool(lr002), "error": failures.get("s1_lr002")},
            "s1_lr001": {"valid": bool(lr001), "error": failures.get("s1_lr001")},
        },
        "selected_s2_126m_phase_key": (
            "s2_126m" if decision.get("selected_muon_lr") == 0.02 else
            "s2_126m_lr001" if decision.get("selected_muon_lr") == 0.01 else None),
        "selected_s3_126m_phase_key": (
            "s3_126m" if decision.get("selected_muon_lr") == 0.02 else
            "s3_126m_lr001" if decision.get("selected_muon_lr") == 0.01 else None),
        "selected_s4_126m_phase_key": (
            "s4_126m" if decision.get("selected_muon_lr") == 0.02 else
            "s4_126m_lr001" if decision.get("selected_muon_lr") == 0.01 else None),
        "no_tuning_on_frozen_eval": True,
    })
    s1_dir = artifacts_root / "s1"
    s1_dir.mkdir(parents=True, exist_ok=True)
    _atomic_write_json(s1_dir / "s1_decision.json", decision)
    summary = {
        "schema": "atomzero.scale_protocol.summary.v1",
        "phase": "s1",
        "name": "scale_protocol_s1_20261229",
        "seed": 20270317,
        "status": ("VALID" if decision["status"] != "NO-DATA" else "NO-DATA"),
        "decision": decision,
        "arms": {pk: results[pk]["summary"] for pk in results},
        "failures": failures,
        "claims": "none",
        "created_utc": now_utc(),
    }
    _atomic_write_json(s1_dir / "summary.json", summary)
    return summary


def _default_status_cb(status_path: Path, base: dict):
    state = {"extra": {}}

    def cb(state_name: str, extra: dict | None = None):
        # ``state`` is authoritative and always written last.  Callers pass
        # legacy extras such as {"state": "training"}; those must never
        # override the lifecycle state (e.g. final "complete"/"failed") or
        # accumulate as stale state in later status documents.
        if extra:
            state["extra"].update(
                {k: v for k, v in extra.items() if k not in ("state", "status_cb")})
        doc = {
            "schema": STATUS_SCHEMA,
            "harness": schema.EXPECTED_HARNESS,
            **base,
            **state["extra"],
            "state": state_name,
            "updated_utc": now_utc(),
        }
        doc.pop("status_cb", None)
        _atomic_write_json(status_path, doc)

    return cb


def run_pod_phase(workspace: Path, phase_keys: list[str], status_key: str,
                  logfile: Path | None) -> int:
    configs = load_configs_for_phase(workspace, phase_keys)
    status_path = workspace / f"status_{status_key}.json"
    base = {"phase_key": status_key, "phase_keys": phase_keys,
            "name": configs[phase_keys[0]]["name"],
            "seed": configs[phase_keys[0]]["seed"],
            "pod_launched_by_runner": False}
    cb = _default_status_cb(status_path, base)
    cb("preflight", {"stage": "preflight"})
    # Full preflight fail-closed
    pre = preflight_cpu(workspace, phase_keys, require_pins=True)
    (workspace / "artifacts").mkdir(exist_ok=True)
    _atomic_write_json(workspace / "artifacts" / f"preflight_{status_key}.json", pre)
    if not pre["ok"]:
        cb("failed", {"stage": "preflight", "error": "; ".join(pre["errors"])})
        _append_log(logfile, "preflight failed: " + "; ".join(pre["errors"]))
        return 2
    # Pod-only checks: CUDA, GPU memory, disk, corpus verify/download
    try:
        import torch
        if not torch.cuda.is_available():
            raise RuntimeError("CUDA is required for pod training (CPU preflight only)")
        props = torch.cuda.get_device_properties(0)
        total_mib = props.total_memory / (1024 * 1024)
        if total_mib < 22000:
            raise RuntimeError(
                f"GPU total memory {total_mib:.0f} MiB < 22000 MiB required "
                "for pre-registered RTX 4090 24GB profile")
        min_free = max(float(cfg["budget"]["min_free_disk_gb"])
                       for cfg in configs.values())
        free_gb = shutil.disk_usage(workspace).free / (1024 ** 3)
        if free_gb < min_free:
            raise RuntimeError(
                f"free disk {free_gb:.2f} GiB < required {min_free} GiB")
        cb("preflight", {"stage": "preflight_passed", "gpu_name": props.name,
                         "gpu_total_mib": round(total_mib, 1),
                         "free_disk_gb": round(free_gb, 2),
                         "preflight_ok": True})
    except Exception as exc:  # noqa: BLE001
        cb("failed", {"stage": "pod_preflight", "error": str(exc)})
        _append_log(logfile, f"pod preflight failed: {exc}")
        return 2
    # S4 resume handoff fail-closed before the expensive corpus download:
    # require/validate the S2 step-19317 checkpoint + checkpoint_meta binding.
    for pk in phase_keys:
        if not pk.startswith("s4_"):
            continue
        try:
            resume_check = _stage_resume_checkpoint(
                configs[pk], workspace, workspace / "checkpoints" / pk, logfile)
            cb("preflight", {
                "stage": "resume_checkpoint_validated",
                "resume_from_phase": configs[pk]["resume"]["from_phase"],
                "resume_step": resume_check.get("step"),
                "resume_sha256": resume_check.get("origin_sha256"),
                "resume_meta_sha256": resume_check.get("origin_meta_sha256"),
                "resume_source": resume_check.get("resume_source"),
            })
        except Exception as exc:  # noqa: BLE001
            cb("failed", {"stage": "resume_checkpoint",
                          "error": f"S4 resume checkpoint invalid/missing: {exc}"})
            _append_log(logfile, f"S4 resume checkpoint failed: {exc}")
            return 2
    # Corpus ensure: verify existing or download; fail-closed.
    try:
        def dl_cb(state_name, extra):
            cb(state_name, {**extra, "stage": "corpus"})
        corpus_rep = download_and_verify_corpus(
            workspace, logfile, status_cb=dl_cb)
        cb("preflight", {"stage": "corpus_verified", "corpus_verified": True,
                         "corpus_sha256": corpus_rep["sha256"],
                         "corpus_bytes": corpus_rep["size"],
                         "corpus_tokens": corpus_rep["tokens"],
                         "corpus_token_min_id": corpus_rep["min_id"],
                         "corpus_token_max_id": corpus_rep["max_id"]})
    except Exception as exc:  # noqa: BLE001
        cb("failed", {"stage": "corpus", "error": str(exc)})
        _append_log(logfile, f"corpus ensure failed: {exc}")
        return 2
    artifacts_root = workspace / "artifacts"
    try:
        if status_key == "s1":
            summary = run_s1_group(configs, workspace, status_path,
                                   artifacts_root, logfile, cb)
            if summary["status"] != "VALID":
                cb("failed", {"stage": "s1", "error": "S1 NO-DATA",
                              "summary_path": "artifacts/s1/summary.json"})
                return 2
            cb("complete", {"stage": "complete",
                            "summary_path": "artifacts/s1/summary.json",
                            "decision": summary["decision"],
                            "completed_runs": 2 if len(summary["arms"]) == 2 else 1})
            return 0
        pk = phase_keys[0]
        cfg = configs[pk]
        out = run_single_phase(cfg, workspace, status_path, artifacts_root,
                               logfile, cb)
        cb("complete", {"stage": "complete",
                        "summary_path": f"artifacts/{pk}/summary.json",
                        "run_path": f"artifacts/{pk}/run.json",
                        "eval_path": f"artifacts/{pk}/eval.json",
                        "checkpoint_meta_path": f"artifacts/{pk}/checkpoint_meta.json",
                        "completed_runs": 1,
                        "primary_metric": out["summary"]["eval"]["primary_metric"],
                        "co_primary_metric": out["summary"]["eval"]["co_primary_metric"],
                        "checkpoint_upload": out["checkpoint_meta"]})
        return 0
    except Exception as exc:  # noqa: BLE001
        cb("failed", {"stage": "run", "error": str(exc)})
        _append_log(logfile, f"phase failed: {exc!r}")
        return 2


def verify_pins_required(workspace: Path) -> bool:
    return (workspace / "pins.json").is_file()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--phase", default="", choices=[""] + ALL_PHASE_CHOICES)
    ap.add_argument("--config", default="")
    ap.add_argument("--workspace", default=str(ROOT))
    ap.add_argument("--preflight-only", action="store_true",
                    help="CPU-only preflight; no GPU/corpus download/training")
    ap.add_argument("--preflight-out", default="")
    ap.add_argument("--require-pins", action="store_true",
                    help="require pins.json even in --preflight-only")
    args = ap.parse_args(argv)
    workspace = Path(args.workspace).resolve()
    if not args.phase and not args.config:
        ap.error("specify --phase or --config")
    try:
        phase_keys, status_key = _resolve_phase_configs(
            workspace, args.phase, args.config)
    except Exception as exc:  # noqa: BLE001
        if args.preflight_only:
            report = {"schema": "atomzero.scale_protocol.preflight.v1",
                      "ok": False, "cpu_only": True,
                      "workspace": str(workspace), "errors": [str(exc)],
                      "pod_launched": False}
            print(json.dumps(report, indent=2, sort_keys=True))
        else:
            print(f"config resolution failed: {exc}", file=sys.stderr)
        return 2
    if args.preflight_only:
        report = preflight_cpu(workspace, phase_keys,
                               require_pins=(args.require_pins
                                             or verify_pins_required(workspace)))
        if args.preflight_out:
            out = Path(args.preflight_out)
            if not out.is_absolute():
                out = workspace / out
            _atomic_write_json(out, report)
        print(json.dumps(report, indent=2, sort_keys=True))
        return 0 if report["ok"] else 2
    logfile = workspace / "runner.log"
    if logfile.exists():
        os.replace(logfile, workspace / "runner.prev.log")
    _append_log(logfile, f"runner start phase_keys={phase_keys} workspace={workspace}")
    return run_pod_phase(workspace, phase_keys, status_key, logfile)


if __name__ == "__main__":
    raise SystemExit(main())
