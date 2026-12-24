"""Applied Round11: residual 2-layer JEPA predictor on the validated Round8 base.

Single frozen change vs Round8 (2-layer JEPA predictor 65,920 params, aux
non-final weight 1.0, same-step teacher target, jepa_weight 2.0, sigreg .1;
Round10 tried a 3-layer predictor and was NO-GO): add a residual connection
around the 2-layer predictor for ``rolejepa_final``
(``jepa_predictor_residual=True``), i.e. in teacher mode
``pred_valid = h_valid + jepa_predictor(h_valid)`` where
``jepa_predictor = Linear(dim, hidden) -> GELU -> Linear(hidden, dim)``
(4 torch modules including the Sequential container, 65,920 params).
Everything else is frozen identical to Round8: same-step teacher target
(``jepa_target=teacher``, no shift), auxiliary non-final valid-step same-step
JEPA loss weight **1.0**, base JEPA weight 2.0, SIGReg, CE, model architecture
outside the predictor, data/augmentation, steps, eval pipeline and params for
rolece_dense/rolece_final/tokenlm are unchanged; rolejepa_final params stay
1,791,872. For valid steps ``t`` of row ``i`` with per-step MSE
``m_t = mean_dim(pred_t - target_t)^2`` over latent dims,
``jepa_r11 = (sum_valid m_t + 1.0 * sum_valid_nonfinal m_t) / N_valid_steps``
(padded steps excluded; 1-step date rows are mathematically the same aux
formula as Round8). Uses the frozen Round1 model/eval code, the frozen Round5
train-only augmentation manifest bytes (10,000 arith + 10,000 date rows,
23,360 total train rows; manifest LF-normalized SHA f107c02a...), and the fresh
frozen E7 applied eval manifest (720 rows, file SHA b9a4578e..., canonical SHA
5af45c2d...). dim=128, steps=32000. Fresh fixed seeds 21,22,23 are used for
final runs. No dev/eval labels are read for augmentation or training.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
import time
from contextlib import contextmanager
from pathlib import Path

import torch
import torch.nn.functional as F

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import jepa_applied_round1_skill_fallback as fb  # noqa: E702
import jepa_applied_round11_eval as r11eval  # noqa: E702
import skill_acquisition_v24 as v24  # noqa: E702

AUG_VERSION = "skills_v24_train_aug_round3_v1"  # same frozen augmentation bytes
ROUND11_ROUND = 11
ROUND11_STEPS = 32000
ROUND11_DIM = 128
ROUND11_JEPA_TARGET = "teacher"
ROUND11_JEPA_AUX_NONFINAL_WEIGHT = 1.0
ROUND11_JEPA_PREDICTOR_RESIDUAL = True
ROUND11_JEPA_PREDICTOR_LAYERS = 2
JEPA_TARGET_CHOICES = ("teacher",)
ARITH_TEMPLATES = ("a1", "a2", "a3", "a4", "a5", "a6", "a7", "a8")
DATE_TEMPLATES = ("d1", "d2", "d3", "d4")

# Explicit frozen seeds (one independent RNG per template/stream); unchanged
# from Round3/4/5.
ARITH_STD_SEED_BASE = 5242   # a1..a8 -> 5242..5249
ARITH_EXT_SEED_BASE = 5252   # a1..a8 -> 5252..5259
DATE_SEED_BASE = 5260        # d1..d4 -> 5260..5263

ARITH_STD_RANGES = {"a": (4, 24), "b": (3, 19), "c": (2, 40)}
ARITH_EXT_RANGES = {"a": (4, 30), "b": (3, 24), "c": (2, 60)}
ARITH_STD_PER_TEMPLATE = 1000
ARITH_EXT_PER_TEMPLATE = 250
DATE_TEMPLATE_QUOTAS = {"d1": 4200, "d2": 4200, "d3": 800, "d4": 800}
DEFAULT_AUG_ARITH = len(ARITH_TEMPLATES) * (
    ARITH_STD_PER_TEMPLATE + ARITH_EXT_PER_TEMPLATE)   # 10000
DEFAULT_AUG_DATE = sum(DATE_TEMPLATE_QUOTAS.values())  # 10000

# Train-only date pool: 12 TRAIN_DATES month-days across 19 non-leap years
# (same years as the Round16 calibration) plus the 16 Round2 extra dates.
DATE_POOL_YEARS = (
    2003, 2005, 2006, 2007, 2009, 2010, 2011, 2013, 2014, 2015,
    2017, 2018, 2019, 2021, 2022, 2023, 2025, 2026, 2027,
)
EXTRA_TRAIN_DATES = (
    "2025-01-15", "2025-02-26", "2025-03-11", "2025-04-22",
    "2025-05-07", "2025-06-18", "2025-07-30", "2025-08-12",
    "2025-09-23", "2025-10-05", "2025-11-16", "2025-12-28",
    "2027-01-09", "2027-02-20", "2027-03-04", "2027-04-15",
)
_BASE_DATE_POOL = tuple(
    f"{int(year):04d}-{base[5:]}" for year in DATE_POOL_YEARS
    for base in v24.TRAIN_DATES)
ROUND3_DATE_POOL = _BASE_DATE_POOL + tuple(
    value for value in EXTRA_TRAIN_DATES
    if value not in set(_BASE_DATE_POOL))
if len(ROUND3_DATE_POOL) != 228 + 16 or len(set(ROUND3_DATE_POOL)) != 244:
    raise RuntimeError("round3 date pool construction mismatch")
if set(ROUND3_DATE_POOL) & set(v24.HOLDOUT_DATES):
    raise RuntimeError("round3 date pool overlaps holdout dates")

AUG_MANIFEST_PATH = HERE / "jepa_applied_round5_aug_manifest.json"
EVAL_MANIFEST_REL = "research/jepa_applied_round11_eval_manifest.json"
EVAL_MANIFEST_PATH = HERE / "jepa_applied_round11_eval_manifest.json"
EXPECTED_E7_MANIFEST_SHA = r11eval.EXPECTED_E7_MANIFEST_SHA
EXPECTED_E7_CANONICAL_SHA = r11eval.EXPECTED_E7_CANONICAL_SHA
EXPECTED_AUG_MANIFEST_SHA = (
    "f107c02a55ac21318a175df012ead375c1953976fb429d11fd2418d6e6fd2cf2")


def _canonical_sha(payload) -> str:
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"),
                     ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def arith_train_ranges(template: str, rng: random.Random, ranges: dict):
    """v24 arith_train templates with configurable operand ranges."""
    a = rng.randint(*ranges["a"])
    b = rng.randint(*ranges["b"])
    c = rng.randint(*ranges["c"])
    if template == "a1":
        prompt = (f"{a} {rng.choice(v24.TRAIN_ENTITIES)} hold {b} "
                  f"{rng.choice(v24.TRAIN_ITEMS)} each; {c} are removed. How "
                  "many remain? End with 'Answer: <integer>'.")
        value = a * b - c
        trace = f"{a} x {b} = {a * b}; {a * b} - {c} = {value}."
    elif template == "a2":
        prompt = (f"{a} {rng.choice(v24.TRAIN_ENTITIES)} hold {b} "
                  f"{rng.choice(v24.TRAIN_ITEMS)} each, plus {c} loose. What "
                  "is the total? End with 'Answer: <integer>'.")
        value = a * b + c
        trace = f"{a} x {b} = {a * b}; {a * b} + {c} = {value}."
    elif template == "a3":
        prompt = (f"A tank starts with {a} litres and receives {b} cans of "
                  f"{c} litres. How many litres now? End with "
                  "'Answer: <integer>'.")
        value = a + b * c
        trace = f"{b} x {c} = {b * c}; {a} + {b * c} = {value}."
    elif template == "a4":
        prompt = (f"A press makes {a} parts per hour for {b} hours, then {c} "
                  "are rejected. How many good parts? End with "
                  "'Answer: <integer>'.")
        value = a * b - c
        trace = f"{a} x {b} = {a * b}; {a * b} - {c} = {value}."
    elif template == "a5":
        prompt = (f"{a} shelves hold {b} boxes each; {c} boxes are added. What "
                  "is the total? End with 'Answer: <integer>'.")
        value = a * b + c
        trace = f"{a} x {b} = {a * b}; {a * b} + {c} = {value}."
    elif template == "a6":
        prompt = (f"A worker packs {a} bags with {b} bolts each and then uses "
                  f"{c}. How many remain? End with 'Answer: <integer>'.")
        value = a * b - c
        trace = f"{a} x {b} = {a * b}; {a * b} - {c} = {value}."
    elif template == "a7":
        prompt = (f"A field has {a} rows of {b} plants; {c} are harvested. How "
                  "many remain? End with 'Answer: <integer>'.")
        value = a * b - c
        trace = f"{a} x {b} = {a * b}; {a * b} - {c} = {value}."
    elif template == "a8":
        prompt = (f"A depot receives {a} pallets of {b} tiles, then ships {c}. "
                  "How many remain? End with 'Answer: <integer>'.")
        value = a * b - c
        trace = f"{a} x {b} = {a * b}; {a * b} - {c} = {value}."
    else:
        raise ValueError(f"unknown arith template {template!r}")
    if value <= 0:
        return None
    return prompt, trace, value


def generate_raw_augmentation(raw_splits,
                              n_arith: int = DEFAULT_AUG_ARITH,
                              n_date: int = DEFAULT_AUG_DATE):
    """Deterministic fresh v24-template rows excluding all source prompts."""
    if int(n_arith) != DEFAULT_AUG_ARITH or int(n_date) != DEFAULT_AUG_DATE:
        raise ValueError(
            f"round11 augmentation counts are frozen at "
            f"{DEFAULT_AUG_ARITH}/{DEFAULT_AUG_DATE}, got {n_arith}/{n_date}")
    exclude = set()
    for split in ("train", "dev", "eval"):
        for family in fb.FAMILIES:
            for row in raw_splits[split][family]:
                exclude.add(fb.normalize_prompt(row["prompt"]))
    seen = set(exclude)
    out = {"arith": [], "date": []}
    for bucket, per_template, ranges, seed_base in (
            ("std", ARITH_STD_PER_TEMPLATE, ARITH_STD_RANGES,
             ARITH_STD_SEED_BASE),
            ("ext", ARITH_EXT_PER_TEMPLATE, ARITH_EXT_RANGES,
             ARITH_EXT_SEED_BASE)):
        for index, template in enumerate(ARITH_TEMPLATES):
            rng = random.Random(seed_base + index)
            made_count = 0
            while made_count < per_template:
                made = arith_train_ranges(template, rng, ranges)
                if not made:
                    continue
                prompt, trace, value = made
                norm = fb.normalize_prompt(prompt)
                if norm in seen:
                    continue
                seen.add(norm)
                out["arith"].append({
                    "id": f"arith-aug-{len(out['arith']):05d}",
                    "skill": "arith", "prompt": prompt,
                    "answer": f"{trace} Answer: {value}",
                    "final": str(value), "template": template,
                    "bucket": bucket, "split": "train_aug"})
                made_count += 1
    date_pool = ROUND3_DATE_POOL
    for index, template in enumerate(DATE_TEMPLATES):
        rng = random.Random(DATE_SEED_BASE + index)
        quota = DATE_TEMPLATE_QUOTAS[template]
        made_count = 0
        while made_count < quota:
            prompt, trace, answer = v24.date_prompt(
                template, rng, date_pool, False)
            norm = fb.normalize_prompt(prompt)
            if norm in seen:
                continue
            seen.add(norm)
            out["date"].append({
                "id": f"date-aug-{len(out['date']):05d}",
                "skill": "date", "prompt": prompt,
                "answer": f"{trace} Answer: {answer}",
                "final": answer, "template": template,
                "bucket": "natural", "split": "train_aug"})
            made_count += 1
    return out


def augmentation_manifest(raw_aug, raw_splits,
                          n_arith: int = DEFAULT_AUG_ARITH,
                          n_date: int = DEFAULT_AUG_DATE) -> dict:
    source_prompts = {}
    for split in ("train", "dev", "eval"):
        for family in fb.FAMILIES:
            source_prompts[f"{family}_{split}"] = {
                fb.normalize_prompt(r["prompt"])
                for r in raw_splits[split][family]}
    all_source = set().union(*source_prompts.values())
    canonical = {
        "version": AUG_VERSION,
        "arith_std_seed_base": ARITH_STD_SEED_BASE,
        "arith_ext_seed_base": ARITH_EXT_SEED_BASE,
        "date_seed_base": DATE_SEED_BASE,
        "arith_count": int(n_arith), "date_count": int(n_date),
        "arith_std_per_template": ARITH_STD_PER_TEMPLATE,
        "arith_ext_per_template": ARITH_EXT_PER_TEMPLATE,
        "arith_std_ranges": {k: list(v)
                             for k, v in ARITH_STD_RANGES.items()},
        "arith_ext_ranges": {k: list(v)
                             for k, v in ARITH_EXT_RANGES.items()},
        "date_template_quotas": dict(DATE_TEMPLATE_QUOTAS),
        "date_pool_years": list(DATE_POOL_YEARS),
        "extra_dates": list(EXTRA_TRAIN_DATES),
        "date_pool": list(ROUND3_DATE_POOL),
        "rows": raw_aug,
    }
    counts = {f: {t: sum(1 for r in raw_aug[f] if r["template"] == t)
                  for t in sorted({r["template"] for r in raw_aug[f]})}
              for f in fb.FAMILIES}
    bucket_counts = {}
    for family in fb.FAMILIES:
        buckets = sorted({r["bucket"] for r in raw_aug[family]})
        bucket_counts[family] = {
            bucket: sum(1 for r in raw_aug[family]
                        if r["bucket"] == bucket)
            for bucket in buckets}
    arith_bucket_template_counts = {
        bucket: {
            template: sum(1 for r in raw_aug["arith"]
                          if r["bucket"] == bucket
                          and r["template"] == template)
            for template in ARITH_TEMPLATES}
        for bucket in ("std", "ext")}
    overlap = {f: sum(1 for r in raw_aug[f]
                      if fb.normalize_prompt(r["prompt"]) in all_source)
               for f in fb.FAMILIES}
    unique = {f: len({fb.normalize_prompt(r["prompt"]) for r in raw_aug[f]})
              for f in fb.FAMILIES}
    return {
        "version": AUG_VERSION,
        "arith_std_seed_base": ARITH_STD_SEED_BASE,
        "arith_ext_seed_base": ARITH_EXT_SEED_BASE,
        "date_seed_base": DATE_SEED_BASE,
        "arith_count": int(n_arith),
        "date_count": int(n_date),
        "source": (
            "skill_acquisition_v24.arith_train templates (std/ext ranges) "
            "and date_prompt(holdout=False); prompt-only exclusion of all "
            "4800 frozen source rows"),
        "arith_std_per_template": ARITH_STD_PER_TEMPLATE,
        "arith_ext_per_template": ARITH_EXT_PER_TEMPLATE,
        "arith_std_ranges": {k: list(v)
                             for k, v in ARITH_STD_RANGES.items()},
        "arith_ext_ranges": {k: list(v)
                             for k, v in ARITH_EXT_RANGES.items()},
        "date_template_quotas": dict(DATE_TEMPLATE_QUOTAS),
        "date_pool_years": list(DATE_POOL_YEARS),
        "extra_dates": list(EXTRA_TRAIN_DATES),
        "date_pool": list(ROUND3_DATE_POOL),
        "date_pool_size": len(ROUND3_DATE_POOL),
        "canonical_sha256": _canonical_sha(canonical),
        "sha256": _canonical_sha(canonical),
        "template_counts": counts,
        "bucket_counts": bucket_counts,
        "arith_bucket_template_counts": arith_bucket_template_counts,
        "unique_prompt_counts": unique,
        "source_prompt_overlap": overlap,
        "dev_eval_prompt_overlap": {
            f: sum(1 for r in raw_aug[f] if fb.normalize_prompt(r["prompt"])
                   in (source_prompts[f"{f}_dev"]
                       | source_prompts[f"{f}_eval"]))
            for f in fb.FAMILIES},
        "rows_sha256": {
            f: hashlib.sha256("".join(
                json.dumps(r, sort_keys=True, ensure_ascii=False) + "\n"
                for r in raw_aug[f]).encode("utf-8")).hexdigest()
            for f in fb.FAMILIES},
    }


def load_aug_manifest(path: Path = AUG_MANIFEST_PATH):
    raw = path.read_bytes()
    data = json.loads(raw.decode("utf-8"))
    if data.get("version") != AUG_VERSION:
        raise SystemExit(f"unexpected augmentation version {data.get('version')}")
    # LF-normalized bytes so the frozen manifest pin is checkout-portable.
    file_sha = hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest()
    return data, file_sha


def verify_augmentation(manifest: dict, raw_aug, raw_splits,
                        n_arith: int, n_date: int) -> None:
    recomputed = augmentation_manifest(
        raw_aug, raw_splits, n_arith=n_arith, n_date=n_date)
    if manifest.get("arith_count") != int(n_arith) or \
            manifest.get("date_count") != int(n_date):
        raise SystemExit("augmentation counts mismatch")
    if recomputed["canonical_sha256"] != manifest.get("canonical_sha256"):
        raise SystemExit(
            "augmentation canonical sha mismatch: "
            f"{recomputed['canonical_sha256']} != "
            f"{manifest.get('canonical_sha256')}")
    if recomputed["rows_sha256"] != manifest.get("rows_sha256"):
        raise SystemExit("augmentation rows sha mismatch")
    if recomputed["template_counts"] != manifest.get("template_counts"):
        raise SystemExit("augmentation template counts mismatch")
    if recomputed["bucket_counts"] != manifest.get("bucket_counts"):
        raise SystemExit("augmentation bucket counts mismatch")
    if recomputed["unique_prompt_counts"] != manifest.get(
            "unique_prompt_counts"):
        raise SystemExit("augmentation unique prompt counts mismatch")
    for key in ("source_prompt_overlap", "dev_eval_prompt_overlap"):
        if any(recomputed[key].values()):
            raise SystemExit(f"augmentation leakage detected: {key}")
        if manifest.get(key) != recomputed[key]:
            raise SystemExit(f"augmentation manifest {key} mismatch")


def build_train_examples(raw_splits, tokenizer, raw_aug):
    original = fb.load_split_examples(raw_splits, tokenizer, ("train",))["train"]
    prepared_aug = fb.prepare_rows(
        raw_aug["arith"] + raw_aug["date"], tokenizer)
    return original + prepared_aug, len(original), len(prepared_aug)


# --------------------------------------------------------------------------
# Round11 same-step teacher target hooks (do not edit frozen Round1)
# --------------------------------------------------------------------------

_R1_BUILD_MODEL = fb.build_model
_R1_COMPUTE_LOSS = fb.compute_loss


def round11_build_model(model_name: str, config: dict):
    """Build via frozen Round1; enforce teacher + residual 2-layer predictor."""
    if config.get("jepa_predictor_residual") is not True:
        raise ValueError(
            "Round11 requires jepa_predictor_residual=True, got "
            f"{config.get('jepa_predictor_residual')!r}")
    target = str(config.get("jepa_target", "state"))
    if model_name == "rolejepa_final" and target != "teacher":
        raise ValueError(
            f"Round11 / rolejepa_final requires jepa_target='teacher', "
            f"got {target!r}")
    if model_name == "rolejepa_final" and "jepa_predictor_layers" in config:
        layers = int(config.get("jepa_predictor_layers"))
        if layers != ROUND11_JEPA_PREDICTOR_LAYERS:
            raise ValueError(
                f"Round11 requires a 2-layer JEPA predictor, got layers="
                f"{layers}")
    model = _R1_BUILD_MODEL(model_name, config)
    if model_name == "rolejepa_final":
        if getattr(model, "jepa_target_mode", None) != "teacher":
            raise RuntimeError(
                "Round11 requires frozen Round1 same-step teacher mode")
        if not hasattr(model, "jepa_predictor"):
            raise RuntimeError("teacher target requires jepa_predictor")
        dim = int(model.dim)
        hidden = int(config.get("hidden", fb.DEFAULT_HIDDEN))
        model.jepa_predictor = torch.nn.Sequential(
            torch.nn.Linear(dim, hidden),
            torch.nn.GELU(),
            torch.nn.Linear(hidden, dim),
        )
        model.jepa_predictor_residual = True
    return model


def round11_compute_loss(model, batch: dict, device: torch.device,
                        use_latent: bool, dense_ce: bool = False,
                        sigreg_weight: float = fb.DEFAULT_SIGREG_WEIGHT,
                        jepa_weight: float = fb.DEFAULT_JEPA_WEIGHT,
                        jepa_aux_nonfinal_weight: float = (
                            ROUND11_JEPA_AUX_NONFINAL_WEIGHT)
                        ) -> tuple[torch.Tensor, dict]:
    """Same-step teacher loss (no shift) + residual 2-layer predictor + aux.

    Mirrors the frozen Round1 ``compute_loss`` exactly for CE/SIGReg and the
    same-step teacher target, with the single Round11 change: in teacher mode
    ``pred_valid = h_valid + model.jepa_predictor(h_valid)`` (residual
    2-layer predictor) is used for both the base MSE and auxiliary non-final
    MSE. For valid steps ``t`` of row ``i`` with per-step MSE
    ``m_t = mean_dim(pred - target)^2``,

        jepa_r11 = (sum_{valid t} m_t
                    + jepa_aux_nonfinal_weight * sum_{valid non-final t} m_t)
                   / N_valid_steps

    where valid steps are ``t < lengths[i]``, non-final valid steps are
    ``t < lengths[i] - 1`` (padded steps excluded), targets are same-step
    teacher latents (detached, no shift), and the denominator is the
    unweighted valid-step count. Computed as ``base + aux_w * aux`` where
    ``base = F.mse_loss(pred_valid, target_valid)`` so 1-step date-only
    batches / zero-weight cases are bitwise identical to the residual base.
    """
    mode = getattr(model, "jepa_target_mode", "state")
    if mode == "teacher_next":
        raise RuntimeError(
            "Round11 forbids the shifted next-step teacher target")
    if (use_latent and getattr(model, "use_latent", True)
            and mode == "teacher"
            and getattr(model, "jepa_predictor_residual", None) is not True):
        raise RuntimeError(
            "Round11 requires residual JEPA predictor "
            "(jepa_predictor_residual=True)")
    prompt_ids = batch["prompt_ids"].to(device)
    prompt_mask = batch["prompt_mask"].to(device)
    step_ids = batch["step_ids"].to(device)
    step_mask = batch["step_mask"].to(device)
    result_ids = batch["result_ids"].to(device)
    result_mask = batch["result_mask"].to(device)
    lengths = batch["lengths"].to(device)
    batch_size, steps = step_ids.shape[:2]
    h_seq = model.rollout(prompt_ids, prompt_mask, step_ids, step_mask)
    valid_steps = (torch.arange(steps, device=device).unsqueeze(0)
                   < lengths.unsqueeze(1))
    if dense_ce:
        h_valid_steps = h_seq[valid_steps]
        tids = result_ids[valid_steps]
        mask = result_mask[valid_steps] > 0.5
        logits = model.decode_logits(h_valid_steps, tids)
        ce = F.cross_entropy(logits[mask], tids[mask])
    else:
        rows = torch.arange(batch_size, device=device)
        last = lengths - 1
        h_final = h_seq[rows, last]
        final_ids = result_ids[rows, last]
        final_mask = result_mask[rows, last]
        logits = model.decode_logits(h_final, final_ids)
        mask = final_mask > 0.5
        ce = F.cross_entropy(logits[mask], final_ids[mask])
    total = ce
    parts = {"ce": float(ce.detach())}
    if use_latent:
        h_valid = h_seq[valid_steps]
        if mode == "token":
            tids = result_ids[valid_steps]
            tmask = (result_mask[valid_steps] > 0.5) & (tids != fb.EOS_ID)
            emb = model.encoder.tok(tids)
            denom = tmask.to(emb.dtype).sum(dim=1, keepdim=True).clamp(min=1)
            target_valid = (
                (emb * tmask.to(emb.dtype).unsqueeze(-1)).sum(dim=1)
                / denom).detach()
            jepa = F.mse_loss(h_valid, target_valid)
        elif mode in ("teacher", "teacher_direct"):
            if "teacher_latents" not in batch:
                raise RuntimeError("teacher_latents missing from batch")
            target_all = batch["teacher_latents"].to(device)
            if target_all.shape[-1] != model.dim:
                raise RuntimeError(
                    "teacher latents missing or wrong dim for teacher target")
            target_valid = target_all[valid_steps].detach()
            if mode == "teacher":
                pred_valid = h_valid + model.jepa_predictor(h_valid)
                jepa = F.mse_loss(pred_valid, target_valid)
                aux_weight = float(jepa_aux_nonfinal_weight)
                if aux_weight != 0.0:
                    positions = torch.arange(steps, device=device).unsqueeze(0)
                    nonfinal_steps = valid_steps & (
                        positions < (lengths - 1).unsqueeze(1))
                    nonfinal_valid = nonfinal_steps[valid_steps]
                    if bool(nonfinal_valid.any()):
                        n_valid = int(h_valid.shape[0])
                        latent_dim = int(h_valid.shape[-1])
                        aux_sum = F.mse_loss(
                            pred_valid[nonfinal_valid],
                            target_valid[nonfinal_valid],
                            reduction="sum")
                        aux = aux_sum / float(n_valid * latent_dim)
                        jepa = jepa + aux_weight * aux
            else:
                jepa = F.mse_loss(h_valid, target_valid)
        else:
            step_values = batch["step_values"].to(device)
            target_all = model.target_latents(step_values)
            target_valid = target_all[valid_steps].detach()
            jepa = F.mse_loss(h_valid, target_valid)
        sig = fb.sigreg(h_valid)
        total = ce + float(jepa_weight) * jepa + float(sigreg_weight) * sig
        parts["jepa"] = float(jepa.detach())
        parts["sigreg"] = float(sig.detach())
    return total, parts


@contextmanager
def round11_r1_hooks():
    """Monkeypatch Round1 build_model/compute_loss during train_model only."""
    orig_build = fb.build_model
    orig_loss = fb.compute_loss
    fb.build_model = round11_build_model
    fb.compute_loss = round11_compute_loss
    try:
        yield
    finally:
        fb.build_model = orig_build
        fb.compute_loss = orig_loss


def config_from_args(args) -> dict:
    config = fb.default_config(args)
    if int(args.steps) > 0:
        config["steps"] = int(args.steps)
    if str(config.get("jepa_target")) != ROUND11_JEPA_TARGET:
        raise SystemExit(
            f"round11 jepa_target must be {ROUND11_JEPA_TARGET!r}, "
            f"got {config.get('jepa_target')!r}")
    aux_weight = float(args.jepa_aux_nonfinal_weight)
    if aux_weight != ROUND11_JEPA_AUX_NONFINAL_WEIGHT:
        raise SystemExit(
            f"round11 jepa_aux_nonfinal_weight must be "
            f"{ROUND11_JEPA_AUX_NONFINAL_WEIGHT!r}, got {aux_weight!r}")
    residual_raw = getattr(args, "jepa_predictor_residual", None)
    if isinstance(residual_raw, bool):
        residual = residual_raw
    elif isinstance(residual_raw, str) and residual_raw.strip().lower() in (
            "true", "false"):
        residual = residual_raw.strip().lower() == "true"
    else:
        residual = None
    if residual is not ROUND11_JEPA_PREDICTOR_RESIDUAL:
        raise SystemExit(
            f"round11 jepa_predictor_residual must be "
            f"{ROUND11_JEPA_PREDICTOR_RESIDUAL!r}, got {residual_raw!r}")
    if hasattr(args, "jepa_predictor_layers"):
        layers = int(args.jepa_predictor_layers)
        if layers != ROUND11_JEPA_PREDICTOR_LAYERS:
            raise SystemExit(
                f"round11 requires a 2-layer JEPA predictor, got layers="
                f"{layers!r}")
    # Frozen into the run JSON config; the hooked build_model/compute_loss use
    # the same frozen constants (train_model does not forward extra keys).
    config["jepa_aux_nonfinal_weight"] = aux_weight
    config["jepa_predictor_residual"] = residual
    return config


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=fb.MODELS, default="rolejepa_final")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--steps", type=int, default=ROUND11_STEPS)
    parser.add_argument("--batch", type=int, default=fb.DEFAULT_BATCH)
    parser.add_argument("--dim", type=int, default=ROUND11_DIM)
    parser.add_argument("--heads", type=int, default=fb.DEFAULT_HEADS)
    parser.add_argument("--layers", type=int, default=fb.DEFAULT_LAYERS)
    parser.add_argument("--ff", type=int, default=fb.DEFAULT_FF)
    parser.add_argument("--hidden", type=int, default=fb.DEFAULT_HIDDEN)
    parser.add_argument("--dec-hidden", type=int, default=fb.DEFAULT_DEC_HIDDEN)
    parser.add_argument("--max-seq", type=int, default=fb.DEFAULT_MAX_SEQ)
    parser.add_argument("--max-answer-tokens", type=int,
                        default=fb.DEFAULT_MAX_ANSWER_TOKENS)
    parser.add_argument("--lr", type=float, default=fb.DEFAULT_LR)
    parser.add_argument("--warmup-steps", type=int,
                        default=fb.DEFAULT_WARMUP_STEPS)
    parser.add_argument("--min-lr-ratio", type=float,
                        default=fb.DEFAULT_MIN_LR_RATIO)
    parser.add_argument("--weight-decay", type=float,
                        default=fb.DEFAULT_WEIGHT_DECAY)
    parser.add_argument("--grad-clip", type=float, default=fb.DEFAULT_GRAD_CLIP)
    parser.add_argument("--ema-decay", type=float, default=fb.DEFAULT_EMA_DECAY)
    parser.add_argument("--sigreg-weight", type=float,
                        default=fb.DEFAULT_SIGREG_WEIGHT)
    parser.add_argument("--jepa-weight", type=float,
                        default=fb.DEFAULT_JEPA_WEIGHT)
    parser.add_argument("--jepa-target", choices=JEPA_TARGET_CHOICES,
                        default=ROUND11_JEPA_TARGET)
    parser.add_argument("--jepa-aux-nonfinal-weight", type=float,
                        default=ROUND11_JEPA_AUX_NONFINAL_WEIGHT)
    parser.add_argument("--jepa-predictor-residual",
                        choices=("true", "false"), default="true")
    parser.add_argument("--teacher-latents", default="")
    parser.add_argument("--save-train-latents", default="")
    parser.add_argument("--save-model", default="")
    parser.add_argument("--no-tie-embeddings", dest="tie_embeddings",
                        action="store_false", default=fb.DEFAULT_TIE_EMBEDDINGS)
    parser.add_argument("--log-every", type=int, default=fb.DEFAULT_LOG_EVERY)
    parser.add_argument("--data-dir", default=str(fb.DATA_DIR))
    parser.add_argument("--eval-manifest", default=str(EVAL_MANIFEST_PATH))
    parser.add_argument("--aug-manifest", default=str(AUG_MANIFEST_PATH))
    parser.add_argument("--aug-arith", type=int, default=DEFAULT_AUG_ARITH)
    parser.add_argument("--aug-date", type=int, default=DEFAULT_AUG_DATE)
    parser.add_argument("--freeze-aug", action="store_true")
    parser.add_argument("--out", default="")
    parser.add_argument("--device", choices=("auto", "cpu", "cuda"),
                        default="auto")
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)

    data_dir = Path(args.data_dir)
    tokenizer = fb.load_tokenizer(data_dir)
    load_started = time.time()
    raw_splits, source_shas = fb.load_split_data(
        data_dir, tokenizer, expected_source_shas=fb.SOURCE_SHAS_EXPECTED)
    if args.freeze_aug:
        raw_aug = generate_raw_augmentation(
            raw_splits, n_arith=args.aug_arith, n_date=args.aug_date)
        manifest = augmentation_manifest(
            raw_aug, raw_splits, n_arith=args.aug_arith, n_date=args.aug_date)
        out_path = Path(args.aug_manifest)
        out_path.write_bytes(
            (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode("utf-8"))
        print(json.dumps(manifest, indent=2, sort_keys=True))
        return 0

    if args.aug_arith != DEFAULT_AUG_ARITH or \
            args.aug_date != DEFAULT_AUG_DATE:
        raise SystemExit(
            f"aug counts must be frozen {DEFAULT_AUG_ARITH}/"
            f"{DEFAULT_AUG_DATE}")
    aug_manifest_path = Path(args.aug_manifest)
    aug_manifest, aug_file_sha = load_aug_manifest(aug_manifest_path)
    if aug_file_sha != EXPECTED_AUG_MANIFEST_SHA:
        raise SystemExit(
            f"aug manifest sha {aug_file_sha} != frozen "
            f"{EXPECTED_AUG_MANIFEST_SHA}")
    if aug_manifest["arith_count"] != args.aug_arith or \
            aug_manifest["date_count"] != args.aug_date:
        raise SystemExit("aug counts differ from frozen manifest")
    raw_aug = generate_raw_augmentation(
        raw_splits, n_arith=args.aug_arith, n_date=args.aug_date)
    verify_augmentation(aug_manifest, raw_aug, raw_splits,
                        args.aug_arith, args.aug_date)
    config = config_from_args(args)
    if config["steps"] < 0 or config["batch"] < 2:
        raise SystemExit("steps must be >= 0 and batch >= 2")
    device = fb.resolve_device(args.device)
    if (args.model == "rolejepa_final"
            and args.jepa_target == "teacher"
            and not args.teacher_latents):
        raise SystemExit("--teacher-latents is required for teacher target")

    manifest_path = Path(args.eval_manifest)
    if not manifest_path.exists():
        raise SystemExit(f"E7 eval manifest missing: {manifest_path}")
    raw_manifest = manifest_path.read_bytes()
    # LF-normalized bytes so the frozen manifest pin is checkout-portable.
    manifest_sha = fb.sha256_bytes(raw_manifest.replace(b"\r\n", b"\n"))
    if manifest_sha != EXPECTED_E7_MANIFEST_SHA:
        raise SystemExit(
            f"E7 eval manifest sha {manifest_sha} != frozen "
            f"{EXPECTED_E7_MANIFEST_SHA}")
    try:
        manifest = json.loads(raw_manifest.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SystemExit(f"unreadable E7 eval manifest: {exc}")
    try:
        provenance = r11eval.verify_e7_manifest(
            manifest, data_dir, tokenizer=tokenizer,
            expected_manifest_sha=EXPECTED_E7_MANIFEST_SHA,
            expected_canonical_sha=EXPECTED_E7_CANONICAL_SHA)
    except ValueError as exc:
        raise SystemExit(f"E7 manifest verification failed: {exc}")
    eval_sha = provenance["canonical_eval_sha256"]
    if eval_sha != EXPECTED_E7_CANONICAL_SHA:
        raise SystemExit(f"eval sha {eval_sha} != frozen")
    eval_by_family = provenance["examples"]
    eval_examples = []
    for family in fb.FAMILIES:
        eval_examples.extend(eval_by_family[family])
    base_train, n_orig, n_aug = build_train_examples(
        raw_splits, tokenizer, raw_aug)
    train_examples = [dict(ex) for ex in base_train]
    if args.teacher_latents:
        fb.attach_teacher_latents(train_examples, args.teacher_latents)
    load_seconds = round(time.time() - load_started, 1)

    with round11_r1_hooks():
        model, params, trainable, elapsed, last_parts, train_log = (
            fb.train_model(
                args.model, args.seed, config, train_examples, tokenizer,
                device, log_every=int(args.log_every)))
    if args.save_train_latents:
        fb.save_train_latents(model, base_train, tokenizer, device,
                              args.save_train_latents)
    if args.save_model:
        fb.save_model_checkpoint(model, args.model, args.seed, config,
                                 args.save_model)
    report = fb.evaluate_examples(
        model, args.model, eval_examples, tokenizer, device,
        batch_size=config["eval_batch"],
        max_new_tokens=config["max_answer_tokens"],
        collect_collapse=(args.model != "tokenlm"))
    out = {
        "round": ROUND11_ROUND,
        "model": args.model,
        "seed": args.seed,
        **config,
        "diagnostic": False,
        "frozen_eval": True,
        "eval_split": "eval",
        "split_version": r11eval.E7_SPLIT_VERSION,
        "split_seed": r11eval.E7_SEED,
        "eval_sha256": eval_sha,
        "eval_canonical_sha256": eval_sha,
        "eval_manifest": EVAL_MANIFEST_REL,
        "eval_manifest_sha256": manifest_sha,
        "input_shas": source_shas,
        "tokenizer_sha256": source_shas["tokenizer"],
        "params": params,
        "trainable": trainable,
        "param_breakdown": fb.param_breakdown(model),
        "device": str(device),
        "load_seconds": load_seconds,
        "seconds": elapsed,
        "saved_train_latents_sha256": (
            fb.sha256_bytes(Path(args.save_train_latents).read_bytes())
            if args.save_train_latents else ""),
        "teacher_latents_sha256": (
            fb.sha256_bytes(Path(args.teacher_latents).read_bytes())
            if args.teacher_latents else ""),
        "saved_model_sha256": (
            fb.sha256_bytes(Path(args.save_model).read_bytes())
            if args.save_model else ""),
        "train_log": train_log,
        "last_loss_parts": last_parts,
        "augmentation": {
            "version": AUG_VERSION,
            "manifest_sha256": aug_file_sha,
            "canonical_sha256": aug_manifest["canonical_sha256"],
            "rows_sha256": aug_manifest["rows_sha256"],
            "original_train_rows": n_orig,
            "augmented_rows": n_aug,
            "total_train_rows": n_orig + n_aug,
            "arith_rows": sum(1 for ex in base_train
                              if ex["skill"] == "arith"),
            "date_rows": sum(1 for ex in base_train
                             if ex["skill"] == "date"),
            "arith_std_rows": ARITH_STD_PER_TEMPLATE * len(ARITH_TEMPLATES),
            "arith_ext_rows": ARITH_EXT_PER_TEMPLATE * len(ARITH_TEMPLATES),
            "date_template_rows": dict(DATE_TEMPLATE_QUOTAS),
        },
        **report,
    }
    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(
            (json.dumps(out, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))
    print(json.dumps({
        "model": args.model, "seed": args.seed, "params": params,
        "seconds": elapsed,
        "exact": {f: report["families"][f]["exact_rate"]
                  for f in fb.FAMILIES},
        "extraction": {f: report["families"][f]["extraction_rate"]
                       for f in fb.FAMILIES},
        "jepa_target": config["jepa_target"],
        "jepa_aux_nonfinal_weight": config["jepa_aux_nonfinal_weight"],
        "jepa_predictor_residual": config["jepa_predictor_residual"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
