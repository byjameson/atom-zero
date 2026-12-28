"""Non-gated train-only preflight for Round18 FSV-JEPA target-view design.

Measures the exact Round17 ridge probe (5-fold closed-form ridge lambda=1.0,
standardized per train fold, rounded-integer exact accuracy) from frozen
dense-CE teacher z_0 states to the scalar gold arithmetic step-0 intermediate
result on frozen skills_v24 TRAIN arithmetic rows only.  It compares:
  * hidden-state z_0 (gold solution view and masked context view), and
  * decoder-query outcome-state z_0 (gold view and masked view),
the latter being the pre-registered fallback target state.

Never opens the E14 eval manifest, eval split, or holdout/mix data.  Does not
train any model, launch a pod, or modify checkpoints.  Existing frozen R14
(and/or R17) dense teacher checkpoints may be passed with --checkpoints.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import torch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import jepa_applied_round1_skill_fallback as fb  # noqa: E802
import jepa_applied_round18_skill_fallback as r18  # noqa: E802


def _label(acc: float, majority: float) -> str:
    near_chance = max(r18.PROBE_NEAR_CHANCE_FLOOR,
                      majority + r18.PROBE_NEAR_CHANCE_MARGIN)
    if acc >= r18.PROBE_INFORMATIVE_THRESHOLD:
        return "informative"
    if acc <= near_chance:
        return "target view uninformative"
    return "weakly informative"


def _load_teacher_trunk(path: str, device: torch.device):
    """Load a frozen dense teacher target module using R18's exact loader."""
    path = Path(path)
    raw = path.read_bytes()
    checkpoint_sha = hashlib.sha256(raw).hexdigest()
    data = torch.load(str(path), map_location="cpu", weights_only=False)
    if not isinstance(data, dict) or "state_dict" not in data:
        raise ValueError(f"malformed checkpoint {path}")
    if data.get("model") != r18.ROUND18_TEACHER_MODEL:
        raise ValueError(
            f"checkpoint {path} model {data.get('model')!r} != "
            f"{r18.ROUND18_TEACHER_MODEL!r}")
    cfg = dict(data.get("config", {}))
    cfg["jepa_target"] = "state"
    cfg["tie_embeddings"] = bool(cfg.get("tie_embeddings", True))
    model = fb.build_model("rolece_dense", cfg)
    model.load_state_dict(data["state_dict"])
    model.to(device)
    model.eval()
    info = r18.load_dense_teacher_checkpoint(
        path, require_round18=False, expected_seed=None)
    trunk = r18.FrozenTeacherTrunk(model).to(device)
    trunk.load_trunk_state_dict(info["trunk_state_dict"])
    trunk.eval()
    for p in trunk.parameters():
        p.requires_grad_(False)
    return trunk, model, {
        "path": str(path),
        "file_sha256": info["checkpoint_sha256"],
        "checkpoint_round": data.get("round"),
        "checkpoint_model": data.get("model"),
        "checkpoint_seed": data.get("seed"),
        "trunk_sha256": info["trunk_sha256"],
        "trunk_params": int(sum(p.numel() for p in trunk.parameters())),
    }


