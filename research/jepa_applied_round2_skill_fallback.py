"""Applied Round2: train-only template augmentation for latent skill fallback.

Reuses the frozen Round1 model/eval code (`jepa_applied_round1_skill_fallback`)
and frozen Round1 eval manifest, but trains on the original frozen train split
PLUS deterministic train-only synthetic rows generated from the v24 template
generator (fresh prompts; excludes every original source prompt so dev/eval
prompts can never enter training).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
import time
from pathlib import Path

import torch

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import jepa_applied_round1_skill_fallback as fb  # noqa: E402
import skill_acquisition_v24 as v24  # noqa: E402

AUG_VERSION = "skills_v24_train_aug_round2_v1"
AUG_ARITH_SEED = 4242
AUG_DATE_SEED = 4243
DEFAULT_AUG_ARITH = 6000
DEFAULT_AUG_DATE = 4000
# Train-only extra calendar dates (not in the frozen v24 prompt pool).
EXTRA_TRAIN_DATES = (
    "2025-01-15", "2025-02-26", "2025-03-11", "2025-04-22",
    "2025-05-07", "2025-06-18", "2025-07-30", "2025-08-12",
    "2025-09-23", "2025-10-05", "2025-11-16", "2025-12-28",
    "2027-01-09", "2027-02-20", "2027-03-04", "2027-04-15",
)
AUG_MANIFEST_PATH = HERE / "jepa_applied_round2_aug_manifest.json"
EVAL_MANIFEST_REL = "research/jepa_applied_round1_eval_manifest.json"
EXPECTED_EVAL_SHA = (
    "1d54792e24df5cfad3b76d8d9faf52b39de85275878b5ed67c08a626162e1624")
EXPECTED_EVAL_MANIFEST_SHA = (
    "aa30e93c863333f4fd1930af0d6d1134ce5e40455a73c11eda42f278f2a69dc2")


def _canonical_sha(payload) -> str:
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"),
                     ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def generate_raw_augmentation(raw_splits,
                              n_arith: int = DEFAULT_AUG_ARITH,
                              n_date: int = DEFAULT_AUG_DATE):
    """Deterministic fresh v24-template rows excluding all source prompts."""
    exclude = set()
    for split in ("train", "dev", "eval"):
        for family in fb.FAMILIES:
            for row in raw_splits[split][family]:
                exclude.add(fb.normalize_prompt(row["prompt"]))
    out = {"arith": [], "date": []}
    rng_a = random.Random(AUG_ARITH_SEED)
    while len(out["arith"]) < n_arith:
        template = rng_a.choice(("a1", "a2", "a3", "a4",
                                 "a5", "a6", "a7", "a8"))
        made = v24.arith_train(template, rng_a)
        if not made:
            continue
        prompt, trace, value = made
        norm = fb.normalize_prompt(prompt)
        if norm in exclude:
            continue
        exclude.add(norm)
        out["arith"].append({
            "id": f"arith-aug-{len(out['arith']):05d}",
            "skill": "arith", "prompt": prompt,
            "answer": f"{trace} Answer: {value}",
            "final": str(value), "template": template,
            "split": "train_aug"})
    rng_d = random.Random(AUG_DATE_SEED)
    date_pool = tuple(v24.TRAIN_DATES) + EXTRA_TRAIN_DATES
    while len(out["date"]) < n_date:
        template = rng_d.choice(("d1", "d2", "d3", "d4"))
        prompt, trace, answer = v24.date_prompt(
            template, rng_d, date_pool, False)
        norm = fb.normalize_prompt(prompt)
        if norm in exclude:
            continue
        exclude.add(norm)
        out["date"].append({
            "id": f"date-aug-{len(out['date']):05d}",
            "skill": "date", "prompt": prompt,
            "answer": f"{trace} Answer: {answer}",
            "final": answer, "template": template,
            "split": "train_aug"})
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
        "arith_seed": AUG_ARITH_SEED, "date_seed": AUG_DATE_SEED,
        "arith_count": n_arith, "date_count": n_date,
        "extra_dates": list(EXTRA_TRAIN_DATES),
        "rows": raw_aug,
    }
    counts = {f: {t: sum(1 for r in raw_aug[f] if r["template"] == t)
                  for t in sorted({r["template"] for r in raw_aug[f]})}
              for f in fb.FAMILIES}
    overlap = {f: sum(1 for r in raw_aug[f]
                      if fb.normalize_prompt(r["prompt"]) in all_source)
               for f in fb.FAMILIES}
    unique = {f: len({fb.normalize_prompt(r["prompt"]) for r in raw_aug[f]})
              for f in fb.FAMILIES}
    return {
        "version": AUG_VERSION,
        "arith_seed": AUG_ARITH_SEED,
        "date_seed": AUG_DATE_SEED,
        "arith_count": n_arith,
        "date_count": n_date,
        "source": "skill_acquisition_v24.arith_train/date_prompt; "
                  "prompt-only exclusion of all 4800 frozen source rows",
        "extra_dates": list(EXTRA_TRAIN_DATES),
        "canonical_sha256": _canonical_sha(canonical),
        "sha256": _canonical_sha(canonical),
        "template_counts": counts,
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


def load_aug_manifest(path: Path = AUG_MANIFEST_PATH) -> dict:
    raw = path.read_bytes()
    data = json.loads(raw.decode("utf-8"))
    if data.get("version") != AUG_VERSION:
        raise SystemExit(f"unexpected augmentation version {data.get('version')}")
    return data, hashlib.sha256(raw).hexdigest()


def verify_augmentation(manifest: dict, raw_aug, raw_splits,
                        n_arith: int, n_date: int) -> None:
    recomputed = augmentation_manifest(
        raw_aug, raw_splits, n_arith=n_arith, n_date=n_date)
    if recomputed["canonical_sha256"] != manifest["canonical_sha256"]:
        raise SystemExit(
            "augmentation canonical sha mismatch: "
            f"{recomputed['canonical_sha256']} != "
            f"{manifest['canonical_sha256']}")
    if recomputed["rows_sha256"] != manifest["rows_sha256"]:
        raise SystemExit("augmentation rows sha mismatch")
    for key in ("source_prompt_overlap", "dev_eval_prompt_overlap"):
        if any(recomputed[key].values()):
            raise SystemExit(f"augmentation leakage detected: {key}")


def build_train_examples(raw_splits, tokenizer, raw_aug):
    original = fb.load_split_examples(raw_splits, tokenizer, ("train",))["train"]
    prepared_aug = fb.prepare_rows(
        raw_aug["arith"] + raw_aug["date"], tokenizer)
    return original + prepared_aug, len(original), len(prepared_aug)


def config_from_args(args) -> dict:
    config = fb.default_config(args)
    if int(args.steps) > 0:
        config["steps"] = int(args.steps)
    return config


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=fb.MODELS, default="rolejepa_final")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--steps", type=int, default=fb.DEFAULT_STEPS)
    parser.add_argument("--batch", type=int, default=fb.DEFAULT_BATCH)
    parser.add_argument("--dim", type=int, default=fb.DEFAULT_DIM)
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
    parser.add_argument("--jepa-target", choices=("state", "token", "teacher",
                                                   "teacher_direct"),
                        default=fb.DEFAULT_JEPA_TARGET)
    parser.add_argument("--teacher-latents", default="")
    parser.add_argument("--save-train-latents", default="")
    parser.add_argument("--save-model", default="")
    parser.add_argument("--no-tie-embeddings", dest="tie_embeddings",
                        action="store_false", default=fb.DEFAULT_TIE_EMBEDDINGS)
    parser.add_argument("--log-every", type=int, default=fb.DEFAULT_LOG_EVERY)
    parser.add_argument("--data-dir", default=str(fb.DATA_DIR))
    parser.add_argument("--eval-manifest",
                        default=str(HERE / "jepa_applied_round1_eval_manifest.json"))
    parser.add_argument("--aug-manifest", default=str(AUG_MANIFEST_PATH))
    parser.add_argument("--aug-arith", type=int, default=DEFAULT_AUG_ARITH)
    parser.add_argument("--aug-date", type=int, default=DEFAULT_AUG_DATE)
    parser.add_argument("--freeze-aug", action="store_true")
    parser.add_argument("--out", default="")
    parser.add_argument("--device", choices=("auto", "cpu", "cuda"),
                        default="auto")
    args = parser.parse_args(argv)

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

    aug_manifest, aug_file_sha = load_aug_manifest(Path(args.aug_manifest))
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
            and args.jepa_target in ("teacher", "teacher_direct")
            and not args.teacher_latents):
        raise SystemExit("--teacher-latents is required for teacher target")

    manifest_path = Path(args.eval_manifest)
    if not manifest_path.exists():
        manifest_path = fb.EVAL_MANIFEST_PATH
    manifest = fb.load_eval_manifest(manifest_path)
    manifest_sha = fb.sha256_bytes(manifest_path.read_bytes())
    if manifest_sha != EXPECTED_EVAL_MANIFEST_SHA:
        raise SystemExit(f"eval manifest sha {manifest_sha} != frozen")
    _, _, eval_by_family = fb.verify_manifest_against_data(manifest, data_dir)
    eval_sha = fb.canonical_eval_sha(eval_by_family)
    if eval_sha != EXPECTED_EVAL_SHA:
        raise SystemExit(f"eval sha {eval_sha} != frozen")
    eval_examples = []
    for family in fb.FAMILIES:
        eval_examples.extend(eval_by_family[family])
    base_train, n_orig, n_aug = build_train_examples(
        raw_splits, tokenizer, raw_aug)
    train_examples = [dict(ex) for ex in base_train]
    if args.teacher_latents:
        fb.attach_teacher_latents(train_examples, args.teacher_latents)
    load_seconds = round(time.time() - load_started, 1)

    model, params, trainable, elapsed, last_parts, train_log = fb.train_model(
        args.model, args.seed, config, train_examples, tokenizer, device,
        log_every=int(args.log_every))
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
        "round": 1,
        "model": args.model,
        "seed": args.seed,
        **config,
        "diagnostic": False,
        "frozen_eval": True,
        "eval_split": "eval",
        "split_version": fb.SPLIT_VERSION,
        "split_seed": fb.SPLIT_SEED,
        "eval_sha256": eval_sha,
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
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
