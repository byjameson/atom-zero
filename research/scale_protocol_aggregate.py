"""Offline gate aggregation for the frozen scale-protocol package.

Reads downloaded run/eval/summary artifacts, re-validates every schema/pin/
parameter/eval-slice invariant fail-closed and applies the pre-registered
deterministic decisions:

* S1: compare non-gate dev_tail64 NLL of lr0.02 vs lr0.01; select lr0.01 iff
  both arms VALID/finite and delta <= -0.01 + 1e-12, otherwise default lr0.02;
  lr0.02 invalid => NO-DATA.
* S2/S3 paired screen: both runs VALID/finite and
  126M fresh_macro <= 63M fresh_macro - 0.05 (+1e-12) => PASS, else NO-GO;
  any schema/pin/param/seed/corpus/eval mismatch or non-finite => NO-DATA.
* S4 continuation: baseline S2/S3 126M step 19317 vs final step 45777,
  resume validation ok, slices valid/finite and
  final fresh_macro <= mid fresh_macro - 0.08 (+1e-12) => PASS, else NO-GO;
  any invalid/non-finite/resume/slice mismatch => NO-DATA.

No tuning on frozen eval; no capability/ASI/release claim is produced.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for _p in (str(ROOT), str(ROOT / "src"), str(ROOT / "research")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import scale_protocol_schema as schema  # noqa: E402


def load_json(path: str | Path) -> tuple[object | None, str | None]:
    return schema.load_json_strict(path)


def _load_phase_artifacts(artifacts_root: Path, phase_key: str) -> dict:
    d = artifacts_root / phase_key
    out = {"dir": str(d), "problems": []}
    for name in ("run.json", "eval.json", "summary.json"):
        p = d / name
        if not p.is_file():
            out["problems"].append(f"missing {phase_key}/{name}")
            out[name.split(".")[0]] = None
            continue
        obj, err = load_json(p)
        if err:
            out["problems"].append(f"{phase_key}/{name}: {err}")
            out[name.split(".")[0]] = None
        else:
            out[name.split(".")[0]] = obj
    return out


def _validate_pair(cfg_63: dict, cfg_126: dict, art_63: dict,
                   art_126: dict) -> tuple[list[str], dict]:
    problems = []
    for label, art, cfg in (("control_63m", art_63, cfg_63),
                            ("candidate_126m", art_126, cfg_126)):
        if art.get("run") is None or art.get("eval") is None:
            problems.append(f"{label}: missing run/eval artifacts")
            continue
        problems.extend(f"{label} run: {p}" for p in
                        schema.validate_run_result(art["run"], cfg))
        problems.extend(f"{label} eval: {p}" for p in
                        schema.validate_eval_result(art["eval"], cfg))
        if art["run"].get("status") != "VALID":
            problems.append(f"{label}: run status not VALID")
        if art["run"].get("finite") is not True:
            problems.append(f"{label}: run finite flag not true")
        if art["eval"].get("all_finite") is not True:
            problems.append(f"{label}: eval all_finite not true")
    return problems, {}


def _slice_diag(eval_obj: dict | None) -> dict:
    if not isinstance(eval_obj, dict):
        return {}
    sr = eval_obj.get("slice_results") or {}
    return {
        "primary_metric": eval_obj.get("primary_metric"),
        "co_primary_metric": eval_obj.get("co_primary_metric"),
        "fresh_domain_losses": eval_obj.get("fresh_domain_losses"),
        "slices": {
            name: {
                "loss": sr[name].get("loss"), "ppl": sr[name].get("ppl"),
                "bpb": sr[name].get("bpb"),
                "sha256": sr[name].get("verified_sha256"),
                "role": sr[name].get("role"),
                "domain": sr[name].get("domain"),
                "windows_sha256": sr[name].get("windows_sha256"),
            }
            for name in schema.ALL_EVAL_SLICES if name in sr
        },
        "diagnostic_slices": eval_obj.get("diagnostic_slices"),
    }


def _throughput_diag(run_obj: dict | None) -> dict:
    if not isinstance(run_obj, dict):
        return {}
    return {
        "params": run_obj.get("params"),
        "steps_completed": run_obj.get("steps_completed"),
        "tokens_seen": run_obj.get("tokens_seen"),
        "elapsed_s": run_obj.get("elapsed_s"),
        "peak_gpu_mib": run_obj.get("peak_gpu_mib"),
        "batch_path_used": run_obj.get("batch_path_used"),
        "batch_path_kind": run_obj.get("batch_path_kind"),
        "fallback_trigger": run_obj.get("fallback_trigger"),
        "muon_lr": run_obj.get("muon_lr"),
        "checkpoint": run_obj.get("checkpoint_meta") or run_obj.get("checkpoint"),
    }


def aggregate_s1(artifacts_root: str | Path, configs: dict[str, dict]) -> dict:
    artifacts_root = Path(artifacts_root)
    problems: list[str] = []
    lr002_problems: list[str] = []
    lr001_problems: list[str] = []
    arms = {}
    for pk in ("s1_lr002", "s1_lr001"):
        art = _load_phase_artifacts(artifacts_root, pk)
        arms[pk] = art
        target = lr002_problems if pk == "s1_lr002" else lr001_problems
        if art.get("run") is not None:
            target.extend(f"{pk} run: {p}" for p in
                          schema.validate_run_result(art["run"], configs[pk]))
        if art.get("eval") is not None:
            target.extend(f"{pk} eval: {p}" for p in
                          schema.validate_eval_result(art["eval"], configs[pk]))
    problems = list(lr002_problems) + list(lr001_problems)
    lr002_ok = (arms["s1_lr002"].get("run") is not None
                and arms["s1_lr002"].get("eval") is not None
                and not lr002_problems)
    lr001_ok = (arms["s1_lr001"].get("run") is not None
                and arms["s1_lr001"].get("eval") is not None
                and not lr001_problems)
    lr002_loss = ((arms["s1_lr002"].get("eval") or {}).get("dev_tail64") or {}).get("loss") if lr002_ok else None
    lr001_loss = ((arms["s1_lr001"].get("eval") or {}).get("dev_tail64") or {}).get("loss") if lr001_ok else None
    decision = schema.s1_select_lr(
        lr002_valid=bool(lr002_ok),
        lr002_finite=schema.is_finite_number(lr002_loss),
        lr002_loss=lr002_loss,
        lr001_valid=bool(lr001_ok),
        lr001_finite=schema.is_finite_number(lr001_loss),
        lr001_loss=lr001_loss)
    if lr002_problems:
        # Fail-closed: invalid lr0.02 default arm => NO-DATA.
        decision["status"] = "NO-DATA"
        decision["selected_muon_lr"] = None
        decision["reason"] = "lr0.02 artifact/schema validation failed: " + "; ".join(lr002_problems)
    decision.update({
        "schema": "atomzero.scale_protocol.aggregate.v1",
        "phase": "s1",
        "problems": problems,
        "lr002_problems": lr002_problems,
        "lr001_problems": lr001_problems,
        "selected_s2_126m_phase_key": (
            "s2_126m" if decision.get("selected_muon_lr") == 0.02 else
            "s2_126m_lr001" if decision.get("selected_muon_lr") == 0.01 else None),
        "no_tuning_on_frozen_eval": True,
        "claims": "none",
    })
    return decision


def aggregate_paired(artifacts_root: str | Path, configs: dict[str, dict],
                     phase: str = "s2", variant_126m: str | None = None,
                     require_summary: bool = False) -> dict:
    """Aggregate S2 or S3 paired screen (63M vs 126M)."""
    artifacts_root = Path(artifacts_root)
    if phase not in ("s2", "s3"):
        raise ValueError("phase must be s2 or s3")
    cfg_63 = configs[f"{phase}_63m"]
    if variant_126m is None:
        variant_126m = f"{phase}_126m"
    if variant_126m not in (f"{phase}_126m", f"{phase}_126m_lr001"):
        raise ValueError(f"invalid 126M variant {variant_126m!r} for {phase}")
    cfg_126 = configs[variant_126m]
    if cfg_63["seed"] != cfg_126["seed"]:
        raise ValueError("paired configs have different seeds")
    art_63 = _load_phase_artifacts(artifacts_root, f"{phase}_63m")
    art_126 = _load_phase_artifacts(artifacts_root, variant_126m)
    problems, _ = _validate_pair(cfg_63, cfg_126, art_63, art_126)
    if require_summary:
        for label, art in (("control_63m", art_63), ("candidate_126m", art_126)):
            if art.get("summary") is None:
                problems.append(f"{label}: missing summary.json")
    ctrl_loss = ((art_63.get("eval") or {}).get("primary_metric") or {}).get("loss")
    cand_loss = ((art_126.get("eval") or {}).get("primary_metric") or {}).get("loss")
    ctrl_run = art_63.get("run") or {}
    cand_run = art_126.get("run") or {}
    ctrl_eval = art_63.get("eval") or {}
    cand_eval = art_126.get("eval") or {}
    ctrl_ok = (bool(art_63.get("run")) and bool(art_63.get("eval"))
               and not schema.validate_run_result(art_63["run"], cfg_63)
               and not schema.validate_eval_result(art_63["eval"], cfg_63))
    cand_ok = (bool(art_126.get("run")) and bool(art_126.get("eval"))
               and not schema.validate_run_result(art_126["run"], cfg_126)
               and not schema.validate_eval_result(art_126["eval"], cfg_126))
    if problems:
        ctrl_ok = cand_ok = False
    gate = schema.classify_paired_gate(
        control_valid=bool(ctrl_ok and ctrl_run.get("status") == "VALID"),
        control_finite=bool(ctrl_run.get("finite") is True and ctrl_eval.get("all_finite") is True),
        control_loss=ctrl_loss,
        candidate_valid=bool(cand_ok and cand_run.get("status") == "VALID"),
        candidate_finite=bool(cand_run.get("finite") is True and cand_eval.get("all_finite") is True),
        candidate_loss=cand_loss,
        max_delta_nats=schema.S2_S3_MAX_DELTA_NATS,
        tolerance=schema.GATE_TOLERANCE)
    if problems:
        gate["status"] = "NO-DATA"
        gate["reason"] = "schema/pin/param/seed/eval validation failed: " + "; ".join(problems)
    ctrl_e0 = ((ctrl_eval.get("co_primary_metric") or {}) or {}).get("loss")
    cand_e0 = ((cand_eval.get("co_primary_metric") or {}) or {}).get("loss")
    e0_delta = (float(cand_e0) - float(ctrl_e0)
                if schema.is_finite_number(cand_e0) and schema.is_finite_number(ctrl_e0)
                else None)
    summary = {
        "schema": "atomzero.scale_protocol.aggregate.v1",
        "phase": phase,
        "configs": {"control_63m": f"{phase}_63m",
                    "candidate_126m": variant_126m},
        "seed": cfg_63["seed"],
        "metric": "fresh_macro_nll",
        "gate": gate,
        "result": gate["status"],
        "problems": problems,
        "control_63m": {
            "run_valid": bool(ctrl_ok),
            "go_control": False,
            "primary_metric": ctrl_eval.get("primary_metric"),
            "co_primary_metric": ctrl_eval.get("co_primary_metric"),
            "slices": _slice_diag(ctrl_eval),
            "throughput": _throughput_diag(ctrl_run),
            "all_finite": ctrl_eval.get("all_finite"),
        },
        "candidate_126m": {
            "run_valid": bool(cand_ok),
            "run": cand_run,
            "eval": cand_eval,
            "primary_metric": cand_eval.get("primary_metric"),
            "co_primary_metric": cand_eval.get("co_primary_metric"),
            "slices": _slice_diag(cand_eval),
            "throughput": _throughput_diag(cand_run),
            "all_finite": cand_eval.get("all_finite"),
        },
        "e0_co_primary_delta_candidate_minus_control": e0_delta,
        "promote_to": ("S3_optional_or_S4_if_conditions" if gate["status"] == "PASS"
                       else "NO_6B_CONTINUATION" if gate["status"] == "NO-GO" else "BLOCKED_NO_DATA"),
        "no_tuning_on_frozen_eval": True,
        "claims": "none: screen only; no capability/ASI/RSI/Terminal-Bench claim",
    }
    # include control full eval too for watcher archive completeness
    summary["control_63m"]["eval"] = ctrl_eval
    return summary


def aggregate_s4(artifacts_root: str | Path, configs: dict[str, dict],
                 variant: str = "s4_126m",
                 baseline_phase: str = "s2_126m",
                 baseline_artifacts_root: str | Path | None = None) -> dict:
    artifacts_root = Path(artifacts_root)
    if baseline_artifacts_root is None:
        baseline_artifacts_root = artifacts_root
    base_root = Path(baseline_artifacts_root)
    if variant not in ("s4_126m", "s4_126m_lr001"):
        raise ValueError("variant must be s4_126m or s4_126m_lr001")
    if baseline_phase not in ("s2_126m", "s2_126m_lr001", "s3_126m", "s3_126m_lr001"):
        raise ValueError("baseline_phase must be a 126M screen/confirmation phase")
    cfg_s4 = configs[variant]
    cfg_base = configs[baseline_phase]
    problems: list[str] = []
    if cfg_s4["model"]["expected_params"] != cfg_base["model"]["expected_params"]:
        problems.append("baseline/candidate model mismatch")
    if schema.EXPECTED_PHASE_MUON_LR[variant] != schema.EXPECTED_PHASE_MUON_LR[baseline_phase]:
        problems.append("baseline/candidate muon_lr mismatch")
    art_s4 = _load_phase_artifacts(artifacts_root, variant)
    art_base = _load_phase_artifacts(base_root, baseline_phase)
    if art_s4.get("run") is not None:
        problems.extend(f"s4 run: {p}" for p in
                        schema.validate_run_result(art_s4["run"], cfg_s4))
    if art_s4.get("eval") is not None:
        problems.extend(f"s4 eval: {p}" for p in
                        schema.validate_eval_result(art_s4["eval"], cfg_s4))
    if art_base.get("run") is not None:
        problems.extend(f"baseline run: {p}" for p in
                        schema.validate_run_result(art_base["run"], cfg_base))
    if art_base.get("eval") is not None:
        problems.extend(f"baseline eval: {p}" for p in
                        schema.validate_eval_result(art_base["eval"], cfg_base))
    run_s4 = art_s4.get("run") or {}
    eval_s4 = art_s4.get("eval") or {}
    run_base = art_base.get("run") or {}
    eval_base = art_base.get("eval") or {}
    resume = run_s4.get("resume_validation") or {}
    start_step = resume.get("start_step")
    start_step_ok = bool(
        isinstance(start_step, int)
        and (start_step == schema.ISO_TOKEN_STEPS
             or (schema.ISO_TOKEN_STEPS < start_step <= schema.FULL_EPOCH_STEPS
                 and start_step % schema.CHECKPOINT_EVERY_STEPS == 0)))
    start_seen_ok = (isinstance(start_step, int)
                     and resume.get("start_seen") == start_step * schema.TOKENS_PER_STEP)
    resume_valid = bool(
        resume.get("enabled") is True
        and start_step_ok
        and start_seen_ok
        and resume.get("final_step") == schema.FULL_EPOCH_STEPS
        and resume.get("final_seen") == schema.FULL_EPOCH_TOKEN_POSITIONS
        and run_s4.get("steps_completed") == schema.FULL_EPOCH_STEPS
        and run_s4.get("tokens_seen") == schema.FULL_EPOCH_TOKEN_POSITIONS
        and run_s4.get("seed") == 20270319)
    slices_valid = (bool(eval_s4) and not schema.validate_eval_result(eval_s4, cfg_s4))
    base_valid = (bool(art_base.get("run")) and bool(art_base.get("eval"))
                  and not schema.validate_run_result(art_base["run"], cfg_base)
                  and not schema.validate_eval_result(art_base["eval"], cfg_base)
                  and run_base.get("status") == "VALID"
                  and run_base.get("finite") is True
                  and eval_base.get("all_finite") is True
                  and run_base.get("steps_completed") == schema.ISO_TOKEN_STEPS
                  and run_base.get("tokens_seen") == schema.ISO_TOKEN_TOKENS)
    final_ok = (bool(art_s4.get("run")) and not schema.validate_run_result(art_s4["run"], cfg_s4)
                and run_s4.get("status") == "VALID"
                and run_s4.get("finite") is True
                and eval_s4.get("all_finite") is True)
    if problems:
        base_valid = False
        final_ok = False
        slices_valid = False
        resume_valid = False
    mid_loss = ((eval_base.get("primary_metric") or {}) or {}).get("loss")
    final_loss = ((eval_s4.get("primary_metric") or {}) or {}).get("loss")
    gate = schema.classify_continuation_gate(
        mid_valid=bool(base_valid),
        mid_finite=bool(eval_base.get("all_finite") is True),
        mid_loss=mid_loss,
        final_valid=bool(final_ok),
        final_finite=bool(run_s4.get("finite") is True and eval_s4.get("all_finite") is True),
        final_loss=final_loss,
        slices_valid=bool(slices_valid),
        resume_valid=bool(resume_valid),
        max_delta_nats=schema.S4_MAX_DELTA_NATS,
        tolerance=schema.GATE_TOLERANCE)
    if problems:
        gate["status"] = "NO-DATA"
        gate["reason"] = "schema/pin/resume/eval validation failed: " + "; ".join(problems)
    base_e0 = ((eval_base.get("co_primary_metric") or {}) or {}).get("loss")
    final_e0 = ((eval_s4.get("co_primary_metric") or {}) or {}).get("loss")
    e0_delta = (float(final_e0) - float(base_e0)
                if schema.is_finite_number(final_e0) and schema.is_finite_number(base_e0)
                else None)
    summary = {
        "schema": "atomzero.scale_protocol.aggregate.v1",
        "phase": "s4",
        "variant": variant,
        "baseline_phase": baseline_phase,
        "seed": 20270319,
        "metric": "fresh_macro_nll",
        "gate": gate,
        "result": gate["status"],
        "problems": problems,
        "resume_valid": bool(resume_valid),
        "baseline_126m": {
            "primary_metric": eval_base.get("primary_metric"),
            "co_primary_metric": eval_base.get("co_primary_metric"),
            "slices": _slice_diag(eval_base),
            "throughput": _throughput_diag(run_base),
        },
        "final_126m": {
            "run_valid": bool(final_ok),
            "run": run_s4,
            "eval": eval_s4,
            "primary_metric": eval_s4.get("primary_metric"),
            "co_primary_metric": eval_s4.get("co_primary_metric"),
            "slices": _slice_diag(eval_s4),
            "throughput": _throughput_diag(run_s4),
        },
        "e0_co_primary_delta_final_minus_mid": e0_delta,
        "checkpoint_every_steps_verified": run_s4.get("checkpoint_every_steps") == 500,
        "claims": "none: S4 gate only; SFT/behavior gates separate; no capability/ASI/release claim",
        "no_tuning_on_frozen_eval": True,
    }
    return summary


def load_all_configs(root: str | Path) -> dict[str, dict]:
    root = Path(root)
    configs = {}
    for pk in schema.PHASE_KEYS:
        p = root / "research" / schema.EXPECTED_CONFIG_FILE[pk]
        cfg, raw = schema.load_config_file(p)
        probs = schema.validate_config(cfg, pk, raw=raw)
        if probs:
            raise SystemExit(f"config {pk} failed validation: " + "; ".join(probs))
        configs[pk] = cfg
    return configs


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--phase", required=True, choices=("s1", "s2", "s3", "s4"))
    ap.add_argument("--workspace", default=str(ROOT),
                    help="package/worktree root containing frozen configs")
    ap.add_argument("--artifacts-root", default="",
                    help="artifacts directory with <phase_key>/{run,eval}.json")
    ap.add_argument("--variant-126m", default="")
    ap.add_argument("--variant-s4", default="s4_126m")
    ap.add_argument("--baseline-phase", default="s2_126m")
    ap.add_argument("--baseline-artifacts-root", default="")
    ap.add_argument("--require-summary", action="store_true")
    ap.add_argument("--out", default="")
    args = ap.parse_args(argv)
    workspace = Path(args.workspace).resolve()
    configs = load_all_configs(workspace)
    artifacts_root = (Path(args.artifacts_root).resolve()
                      if args.artifacts_root else workspace / "artifacts")
    if args.phase == "s1":
        result = aggregate_s1(artifacts_root, configs)
    elif args.phase in ("s2", "s3"):
        result = aggregate_paired(
            artifacts_root, configs, phase=args.phase,
            variant_126m=(args.variant_126m or None),
            require_summary=args.require_summary)
    else:
        result = aggregate_s4(
            artifacts_root, configs, variant=args.variant_s4,
            baseline_phase=args.baseline_phase,
            baseline_artifacts_root=(args.baseline_artifacts_root or None))
    out = Path(args.out) if args.out else artifacts_root / f"aggregate_{args.phase}.json"
    if not out.is_absolute():
        out = Path.cwd() / out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n",
                   encoding="utf-8")
    print(json.dumps({k: result.get(k) for k in (
        "phase", "result", "gate", "problems", "variant", "baseline_phase")},
        indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