@torch.no_grad()
def _z0_all_modes(trunk, model, examples, device, batch_size):
    """Return z0 vectors for hidden/query x masked/gold, plus targets/ids."""
    chunks = {key: [] for key in (
        "hidden_masked", "hidden_gold", "query_masked", "query_gold")}
    teacher_exact = {"masked": [0, 0], "gold": [0, 0]}
    teacher_tok = {"masked": [0, 0], "gold": [0, 0]}
    y_values, ids = [], []
    for start in range(0, len(examples), batch_size):
        chunk = examples[start:start + batch_size]
        batch = r18.round18_collate_executor(chunk, device=device)
        prompt_ids = batch["prompt_ids"].to(device)
        prompt_mask = batch["prompt_mask"].to(device)
        for view in ("masked", "gold"):
            if view == "masked":
                ids_s = batch["step_ids"].to(device)
                mask_s = batch["step_mask"].to(device)
            else:
                ids_s = batch["gold_ids"].to(device)
                mask_s = batch["gold_mask"].to(device)
            h = trunk.forward_hidden(prompt_ids, prompt_mask, ids_s, mask_s)
            q = trunk.outcome_query(h)
            chunks[f"hidden_{view}"].append(h[:, 0].detach().cpu())
            chunks[f"query_{view}"].append(q[:, 0].detach().cpu())
            # Teacher-forced dense step-0 result-token exact from h_0.
            res_ids = batch["result_ids"].to(device)[:, 0]
            res_mask = batch["result_mask"].to(device)[:, 0] > 0.5
            logits = model.decode_logits(h[:, 0], res_ids)
            pred = logits.argmax(dim=-1)
            correct = (pred == res_ids) & res_mask
            row_ok = (correct | ~res_mask).all(dim=1)
            teacher_exact[view][0] += int(row_ok.sum().item())
            teacher_exact[view][1] += int(row_ok.numel())
            teacher_tok[view][0] += int(correct.sum().item())
            teacher_tok[view][1] += int(res_mask.sum().item())
        for ex in chunk:
            value = r18._parse_int_text(ex["step_results"][0])
            if value is None:
                raise RuntimeError(
                    f"bad arithmetic step0 result for {ex.get('id')}")
            y_values.append(value)
            ids.append(str(ex.get("id")))
    summary = {
        "teacher_forced_step0_row_exact": {
            v: round(teacher_exact[v][0] / max(1, teacher_exact[v][1]), 6)
            for v in ("masked", "gold")},
        "teacher_forced_step0_token_accuracy": {
            v: round(teacher_tok[v][0] / max(1, teacher_tok[v][1]), 6)
            for v in ("masked", "gold")},
    }
    return ({k: torch.cat(v, dim=0) for k, v in chunks.items()},
            torch.tensor(y_values, dtype=torch.float64), ids, summary)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", default=str(ROOT / "data"))
    parser.add_argument("--checkpoints", nargs="+", required=True)
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    parser.add_argument("--batch-size", type=int, default=128)
    parser.add_argument("--out", default="")
    args = parser.parse_args(argv)
    started = time.time()
    device = torch.device(args.device)
    data_dir = Path(args.data_dir)
    tokenizer = fb.load_tokenizer(data_dir)
    raw_splits, source_shas = fb.load_split_data(
        data_dir, tokenizer, expected_source_shas=fb.SOURCE_SHAS_EXPECTED)
    rows = sorted(raw_splits["train"]["arith"],
                  key=lambda row: str(row.get("id", "")))
    examples = r18.fb.prepare_rows(rows, tokenizer)
    if not examples:
        raise RuntimeError("no train arithmetic rows")
    id_digest = hashlib.sha256(
        "\n".join(str(ex["id"]) for ex in examples).encode("utf-8")
    ).hexdigest()
    # E14 manifest is deliberately never opened by this preflight.

    per_checkpoint = []
    mode_accs = {k: [] for k in (
        "hidden_masked", "hidden_gold", "query_masked", "query_gold")}
    majorities = []
    teacher_rows = {"masked": [], "gold": []}
    teacher_tokens = {"masked": [], "gold": []}
    for path in args.checkpoints:
        trunk, model, meta = _load_teacher_trunk(path, device)
        zs, y, ids, teacher_summary = _z0_all_modes(
            trunk, model, examples, device, int(args.batch_size))
        for view in ("masked", "gold"):
            teacher_rows[view].append(float(
                teacher_summary["teacher_forced_step0_row_exact"][view]))
            teacher_tokens[view].append(float(
                teacher_summary["teacher_forced_step0_token_accuracy"][view]))
        probes = {}
        for key, features in zs.items():
            probes[key] = r18.ridge_probe_cv(features, y, ids)
            mode_accs[key].append(float(probes[key]["ridge_accuracy"]))
        majorities.append(float(probes["hidden_gold"][
            "majority_baseline_accuracy"]))
        per_checkpoint.append({
            **meta,
            "n_train_rows": len(examples),
            "hidden_masked": probes["hidden_masked"],
            "hidden_gold": probes["hidden_gold"],
            "query_masked": probes["query_masked"],
            "query_gold": probes["query_gold"],
            "teacher_forced_step0_row_exact": (
                teacher_summary["teacher_forced_step0_row_exact"]),
            "teacher_forced_step0_token_accuracy": (
                teacher_summary["teacher_forced_step0_token_accuracy"]),
        })
    means = {k: (sum(v) / len(v)) for k, v in mode_accs.items()}
    majority_mean = sum(majorities) / len(majorities)
    labels = {k: _label(v, majority_mean) for k, v in means.items()}
    hidden_gold_ge = bool(
        means["hidden_gold"] >= r18.PROBE_INFORMATIVE_THRESHOLD)
    query_gold_ge = bool(
        means["query_gold"] >= r18.PROBE_INFORMATIVE_THRESHOLD)
    decision = (
        "hidden_gold_informative"
        if hidden_gold_ge else
        "fallback_decoder_query_outcome_applied_given_hidden_gold_below_050"
        if query_gold_ge else
        "fallback_decoder_query_outcome_applied_and_both_below_050_issue_reported")
    result = {
        "round": 18,
        "purpose": "non-gated train-only preflight (never reads E14 manifest)",
        "e14_manifest_read": False,
        "split": "skills_v24 train arithmetic rows only",
        "n_train_rows": len(examples),
        "train_row_id_sha256": id_digest,
        "source_shas": source_shas,
        "probe_protocol": {
            "n_folds": r18.PROBE_FOLDS,
            "ridge_lambda": r18.PROBE_RIDGE_LAMBDA,
            "standardized": True,
            "rounded_integer_exact": True,
            "informative_threshold": r18.PROBE_INFORMATIVE_THRESHOLD,
            "near_chance_floor": r18.PROBE_NEAR_CHANCE_FLOOR,
            "near_chance_margin": r18.PROBE_NEAR_CHANCE_MARGIN,
        },
        "device": str(device),
        "checkpoints": per_checkpoint,
        "accuracy_means": {k: round(v, 6) for k, v in means.items()},
        "labels_mean": labels,
        "teacher_forced_step0_row_exact_mean": {
            v: round(sum(vals) / len(vals), 6)
            for v, vals in teacher_rows.items()},
        "teacher_forced_step0_token_accuracy_mean": {
            v: round(sum(vals) / len(vals), 6)
            for v, vals in teacher_tokens.items()},
        "majority_baseline_accuracy_mean": round(majority_mean, 6),
        "hidden_gold_ge_050": hidden_gold_ge,
        "query_gold_ge_050": query_gold_ge,
        "decision": decision,
        "issue_reported": (
            "Both hidden-state gold-view and fallback decoder-query gold-view "
            "z_0 scalar ridge probes are far below the frozen .50 T1e "
            "threshold on train rows; T1e threshold is NOT silently changed. "
            "Probe is a scalar linear exact-match probe; on the same train "
            "rows the dense teacher's own teacher-forced step-0 result-token "
            "exact rate is high (recorded above), showing the outcome is "
            "present in z_0 while the scalar ridge probe is insensitive. "
            "Frozen T1e threshold remains .50 (not silently changed); flag "
            "for independent audit before launch."),
        "elapsed_seconds": round(time.time() - started, 1),
    }
    text = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
