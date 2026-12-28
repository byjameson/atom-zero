"""Round16: multi-family arith+date real-token executor with dense-teacher
latent JEPA targets.

Round16 tests whether the Round14/15 dense-teacher latent JEPA effect
generalizes across TWO generated families (arith + date) on truly fresh data
(seed 1616, 6000 unique rows per family, split seed 16). It keeps the same
architecture, hyperparameters and gates, with JEPA latent targets from a
frozen dense-CE teacher (rolece_dense) trained on the same mixed train split
only:
  * rolece_dense: dense per-step result-token CE anchor; saves per-step hidden
    states for every train example (train-only teacher latents).
  * rolejepa_final: final-answer token CE only + predictor MLP MSE to the
    frozen per-step dense-teacher hidden states for all valid steps + 0.1
    SIGReg.
  * rolece_final: identical architecture; final-answer CE only (no JEPA).
  * tokenlm: matched causal token transformer; final-answer CE only.
Fresh generator source SHAs and frozen eval manifest/SHA bound before runs;
no skills_v24 data/mix/holdout files are opened.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
import random
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "research"))

import torch  # noqa: E402
import torch.nn as nn  # noqa: E402
import torch.nn.functional as F  # noqa: E402
from tokenizers import Tokenizer  # noqa: E402

from atomzero.jepa import (  # noqa: E402
    StepEncoder, collapse_metrics, ema_update, sigreg)
from atomzero.transformer import Block  # noqa: E402
from eval_skill_trace import extract_final, extract_ok, score  # noqa: E402
from skill_acquisition_v24 import (  # noqa: E402
    HOLDOUT_DATES as _HOLDOUT_DATES,
    TRAIN_DATES as _TRAIN_DATES,
    arith_train as _generate_arith_attempt,
    date_prompt as _generate_date_attempt,
)

DATA_DIR = ROOT / "data"
SKILLS_REL = Path("skills_v24")
TOKENIZER_REL = Path("chat_en_bpe8k.json")
EVAL_MANIFEST_REL = "research/jepa_round16_eval_manifest.json"
EVAL_MANIFEST_PATH = ROOT / "research" / "jepa_round16_eval_manifest.json"

FAMILIES = ("arith", "date")
MODELS = ("rolejepa_final", "rolece_final", "rolece_dense", "tokenlm")
SEEDS = (0, 1, 2)
SPLITS = ("train", "dev", "eval")

TOKENIZER_SHA256 = (
    "158f9fc22d37f895f98042cd721dd7bd83a35fbe9f17f426da28569be1ff2339")
GENERATOR_REL = "research/skill_acquisition_v24.py"
GENERATOR_SCRIPT_SHA256 = (
    "388b64bf0a2b7c07e05a087466c39509eb5d0c85954c6e7f3d50de6d82d8f462")
GEN_SOURCE_ROWS_PER_FAMILY = 6000
GEN_SOURCE_ROWS = 2 * GEN_SOURCE_ROWS_PER_FAMILY
GEN_SEED = 1616
GEN_TEMPLATES = ("a1", "a2", "a3", "a4", "a5", "a6", "a7", "a8")
GEN_DATE_TEMPLATES = ("d1", "d2", "d3", "d4")
GEN_MAX_FACTOR = 9
# Raw TRAIN_DATES (12 dates) x d1-d4 yields at most 3240 unique prompts
# (2*12*119 day prompts + 2*12*16 week prompts), fewer than the 6000 required
# unique date rows. Pilot calibration (see docs/JEPA_ROUND16_PREREG.md):
# natural full-range date rows are too hard for the dense anchor (dev exact
# .023 at 1000 steps, .199 at 3000, .348 at 6000), while same-month-only rows
# are learnable (.881 at 1000) but risk the rolece_final ceiling at longer
# training. Frozen calibration: train-domain pool = TRAIN_DATES month-days in
# 19 non-leap non-holdout years (228 dates, disjoint from HOLDOUT_DATES 2029),
# still generated via date_prompt(..., holdout=False), with a deterministic
# 4800 same-month + 1200 cross-month unique-row mixture (6000 unique rows).
DATE_POOL_YEARS = (
    2003, 2005, 2006, 2007, 2009, 2010, 2011, 2013, 2014, 2015,
    2017, 2018, 2019, 2021, 2022, 2023, 2025, 2026, 2027,
)
DATE_POOL_SIZE = len(DATE_POOL_YEARS) * len(_TRAIN_DATES)
DATE_SAME_MONTH_ROWS = 4800
DATE_CROSS_MONTH_ROWS = 1200
DATE_SAMPLE_FRACTION = 0.5
GENERATED_SOURCE_SHA256 = {
    "arith": "164e641975b11749d3a035def78e2ffa55fcb3785b28ee2836e02000cc58b6fe",
    "date": "c9bedcc003aa06b0ab9473a0d7ad78d1dd5fe053e992b8f111fd33a55c774d4a",
}
SOURCE_SHAS_EXPECTED = {
    "generator_script": GENERATOR_SCRIPT_SHA256,
    "generated_source_arith": GENERATED_SOURCE_SHA256["arith"],
    "generated_source_date": GENERATED_SOURCE_SHA256["date"],
    "tokenizer": TOKENIZER_SHA256,
}

SPLIT_VERSION = "skills_v24_generated_multifamily_stratified_v4"
SPLIT_SEED = 16
SPLIT_FRACTIONS = {"train": 0.70, "dev": 0.15, "eval": 0.15}

BASE_VOCAB = 8192
VOCAB_SIZE = 8193
VALUE_VOCAB = 128
MASK_TOKEN = "<mask>"
MASK_ID = 8192
PAD_ID = 0
BOS_ID = 1
EOS_ID = 2

# Frozen defaults are finalized after the train/dev pilot (see prereg).
# Pilot calibration raised steps 1000 -> 3000 for multi-family learnability
# (see docs/JEPA_ROUND16_PREREG.md); all other model hyperparameters match
# Round14/15 and tokenizer check keeps max_seq=128 / max_answer_tokens=12.
DEFAULT_STEPS = 3000
DEFAULT_BATCH = 64
DEFAULT_DIM = 96
DEFAULT_HEADS = 4
DEFAULT_LAYERS = 2
DEFAULT_FF = 256
DEFAULT_HIDDEN = 256
DEFAULT_DEC_HIDDEN = 256
DEFAULT_MAX_SEQ = 128
DEFAULT_MAX_ANSWER_TOKENS = 12
DEFAULT_LR = 2e-3
DEFAULT_WARMUP_STEPS = 100
DEFAULT_MIN_LR_RATIO = 0.05
DEFAULT_WEIGHT_DECAY = 0.01
DEFAULT_GRAD_CLIP = 1.0
DEFAULT_EMA_DECAY = 0.99
DEFAULT_SIGREG_WEIGHT = 0.1
DEFAULT_JEPA_WEIGHT = 2.0
DEFAULT_JEPA_TARGET = "teacher"
DEFAULT_TIE_EMBEDDINGS = True
DEFAULT_LOG_EVERY = 250
EVAL_BATCH = 64
TRAIN_SAMPLING = "all_families"
SCHEDULE = "warmup_cosine"

MASKING_SPEC = (
    "prompt unchanged; parses row['answer'] before '. Answer:'; arith splits "
    "on ';' into per-operation steps; date keeps one step block "
    "'Start <date>; <op> = <result>'; result span after last '=' replaced by "
    "<mask>; in arith steps after the first every standalone occurrence of "
    "the previous result in lhs replaced by <mask>; gold step strings (real "
    "results/operands) used only as dense/target labels; final target tokens "
    "= tokenize(final) + [EOS].")
STEP_SCHEMA = (
    "multi-family (Round16): arith answers = 'lhs; lhs. Answer: final' "
    "(2 steps, templates a1-a8, first-step multiplication operands <= 9); "
    "date answers = 'Start <date>; <op> = <result>. Answer: <iso date>' "
    "(1 step, templates d1-d4, train-domain date pool). Both families are "
    "trained mixed (half/half batches) and evaluated per family.")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def verify_file_sha(path: Path, expected_sha256: str) -> bytes:
    """Read ``path`` once and fail unless its SHA-256 matches."""
    raw = Path(path).read_bytes()
    actual = sha256_bytes(raw)
    if actual != expected_sha256:
        raise ValueError(
            f"SHA-256 mismatch for {path}: {actual} != {expected_sha256}")
    return raw


def read_skills_manifest(data_dir: Path) -> tuple[dict, str]:
    path = Path(data_dir) / SKILLS_REL / "manifest.json"
    raw = path.read_bytes()
    manifest = json.loads(raw.decode("utf-8"))
    if not isinstance(manifest, dict):
        raise ValueError(f"invalid skills manifest: {path}")
    return manifest, sha256_bytes(raw)


def load_verified_rows(data_dir: Path, manifest: dict,
                       key: str) -> tuple[list[dict], str]:
    if key not in manifest:
        raise ValueError(f"manifest missing key {key}")
    entry = manifest[key]
    expected = entry.get("sha256")
    if not expected:
        raise ValueError(f"manifest entry {key} has no sha256")
    path = Path(data_dir) / SKILLS_REL / f"{key}.jsonl"
    raw = verify_file_sha(path, expected)
    rows = [json.loads(line) for line in raw.decode("utf-8").splitlines()
            if line.strip()]
    if "rows" in entry and len(rows) != int(entry["rows"]):
        raise ValueError(
            f"{key}: {len(rows)} rows != manifest {entry['rows']}")
    return rows, expected


def load_tokenizer(data_dir: Path,
                   expected_sha256: str = TOKENIZER_SHA256) -> Tokenizer:
    path = Path(data_dir) / TOKENIZER_REL
    raw = verify_file_sha(path, expected_sha256)
    tokenizer = Tokenizer.from_str(raw.decode("utf-8"))
    if tokenizer.token_to_id(MASK_TOKEN) is None:
        tokenizer.add_special_tokens([MASK_TOKEN])
    if tokenizer.get_vocab_size() != VOCAB_SIZE:
        raise ValueError(
            f"unexpected vocab size {tokenizer.get_vocab_size()} != {VOCAB_SIZE}")
    checks = {
        MASK_TOKEN: MASK_ID,
        "<|user|>": PAD_ID,
        "<|assistant|>": BOS_ID,
        "<|end|>": EOS_ID,
    }
    for token, want in checks.items():
        got = tokenizer.token_to_id(token)
        if got != want:
            raise ValueError(f"token {token!r} id {got} != {want}")
    return tokenizer


def tokenizer_meta() -> dict:
    return {
        "path": "data/chat_en_bpe8k.json",
        "sha256": TOKENIZER_SHA256,
        "base_vocab": BASE_VOCAB,
        "vocab": VOCAB_SIZE,
        "mask_token": MASK_TOKEN,
        "mask_token_id": MASK_ID,
        "pad_token_id": PAD_ID,
        "bos_token_id": BOS_ID,
        "eos_token_id": EOS_ID,
        "separator": "newline token ids from tokenizer.encode('\\n').ids",
    }


def stream_sep_ids(tokenizer: Tokenizer) -> list[int]:
    return list(tokenizer.encode("\n").ids)


def normalize_prompt(text: str) -> str:
    return " ".join((text or "").lower().split())


def parse_trace(row: dict, tokenizer: Tokenizer) -> dict:
    """Parse one skills_v24 row into masked input tokens and gold targets."""
    skill = row.get("skill")
    if skill not in FAMILIES:
        raise ValueError(f"unknown skill {skill!r} in row {row.get('id')}")
    answer = (row.get("answer") or "").strip()
    suffix = list(re.finditer(r"\.\s*Answer:\s*(.*)$", answer,
                              flags=re.IGNORECASE))
    if suffix:
        last = suffix[-1]
        body = answer[:last.start()].strip()
        answer_final = last.group(1).strip()
    else:
        marker = re.search(r"(?:^|\s)Answer:\s*(.*)$", answer,
                           flags=re.IGNORECASE)
        if marker:
            body = answer[:marker.start()].strip()
            answer_final = marker.group(1).strip()
        else:
            body = answer
            answer_final = str(row.get("final", "")).strip()

    if skill == "arith":
        raw_steps = [part.strip() for part in body.split(";") if part.strip()]
    else:  # date: one step block (Start <date>; op = result)
        raw_steps = [body.strip()] if body.strip() else []
    if not raw_steps:
        raise ValueError(f"no steps in row {row.get('id')}")

    lhs_list, result_list = [], []
    masked_steps, gold_steps, result_ids = [], [], []
    for index, raw_step in enumerate(raw_steps):
        if raw_step.count("=") != 1:
            raise ValueError(
                f"step {index} in row {row.get('id')} has unexpected '=': "
                f"{raw_step!r}")
        lhs, result = raw_step.split("=", 1)
        lhs, result = lhs.strip(), result.strip()
        if not lhs or not result:
            raise ValueError(
                f"empty lhs/result in row {row.get('id')}: {raw_step!r}")
        masked_lhs = lhs
        if index > 0:
            prev_result = result_list[index - 1]
            pattern = re.compile(
                r"(?<!\d)" + re.escape(prev_result) + r"(?!\d)")
            masked_lhs, count = pattern.subn(MASK_TOKEN, lhs)
            if skill == "arith" and count < 1:
                raise ValueError(
                    f"carried result {prev_result!r} not found in row "
                    f"{row.get('id')} lhs {lhs!r}")
            masked_lhs = masked_lhs.strip()
        masked_step = f"{masked_lhs} = {MASK_TOKEN}"
        gold_step = f"{lhs} = {result}"
        masked_ids = tokenizer.encode(masked_step).ids
        if MASK_ID not in masked_ids:
            raise ValueError(
                f"mask token missing from encoded step {masked_step!r}")
        gold_ids = tokenizer.encode(gold_step).ids
        if MASK_ID in gold_ids:
            raise ValueError(f"unexpected mask in gold step {gold_step!r}")
        step_result_ids = tokenizer.encode(result).ids + [EOS_ID]
        lhs_list.append(lhs)
        result_list.append(result)
        masked_steps.append(masked_step)
        gold_steps.append(gold_step)
        result_ids.append(step_result_ids)

    final = str(row.get("final", result_list[-1])).strip()
    if answer_final and answer_final != result_list[-1]:
        raise ValueError(
            f"row {row.get('id')}: answer suffix {answer_final!r} != "
            f"last result {result_list[-1]!r}")
    if final != result_list[-1]:
        raise ValueError(
            f"row {row.get('id')}: final {final!r} != last result "
            f"{result_list[-1]!r}")

    final_ids = tokenizer.encode(final).ids + [EOS_ID]
    if final_ids != result_ids[-1]:
        raise ValueError(f"row {row.get('id')}: final token mismatch")

    check = row.get("check")
    if check is None:
        check = {
            "kind": "integer" if skill == "arith" else "iso_date",
            "value": int(final) if skill == "arith" else final,
        }
    return {
        "id": row.get("id", ""),
        "skill": skill,
        "template": row.get("template", ""),
        "prompt": row["prompt"],
        "answer": row["answer"],
        "final": final,
        "check": {"kind": check["kind"], "value": check["value"]},
        "steps_lhs": lhs_list,
        "step_results": result_list,
        "masked_steps": masked_steps,
        "gold_steps": gold_steps,
        "prompt_ids": list(tokenizer.encode(row["prompt"]).ids),
        "step_masked_ids": [list(tokenizer.encode(s).ids)
                            for s in masked_steps],
        "step_gold_ids": [list(tokenizer.encode(s).ids) for s in gold_steps],
        "step_result_ids": result_ids,
        "step_result_values": [
            int(r) if skill == "arith" else 0 for r in result_list],
        "final_ids": final_ids,
    }


def prepare_rows(rows: list[dict], tokenizer: Tokenizer) -> list[dict]:
    return [parse_trace(row, tokenizer) for row in rows]


# --------------------------------------------------------------------------
# Deterministic train-only stratified split (70/15/15)
# --------------------------------------------------------------------------

def _split_targets(n: int) -> dict[str, int]:
    dev = (int(n) * 15) // 100
    eval_ = (int(n) * 15) // 100
    train = int(n) - dev - eval_
    return {"train": train, "dev": dev, "eval": eval_}


def split_stratum(row: dict, tokenizer: Tokenizer, family: str) -> str:
    """Stratum key per family/template: arith (tpl, steps); date (tpl)."""
    template = str(row.get("template", ""))
    if family == "arith":
        answer = (row.get("answer") or "").strip()
        body = re.split(r"\.\s*Answer:", answer, maxsplit=1,
                        flags=re.IGNORECASE)[0]
        n_steps = len([part for part in body.split(";") if part.strip()])
        return f"{template}|steps={n_steps}"
    if family == "date":
        return template
    raise ValueError(f"unknown family {family!r}")


def _allocate_stratum_quotas(sizes: dict[str, int],
                             totals: dict[str, int]) -> dict[str, dict[str, int]]:
    """Deterministic quota allocation: dev/eval Hamilton + train residual."""
    keys = sorted(sizes)
    total = sum(sizes.values())
    if total != sum(int(totals[s]) for s in SPLITS):
        raise ValueError("split totals do not sum to stratum total")
    quotas = {split: {key: 0 for key in keys} for split in SPLITS}
    allocated = {key: 0 for key in keys}
    for split in ("dev", "eval"):
        target = int(totals[split])
        frac = {}
        for key in keys:
            cap = sizes[key] - allocated[key]
            ideal = sizes[key] * target / total if total else 0.0
            base = min(int(ideal), cap)
            quotas[split][key] = base
            frac[key] = ideal - int(ideal)
            allocated[key] += base
        remaining = target - sum(quotas[split].values())
        while remaining > 0:
            candidates = [key for key in keys
                          if allocated[key] < sizes[key]]
            if not candidates:
                raise RuntimeError("cannot allocate split quotas")
            candidates.sort(key=lambda key: (-frac[key], key))
            chosen = candidates[0]
            quotas[split][chosen] += 1
            allocated[chosen] += 1
            frac[chosen] -= 1.0
            remaining -= 1
        if remaining < 0:
            raise RuntimeError("over-allocated split quotas")
    for key in keys:
        quotas["train"][key] = sizes[key] - allocated[key]
    if sum(quotas["train"].values()) != int(totals["train"]):
        raise RuntimeError("train residual quota mismatch")
    return quotas


def split_rows(rows_by_family: dict[str, list[dict]], tokenizer: Tokenizer,
               seed: int = SPLIT_SEED) -> dict[str, dict[str, list[dict]]]:
    """Deterministically split source train rows per family into train/dev/eval."""
    raw_splits = {split: {family: [] for family in FAMILIES}
                  for split in SPLITS}
    for family in FAMILIES:
        rows = rows_by_family[family]
        strata: dict[str, list[tuple[str, str, dict]]] = {}
        for row in rows:
            key = split_stratum(row, tokenizer, family)
            digest = sha256_bytes(
                f"{SPLIT_VERSION}:{seed}:{family}:{row.get('id', '')}:"
                f"{normalize_prompt(row.get('prompt', ''))}".encode("utf-8"))
            strata.setdefault(key, []).append(
                (digest, str(row.get("id", "")), row))
        sizes = {key: len(values) for key, values in strata.items()}
        totals = _split_targets(len(rows))
        quotas = _allocate_stratum_quotas(sizes, totals)
        for key in sorted(strata):
            ordered = sorted(strata[key], key=lambda item: (item[0], item[1]))
            dev_n = quotas["dev"][key]
            eval_n = quotas["eval"][key]
            if dev_n + eval_n > len(ordered):
                raise RuntimeError("stratum quota exceeds stratum size")
            raw_splits["dev"][family].extend(
                row for _, _, row in ordered[:dev_n])
            raw_splits["eval"][family].extend(
                row for _, _, row in ordered[dev_n:dev_n + eval_n])
            raw_splits["train"][family].extend(
                row for _, _, row in ordered[dev_n + eval_n:])
    return raw_splits


def template_counts(rows: list[dict]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for row in rows:
        template = row.get("template", "")
        counts[template] = counts.get(template, 0) + 1
    return dict(sorted(counts.items()))


def _stratum_counts(rows: list[dict], tokenizer: Tokenizer,
                    family: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    for row in rows:
        key = split_stratum(row, tokenizer, family)
        counts[key] = counts.get(key, 0) + 1
    return dict(sorted(counts.items()))


def _step_count(row: dict, family: str) -> int:
    if family == "date":
        return 1
    body = re.split(r"\.\s*Answer:", (row.get("answer") or "").strip(),
                    maxsplit=1, flags=re.IGNORECASE)[0]
    return len([part for part in body.split(";") if part.strip()])


def split_audit(raw_splits: dict[str, dict[str, list[dict]]],
                rows_by_family: dict[str, list[dict]],
                tokenizer: Tokenizer) -> dict:
    """Audit counts, strata coverage, prompt disjointness, distributions."""
    family_counts = {}
    template_map = {}
    strata_map = {}
    unique_prompts = {}
    overlaps = {}
    id_overlaps = {}
    all_sets = {split: set() for split in SPLITS}
    all_ids = {split: set() for split in SPLITS}
    total_overlap = 0
    total_id_overlap = 0
    for family in FAMILIES:
        family_counts[family] = {}
        for split in SPLITS:
            rows = raw_splits[split][family]
            family_counts[family][split] = len(rows)
            template_map[f"{family}_{split}"] = template_counts(rows)
            strata_map[f"{family}_{split}"] = _stratum_counts(
                rows, tokenizer, family)
            prompts = {normalize_prompt(row["prompt"]) for row in rows}
            unique_prompts[f"{family}_{split}"] = len(prompts)
            all_sets[split].update(prompts)
            ids = {str(row.get("id", "")) for row in rows}
            all_ids[split].update(ids)
        for split in SPLITS:
            if family_counts[family][split] != len(
                    raw_splits[split][family]):
                raise ValueError("family count mismatch")
            want = _split_targets(len(rows_by_family[family]))[split]
            if family_counts[family][split] != want:
                raise ValueError(
                    f"{family} {split} count "
                    f"{family_counts[family][split]} != {want}")
        for a, b in (("train", "dev"), ("train", "eval"), ("dev", "eval")):
            pa = {normalize_prompt(row["prompt"])
                  for row in raw_splits[a][family]}
            pb = {normalize_prompt(row["prompt"])
                  for row in raw_splits[b][family]}
            overlap = len(pa & pb)
            overlaps[f"{family}_{a}_{b}"] = overlap
            ida = {str(row.get("id", "")) for row in raw_splits[a][family]}
            idb = {str(row.get("id", "")) for row in raw_splits[b][family]}
            id_overlaps[f"{family}_{a}_{b}"] = len(ida & idb)
    for a, b in (("train", "dev"), ("train", "eval"), ("dev", "eval")):
        overlap = len(all_sets[a] & all_sets[b])
        overlaps[f"all_{a}_{b}"] = overlap
        total_overlap += overlap
        id_ov = len(all_ids[a] & all_ids[b])
        id_overlaps[f"all_{a}_{b}"] = id_ov
        total_id_overlap += id_ov
    if any(value != 0 for value in overlaps.values()):
        raise ValueError(f"normalized prompt overlap: {overlaps}")
    if any(value != 0 for value in id_overlaps.values()):
        raise ValueError(f"id overlap: {id_overlaps}")
    union = all_sets["train"] | all_sets["dev"] | all_sets["eval"]
    pairwise_jaccard = {}
    for a, b in (("train", "dev"), ("train", "eval"), ("dev", "eval")):
        pair_union = all_sets[a] | all_sets[b]
        pairwise_jaccard[f"all_{a}_{b}"] = (
            round(len(all_sets[a] & all_sets[b]) / len(pair_union), 6)
            if pair_union else 0.0)
    # Distribution stats: step counts, date years, arith final token lengths.
    step_stats = {family: {} for family in FAMILIES}
    year_stats = {family: {} for family in FAMILIES}
    token_len_stats = {family: {} for family in FAMILIES}
    for family in FAMILIES:
        for split in SPLITS:
            rows = raw_splits[split][family]
            steps = {}
            for row in rows:
                count = str(_step_count(row, family))
                steps[count] = steps.get(count, 0) + 1
            step_stats[family][split] = dict(sorted(steps.items()))
            if family == "date":
                starts, results = {}, {}
                for row in rows:
                    match = re.search(r"\b(\d{4})-\d{2}-\d{2}\b",
                                      row.get("prompt", ""))
                    start_year = match.group(1) if match else "unknown"
                    result_year = str(row.get("final", ""))[:4]
                    starts[start_year] = starts.get(start_year, 0) + 1
                    results[result_year] = results.get(result_year, 0) + 1
                year_stats[family][split] = {
                    "start_years": dict(sorted(starts.items())),
                    "result_years": dict(sorted(results.items())),
                }
            lengths = {}
            for row in rows:
                count = len(tokenizer.encode(
                    str(row.get("final", "")).strip()).ids)
                lengths[str(count)] = lengths.get(str(count), 0) + 1
            token_len_stats[family][split] = dict(sorted(lengths.items()))
    # Stratum coverage: every source stratum present in every split, and each
    # split stratum quota within 1 of its proportional target.
    coverage = {}
    max_deviation = {}
    for family in FAMILIES:
        source_strata = _stratum_counts(rows_by_family[family], tokenizer,
                                        family)
        for split in SPLITS:
            want_keys = set(source_strata)
            got_keys = set(strata_map[f"{family}_{split}"])
            coverage[f"{family}_{split}"] = (
                want_keys == got_keys
                and all(strata_map[f"{family}_{split}"][key] > 0
                        for key in want_keys))
        deviations = []
        for split in SPLITS:
            target = _split_targets(len(rows_by_family[family]))[split]
            total = len(rows_by_family[family])
            for key, size in source_strata.items():
                ideal = size * target / total
                got = strata_map[f"{family}_{split}"].get(key, 0)
                deviations.append(abs(got - ideal))
        max_deviation[family] = round(max(deviations), 6)
    return {
        "split_version": SPLIT_VERSION,
        "split_seed": int(SPLIT_SEED),
        "fractions": dict(SPLIT_FRACTIONS),
        "family_counts": family_counts,
        "source_counts": {f"{family}_train": len(rows_by_family[family])
                          for family in FAMILIES},
        "normalized_prompt_overlap": int(total_overlap),
        "normalized_prompt_overlap_pairs": overlaps,
        "id_overlap": int(total_id_overlap),
        "id_overlap_pairs": id_overlaps,
        "unique_prompts": unique_prompts,
        "unique_prompt_total": len(union),
        "jaccard": (max(pairwise_jaccard.values())
                    if pairwise_jaccard else 0.0),
        "pairwise_jaccard": pairwise_jaccard,
        "templates": template_map,
        "strata": strata_map,
        "strata_coverage_matched": coverage,
        "strata_max_deviation": max_deviation,
        "step_counts": step_stats,
        "year_stats": year_stats,
        "final_token_len_stats": token_len_stats,
    }


# --------------------------------------------------------------------------
# Source loading and frozen eval manifest
# --------------------------------------------------------------------------

def _canonical_rows_sha(rows: list[dict]) -> str:
    text = "".join(
        json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n"
        for row in rows)
    return sha256_bytes(text.encode("utf-8"))


def date_train_pool() -> tuple[str, ...]:
    """Train-domain date pool: TRAIN_DATES month-days in 2025/2026/2027."""
    pool = []
    for year in DATE_POOL_YEARS:
        for base in _TRAIN_DATES:
            pool.append(f"{int(year):04d}-{base[5:]}")
    if len(pool) != DATE_POOL_SIZE or len(set(pool)) != len(pool):
        raise RuntimeError("date pool construction mismatch")
    if set(pool) & set(_HOLDOUT_DATES):
        raise RuntimeError("date pool overlaps holdout dates")
    return tuple(pool)


def generate_arith_rows(rows: int = GEN_SOURCE_ROWS_PER_FAMILY,
                        seed: int = GEN_SEED) -> list[dict]:
    """Deterministically generate unique real-token arith training rows."""
    rng = random.Random(int(seed))
    out: list[dict] = []
    seen: set[str] = set()
    while len(out) < int(rows):
        template = rng.choice(GEN_TEMPLATES)
        made = _generate_arith_attempt(template, rng)
        if not made:
            continue
        prompt, trace, value = made
        if GEN_MAX_FACTOR:
            match = re.match(r"^(\d+) x (\d+) =", trace)
            if (not match or int(match.group(1)) > GEN_MAX_FACTOR
                    or int(match.group(2)) > GEN_MAX_FACTOR):
                continue
        if prompt in seen:
            continue
        seen.add(prompt)
        out.append({
            "id": f"gen-arith-{len(out):05d}",
            "skill": "arith",
            "prompt": prompt,
            "answer": f"{trace} Answer: {value}",
            "final": str(value),
            "template": template,
            "check": {"kind": "integer", "value": int(value)},
            "split": "train",
        })
    return out


def _generate_date_stream(count: int, mode: str, seed: int,
                          pool: tuple[str, ...],
                          seen: set[str]) -> list[dict]:
    rng = random.Random(int(seed))
    out: list[dict] = []
    while len(out) < int(count):
        template = rng.choice(GEN_DATE_TEMPLATES)
        prompt, trace, answer = _generate_date_attempt(
            template, rng, pool, False)
        match = re.search(r"\b(\d{4})-(\d{2})-\d{2}\b", prompt)
        if not match:
            raise ValueError(f"no base date in date prompt {prompt!r}")
        same_month = answer[:7] == f"{match.group(1)}-{match.group(2)}"
        if mode == "same_month" and not same_month:
            continue
        if mode == "cross_month" and same_month:
            continue
        if prompt in seen:
            continue
        seen.add(prompt)
        out.append({
            "id": "",
            "skill": "date",
            "prompt": prompt,
            "answer": f"{trace} Answer: {answer}",
            "final": answer,
            "template": template,
            "check": {"kind": "iso_date", "value": answer},
            "split": "train",
        })
    return out


def generate_date_rows(rows: int = GEN_SOURCE_ROWS_PER_FAMILY,
                       seed: int = GEN_SEED) -> list[dict]:
    """Deterministically generate unique real-token date training rows."""
    if int(rows) != DATE_SAME_MONTH_ROWS + DATE_CROSS_MONTH_ROWS:
        raise ValueError("date row count must match frozen mixture")
    pool = date_train_pool()
    seen: set[str] = set()
    out = _generate_date_stream(
        DATE_SAME_MONTH_ROWS, "same_month", int(seed), pool, seen)
    out += _generate_date_stream(
        DATE_CROSS_MONTH_ROWS, "cross_month", int(seed) + 1, pool, seen)
    random.Random(int(seed) + 2).shuffle(out)
    for index, row in enumerate(out):
        row["id"] = f"gen-date-{index:05d}"
    return out


def generate_source_rows(seed: int = GEN_SEED) -> dict[str, list[dict]]:
    """Deterministically generate both families (one fresh RNG per family)."""
    return {
        "arith": generate_arith_rows(GEN_SOURCE_ROWS_PER_FAMILY, seed),
        "date": generate_date_rows(GEN_SOURCE_ROWS_PER_FAMILY, seed),
    }


def load_source_rows(data_dir: Path,
                     expected_source_shas: dict | None = None
                     ) -> tuple[dict[str, list[dict]], dict[str, str]]:
    """Verify generator/tokenizer sources and deterministically build rows.

    No skills_v24 data or holdout files are opened; rows come only from the
    pinned ``skill_acquisition_v24`` arith_train/date_prompt generators with
    fixed seed and the train-domain date pool.
    """
    generator_path = ROOT / GENERATOR_REL
    generator_raw = verify_file_sha(generator_path, GENERATOR_SCRIPT_SHA256)
    if expected_source_shas is not None:
        want = expected_source_shas.get("generator_script")
        if want != GENERATOR_SCRIPT_SHA256:
            raise ValueError(
                f"generator script SHA {GENERATOR_SCRIPT_SHA256} != {want}")
    rows_by_family = generate_source_rows()
    source_shas = {
        family: _canonical_rows_sha(rows_by_family[family])
        for family in FAMILIES
    }
    if expected_source_shas is not None:
        for family in FAMILIES:
            key = f"generated_source_{family}"
            want = expected_source_shas.get(key)
            if want != source_shas[family]:
                raise ValueError(
                    f"generated {family} source SHA {source_shas[family]} "
                    f"!= expected {want}")
    input_shas = {
        "generator_script": sha256_bytes(generator_raw),
        "generated_source_arith": source_shas["arith"],
        "generated_source_date": source_shas["date"],
        "tokenizer": TOKENIZER_SHA256,
    }
    return rows_by_family, input_shas


def load_split_data(data_dir: Path, tokenizer: Tokenizer,
                    expected_source_shas: dict | None = None,
                    seed: int = SPLIT_SEED
                    ) -> tuple[dict[str, dict[str, list[dict]]],
                               dict[str, str]]:
    rows_by_family, input_shas = load_source_rows(
        data_dir, expected_source_shas=expected_source_shas)
    raw_splits = split_rows(rows_by_family, tokenizer, seed=seed)
    return raw_splits, input_shas


def load_split_examples(raw_splits: dict[str, dict[str, list[dict]]],
                        tokenizer: Tokenizer,
                        splits_needed: tuple[str, ...]) -> dict[str, list[dict]]:
    out = {}
    for split in splits_needed:
        rows = []
        for family in FAMILIES:
            rows.extend(raw_splits[split].get(family, []))
        out[split] = prepare_rows(rows, tokenizer)
    return out


def canonical_eval_payload(eval_examples_by_family: dict) -> dict:
    families = {}
    for family in FAMILIES:
        rows = []
        for example in eval_examples_by_family[family]:
            rows.append({
                "id": example["id"],
                "template": example["template"],
                "prompt": example["prompt"],
                "answer": example["answer"],
                "final": example["final"],
                "check": example["check"],
                "prompt_ids": example["prompt_ids"],
                "step_masked_ids": example["step_masked_ids"],
                "step_gold_ids": example["step_gold_ids"],
                "step_result_ids": example["step_result_ids"],
                "step_result_values": example["step_result_values"],
                "final_ids": example["final_ids"],
            })
        families[family] = rows
    return {
        "version": 3,
        "split_version": SPLIT_VERSION,
        "split_seed": int(SPLIT_SEED),
        "mask_token_id": MASK_ID,
        "pad_token_id": PAD_ID,
        "bos_token_id": BOS_ID,
        "eos_token_id": EOS_ID,
        "masking_spec": MASKING_SPEC,
        "step_schema": STEP_SCHEMA,
        "families": families,
    }


def canonical_eval_sha(eval_examples_by_family: dict) -> str:
    payload = canonical_eval_payload(eval_examples_by_family)
    blob = json.dumps(payload, separators=(",", ":"), ensure_ascii=False,
                      sort_keys=True).encode("utf-8")
    return sha256_bytes(blob)


def eval_examples_from_raw(raw_splits: dict[str, dict[str, list[dict]]],
                           tokenizer: Tokenizer,
                           split: str = "eval") -> dict[str, list[dict]]:
    """Parse a split in canonical family/id order."""
    out = {}
    for family in FAMILIES:
        rows = sorted(raw_splits[split][family],
                      key=lambda row: str(row.get("id", "")))
        out[family] = prepare_rows(rows, tokenizer)
    return out


def build_eval_manifest(data_dir: Path,
                        expected_source_shas: dict | None = None,
                        seed: int = SPLIT_SEED) -> dict:
    """Build the frozen eval manifest from source train rows only."""
    data_dir = Path(data_dir)
    tokenizer = load_tokenizer(data_dir)
    rows_by_family, input_shas = load_source_rows(
        data_dir, expected_source_shas=expected_source_shas)
    raw_splits = split_rows(rows_by_family, tokenizer, seed=seed)
    audit = split_audit(raw_splits, rows_by_family, tokenizer)
    eval_by_family = eval_examples_from_raw(raw_splits, tokenizer, "eval")
    eval_sha = canonical_eval_sha(eval_by_family)
    counts = {
        f"{family}_source": len(rows_by_family[family])
        for family in FAMILIES
    }
    templates = {}
    for family in FAMILIES:
        for split in SPLITS:
            counts[f"{family}_{split}"] = len(raw_splits[split][family])
            templates[f"{family}_{split}"] = template_counts(
                raw_splits[split][family])
    manifest_input_shas = dict(input_shas)
    manifest_input_shas["tokenizer"] = TOKENIZER_SHA256
    return {
        "round": 16,
        "name": "jepa_round16_multifamily_arith_date_latent_jepa",
        "prereg": "docs/JEPA_ROUND16_PREREG.md",
        "data_dir": "data",
        "split_version": SPLIT_VERSION,
        "split_seed": int(seed),
        "split_fractions": dict(SPLIT_FRACTIONS),
        "holdout_usage": (
            "none: no skills_v24 data/mix/holdout file is opened; rows are "
            "generated deterministically by the pinned "
            "research/skill_acquisition_v24.py arith_train and date_prompt "
            f"generators with seed {GEN_SEED}, train-domain date pool "
            f"(TRAIN_DATES month-days in years {list(DATE_POOL_YEARS)}, "
            "holdout=False, disjoint from HOLDOUT_DATES), and split "
            f"{SPLIT_FRACTIONS}"),
        "generator": {
            "path": GENERATOR_REL,
            "sha256": GENERATOR_SCRIPT_SHA256,
            "seed": GEN_SEED,
            "rows_total": GEN_SOURCE_ROWS,
            "arith": {
                "function": "arith_train",
                "rows": GEN_SOURCE_ROWS_PER_FAMILY,
                "templates": list(GEN_TEMPLATES),
                "max_multiplication_factor": GEN_MAX_FACTOR,
            },
            "date": {
                "function": "date_prompt",
                "rows": GEN_SOURCE_ROWS_PER_FAMILY,
                "templates": list(GEN_DATE_TEMPLATES),
                "pool": (
                    "TRAIN_DATES month-days in "
                    + "/".join(str(year) for year in DATE_POOL_YEARS)),
                "pool_years": list(DATE_POOL_YEARS),
                "pool_size": DATE_POOL_SIZE,
                "holdout": False,
                "raw_train_dates_unique_prompt_cap": 3240,
                "calibration_mixture": {
                    "same_month_rows": DATE_SAME_MONTH_ROWS,
                    "cross_month_rows": DATE_CROSS_MONTH_ROWS,
                    "note": (
                        "pilot-calibrated date difficulty; see "
                        "docs/JEPA_ROUND16_PREREG.md"),
                },
            },
        },
        "input_shas": manifest_input_shas,
        "tokenizer": tokenizer_meta(),
        "counts": counts,
        "templates": templates,
        "strata": audit["strata"],
        "split_audit": audit,
        "masking_spec": MASKING_SPEC,
        "step_schema": STEP_SCHEMA,
        "eval_sha256": eval_sha,
    }


def freeze_eval_command(data_dir: Path, out_path: str) -> dict:
    manifest = build_eval_manifest(
        Path(data_dir), expected_source_shas=SOURCE_SHAS_EXPECTED)
    path = Path(out_path) if out_path else EVAL_MANIFEST_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"
    path.write_bytes(text.encode("utf-8"))
    print(json.dumps(manifest, indent=2, ensure_ascii=False), flush=True)
    return manifest


def load_eval_manifest(path: Path) -> dict:
    path = Path(path)
    manifest = json.loads(path.read_text(encoding="utf-8"))
    required = ("round", "split_version", "split_seed", "split_fractions",
                "eval_sha256", "input_shas", "counts", "templates",
                "split_audit", "tokenizer")
    for key in required:
        if key not in manifest:
            raise ValueError(f"eval manifest {path} missing {key}")
    if manifest.get("round") != 16:
        raise ValueError(f"eval manifest {path} round != 16")
    if manifest.get("split_version") != SPLIT_VERSION:
        raise ValueError(f"eval manifest {path} split_version mismatch")
    if int(manifest.get("split_seed")) != SPLIT_SEED:
        raise ValueError(f"eval manifest {path} split_seed mismatch")
    if manifest.get("split_fractions") != SPLIT_FRACTIONS:
        raise ValueError(f"eval manifest {path} split_fractions mismatch")
    return manifest


def verify_manifest_against_data(manifest: dict,
                                 data_dir: Path) -> tuple[dict, dict, dict]:
    """Verify frozen manifest SHAs/counts/eval tensor against source data."""
    data_dir = Path(data_dir)
    tokenizer = load_tokenizer(data_dir)
    raw_splits, input_shas = load_split_data(
        data_dir, tokenizer, expected_source_shas=SOURCE_SHAS_EXPECTED)
    actual_shas = dict(input_shas)
    manifest_shas = manifest.get("input_shas", {})
    for key, want in SOURCE_SHAS_EXPECTED.items():
        if manifest_shas.get(key) != want:
            raise ValueError(
                f"manifest input SHA {key}={manifest_shas.get(key)} != {want}")
    for key, want in actual_shas.items():
        if manifest_shas.get(key) != want:
            raise ValueError(
                f"input SHA mismatch for {key}: "
                f"{manifest_shas.get(key)} != {want}")
    counts = manifest.get("counts", {})
    for family in FAMILIES:
        for split in SPLITS:
            got = len(raw_splits[split][family])
            want = int(counts.get(f"{family}_{split}", -1))
            if got != want:
                raise ValueError(
                    f"{family}_{split} count {got} != manifest {want}")
        want = int(counts.get(f"{family}_source", -1))
        got = len(raw_splits["train"][family]) + len(
            raw_splits["dev"][family]) + len(raw_splits["eval"][family])
        if got != want:
            raise ValueError(f"{family}_source count {got} != manifest {want}")
    eval_by_family = eval_examples_from_raw(raw_splits, tokenizer, "eval")
    eval_sha = canonical_eval_sha(eval_by_family)
    if eval_sha != manifest.get("eval_sha256"):
        raise ValueError(
            f"eval SHA mismatch: computed {eval_sha} != manifest "
            f"{manifest.get('eval_sha256')}")
    tokenizer_meta_manifest = manifest.get("tokenizer", {})
    if tokenizer_meta_manifest.get("sha256") != TOKENIZER_SHA256:
        raise ValueError("manifest tokenizer SHA mismatch")
    audit = manifest.get("split_audit", {})
    if audit.get("normalized_prompt_overlap") != 0:
        raise ValueError("manifest split audit overlap != 0")
    for key, got in audit.get("normalized_prompt_overlap_pairs", {}).items():
        if got != 0:
            raise ValueError(f"manifest split audit overlap {key}={got}")
    return raw_splits, input_shas, eval_by_family


# --------------------------------------------------------------------------
# Batches, models, losses, generation
# --------------------------------------------------------------------------

def _example_tensor_cache(ex: dict) -> dict:
    cache = ex.get("_collate_cache")
    if cache is None:
        cache = {
            "prompt": torch.tensor(ex["prompt_ids"], dtype=torch.long),
            "steps": [torch.tensor(ids, dtype=torch.long)
                      for ids in ex["step_masked_ids"]],
            "golds": [torch.tensor(ids, dtype=torch.long)
                      for ids in ex["step_gold_ids"]],
            "results": [torch.tensor(ids, dtype=torch.long)
                        for ids in ex["step_result_ids"]],
        }
        ex["_collate_cache"] = cache
    return cache


def collate_executor(examples: list[dict], device=None) -> dict:
    if not examples:
        raise ValueError("empty batch")
    batch = len(examples)
    steps = max(len(ex["step_masked_ids"]) for ex in examples)
    prompt_len = max(len(ex["prompt_ids"]) for ex in examples)
    step_len = max(len(ids) for ex in examples
                   for ids in ex["step_masked_ids"])
    gold_len = max(len(ids) for ex in examples
                   for ids in ex["step_gold_ids"])
    target_len = max(len(ids) for ex in examples
                     for ids in ex["step_result_ids"])

    prompt_ids = torch.zeros(batch, prompt_len, dtype=torch.long)
    prompt_mask = torch.zeros(batch, prompt_len, dtype=torch.float32)
    step_ids = torch.zeros(batch, steps, step_len, dtype=torch.long)
    step_mask = torch.zeros(batch, steps, step_len, dtype=torch.float32)
    gold_ids = torch.zeros(batch, steps, gold_len, dtype=torch.long)
    gold_mask = torch.zeros(batch, steps, gold_len, dtype=torch.float32)
    result_ids = torch.zeros(batch, steps, target_len, dtype=torch.long)
    result_mask = torch.zeros(batch, steps, target_len, dtype=torch.float32)
    step_values = torch.zeros(batch, steps, dtype=torch.long)
    lengths = torch.zeros(batch, dtype=torch.long)
    has_teacher = all("teacher_latent" in ex for ex in examples)
    latent_dim = int(examples[0]["teacher_latent"].shape[-1]) if has_teacher else 0
    teacher_latents = (torch.zeros(batch, steps, latent_dim)
                       if has_teacher else torch.zeros(batch, steps, 1))

    for row, ex in enumerate(examples):
        cache = _example_tensor_cache(ex)
        p_ids = cache["prompt"]
        prompt_ids[row, :p_ids.numel()] = p_ids
        prompt_mask[row, :p_ids.numel()] = 1.0
        n_steps = len(cache["steps"])
        lengths[row] = n_steps
        for t in range(n_steps):
            ids = cache["steps"][t]
            g_ids = cache["golds"][t]
            r_ids = cache["results"][t]
            step_ids[row, t, :ids.numel()] = ids
            step_mask[row, t, :ids.numel()] = 1.0
            gold_ids[row, t, :g_ids.numel()] = g_ids
            gold_mask[row, t, :g_ids.numel()] = 1.0
            result_ids[row, t, :r_ids.numel()] = r_ids
            result_mask[row, t, :r_ids.numel()] = 1.0
            step_values[row, t] = int(ex["step_result_values"][t])
            if has_teacher and t < ex["teacher_latent"].shape[0]:
                teacher_latents[row, t] = ex["teacher_latent"][t].float()
        if n_steps < steps:
            # Dummy segment so StepEncoder always has one valid token;
            # losses/states for padded steps are ignored downstream.
            step_mask[row, n_steps:, 0] = 1.0
            gold_mask[row, n_steps:, 0] = 1.0
    out = {
        "prompt_ids": prompt_ids, "prompt_mask": prompt_mask,
        "step_ids": step_ids, "step_mask": step_mask,
        "gold_ids": gold_ids, "gold_mask": gold_mask,
        "result_ids": result_ids, "result_mask": result_mask,
        "step_values": step_values, "teacher_latents": teacher_latents,
        "lengths": lengths,
    }
    if device is not None:
        out = {key: value.to(device) for key, value in out.items()}
    return out


def tokenlm_prefix(example: dict, sep_ids: list[int]) -> list[int]:
    prefix = list(example["prompt_ids"]) + list(sep_ids)
    for ids in example["step_masked_ids"]:
        prefix += list(ids) + list(sep_ids)
    prefix += [BOS_ID]
    return prefix


def collate_tokenlm(examples: list[dict], sep_ids: list[int],
                    device=None) -> dict:
    if not examples:
        raise ValueError("empty batch")
    sep_key = tuple(int(x) for x in sep_ids)
    stream_tensors, prefix_lens = [], []
    for ex in examples:
        cache = ex.get("_tokenlm_cache")
        if cache is None or cache[0] != sep_key:
            prefix = tokenlm_prefix(ex, sep_ids)
            stream = torch.tensor(
                prefix + list(ex["final_ids"]), dtype=torch.long)
            cache = (sep_key, stream, len(prefix))
            ex["_tokenlm_cache"] = cache
        stream_tensors.append(cache[1])
        prefix_lens.append(cache[2])
    max_len = max(int(stream.numel()) for stream in stream_tensors)
    ids = torch.zeros(len(stream_tensors), max_len, dtype=torch.long)
    loss_mask = torch.zeros(len(stream_tensors), max_len, dtype=torch.float32)
    for row, (stream, prefix_len) in enumerate(
            zip(stream_tensors, prefix_lens)):
        length = int(stream.numel())
        ids[row, :length] = stream
        loss_mask[row, prefix_len:length] = 1.0
    out = {"ids": ids, "loss_mask": loss_mask}
    if device is not None:
        out = {key: value.to(device) for key, value in out.items()}
    return out


class TokenEncoder(nn.Module):
    """Small token encoder with causal blocks + attention pooling."""

    def __init__(self, vocab: int, dim: int = DEFAULT_DIM,
                 heads: int = DEFAULT_HEADS, layers: int = DEFAULT_LAYERS,
                 ff: int = DEFAULT_FF, max_len: int = DEFAULT_MAX_SEQ):
        super().__init__()
        if dim % heads:
            raise ValueError("dim must be divisible by heads")
        self.dim = int(dim)
        self.tok = nn.Embedding(vocab, dim, padding_idx=PAD_ID)
        self.pos = nn.Embedding(max_len, dim)
        self.blocks = nn.ModuleList(
            [Block(dim, heads, ff, causal_sdpa=True)
             for _ in range(layers)])
        self.ln = nn.LayerNorm(dim)
        self.pool = StepEncoder(dim, slots=1, heads=heads)

    def encode_tokens(self, ids: torch.Tensor,
                      mask: torch.Tensor) -> torch.Tensor:
        if ids.dim() != 2 or mask.shape != ids.shape:
            raise ValueError("ids and mask must be (N, T)")
        if ids.shape[1] > self.pos.num_embeddings:
            raise ValueError(
                f"sequence length {ids.shape[1]} exceeds max_len "
                f"{self.pos.num_embeddings}")
        positions = torch.arange(ids.shape[1], device=ids.device)
        hidden = self.tok(ids) + self.pos(positions).unsqueeze(0)
        for block in self.blocks:
            hidden = block(hidden)
        hidden = self.ln(hidden)
        pooled = self.pool(hidden, mask)
        return pooled[:, 0]


class SkillLatentExecutor(nn.Module):
    """Recurrent latent skill executor with optional EMA JEPA target."""

    def __init__(self, vocab: int = VOCAB_SIZE, dim: int = DEFAULT_DIM,
                 heads: int = DEFAULT_HEADS, layers: int = DEFAULT_LAYERS,
                 ff: int = DEFAULT_FF, hidden: int = DEFAULT_HIDDEN,
                 dec_hidden: int = DEFAULT_DEC_HIDDEN,
                 max_len: int = DEFAULT_MAX_SEQ, use_latent: bool = True,
                 tie_embeddings: bool = DEFAULT_TIE_EMBEDDINGS,
                 jepa_target: str = "state"):
        super().__init__()
        self.dim = int(dim)
        self.vocab = int(vocab)
        self.use_latent = bool(use_latent)
        self.tie_embeddings = bool(tie_embeddings)
        self.encoder = TokenEncoder(
            vocab, dim, heads, layers, ff, max_len)
        self.cell = nn.Sequential(
            nn.Linear(2 * dim, hidden),
            nn.GELU(),
            nn.Linear(hidden, hidden),
            nn.GELU(),
            nn.Linear(hidden, dim),
        )
        self.ln = nn.LayerNorm(dim)
        self.dec_cell = nn.Sequential(
            nn.Linear(2 * dim, dec_hidden),
            nn.GELU(),
            nn.Linear(dec_hidden, dec_hidden),
            nn.GELU(),
            nn.Linear(dec_hidden, dim),
        )
        self.dec_ln = nn.LayerNorm(dim)
        if not self.tie_embeddings:
            self.readout = nn.Linear(dim, vocab)
        self.jepa_target_mode = str(jepa_target)
        if self.use_latent and self.jepa_target_mode == "state":
            self.target_state = nn.Embedding(VALUE_VOCAB, dim)
            for param in self.target_state.parameters():
                param.requires_grad_(False)
        if self.use_latent and self.jepa_target_mode == "teacher":
            self.jepa_predictor = nn.Sequential(
                nn.Linear(dim, hidden),
                nn.GELU(),
                nn.Linear(hidden, dim),
            )

    def readout_logits(self, state: torch.Tensor) -> torch.Tensor:
        if self.tie_embeddings:
            return F.linear(state, self.encoder.tok.weight)
        return self.readout(state)

    def rollout(self, prompt_ids: torch.Tensor, prompt_mask: torch.Tensor,
                step_ids: torch.Tensor,
                step_mask: torch.Tensor) -> torch.Tensor:
        if prompt_ids.dim() != 2 or step_ids.dim() != 3:
            raise ValueError("prompt ids (B,T), step ids (B,S,L)")
        batch, steps = step_ids.shape[:2]
        prompt_state = self.encoder.encode_tokens(prompt_ids, prompt_mask)
        flat_ids = step_ids.reshape(batch * steps, step_ids.shape[2])
        flat_mask = step_mask.reshape(batch * steps, step_mask.shape[2])
        step_states = self.encoder.encode_tokens(
            flat_ids, flat_mask).reshape(batch, steps, self.dim)
        h = prompt_state
        hidden_steps = []
        for t in range(steps):
            u = step_states[:, t]
            h = self.ln(h + self.cell(torch.cat([h, u], dim=-1)))
            hidden_steps.append(h)
        return torch.stack(hidden_steps, dim=1)

    def decode_logits(self, h: torch.Tensor,
                      target_ids: torch.Tensor) -> torch.Tensor:
        if h.dim() != 2 or target_ids.dim() != 2:
            raise ValueError("h (B,dim) and target_ids (B,T)")
        batch, length = target_ids.shape
        state = h
        prev = torch.cat([
            torch.full((batch, 1), BOS_ID, dtype=torch.long,
                       device=target_ids.device),
            target_ids[:, :-1],
        ], dim=1)
        outputs = []
        for index in range(length):
            emb = self.encoder.tok(prev[:, index])
            state = self.dec_ln(
                state + self.dec_cell(torch.cat([state, emb], dim=-1)))
            outputs.append(self.readout_logits(state))
        if not outputs:
            return h.new_zeros(batch, 0, self.vocab)
        return torch.stack(outputs, dim=1)

    @torch.no_grad()
    def greedy_ids(self, h: torch.Tensor, max_new_tokens: int) -> torch.Tensor:
        batch = h.shape[0]
        state = h
        prev = torch.full((batch,), BOS_ID, dtype=torch.long, device=h.device)
        outputs = []
        for _ in range(int(max_new_tokens)):
            emb = self.encoder.tok(prev)
            state = self.dec_ln(
                state + self.dec_cell(torch.cat([state, emb], dim=-1)))
            logits = self.readout_logits(state)
            nxt = logits.argmax(dim=-1)
            outputs.append(nxt)
            prev = nxt
        if not outputs:
            return torch.zeros(batch, 0, dtype=torch.long, device=h.device)
        return torch.stack(outputs, dim=1)

    @torch.no_grad()
    def target_latents(self, step_values: torch.Tensor) -> torch.Tensor:
        if not self.use_latent:
            raise RuntimeError("target_state is absent when use_latent=False")
        if step_values.dim() != 2:
            raise ValueError("step_values must be (B,S)")
        if bool((step_values < 0).any()) or bool(
                (step_values >= VALUE_VOCAB).any()):
            raise ValueError("step value outside target codebook range")
        return self.target_state(step_values)


class SkillTokenLM(nn.Module):
    """Matched causal token transformer over prompt + masked trace stream."""

    def __init__(self, vocab: int = VOCAB_SIZE, dim: int = DEFAULT_DIM,
                 heads: int = DEFAULT_HEADS, ff: int = DEFAULT_FF,
                 layers: int = DEFAULT_LAYERS,
                 max_seq: int = DEFAULT_MAX_SEQ,
                 tie_embeddings: bool = DEFAULT_TIE_EMBEDDINGS):
        super().__init__()
        if dim % heads:
            raise ValueError("dim must be divisible by heads")
        self.dim = int(dim)
        self.vocab = int(vocab)
        self.tie_embeddings = bool(tie_embeddings)
        self.tok = nn.Embedding(vocab, dim, padding_idx=PAD_ID)
        self.pos = nn.Embedding(max_seq, dim)
        self.blocks = nn.ModuleList(
            [Block(dim, heads, ff, causal_sdpa=True)
             for _ in range(layers)])
        self.ln = nn.LayerNorm(dim)
        if not self.tie_embeddings:
            self.head = nn.Linear(dim, vocab)

    def forward(self, ids: torch.Tensor) -> torch.Tensor:
        if ids.dim() != 2:
            raise ValueError("ids must be (B, T)")
        length = ids.shape[1]
        if length > self.pos.num_embeddings:
            raise ValueError(
                f"sequence length {length} exceeds max_seq "
                f"{self.pos.num_embeddings}")
        positions = torch.arange(length, device=ids.device)
        hidden = self.tok(ids) + self.pos(positions).unsqueeze(0)
        for block in self.blocks:
            hidden = block(hidden)
        hidden = self.ln(hidden)
        if self.tie_embeddings:
            return F.linear(hidden, self.tok.weight)
        return self.head(hidden)


def build_model(model_name: str, config: dict) -> nn.Module:
    tie = bool(config.get("tie_embeddings", DEFAULT_TIE_EMBEDDINGS))
    if model_name == "tokenlm":
        return SkillTokenLM(
            VOCAB_SIZE, config["dim"], config["heads"], config["ff"],
            config["layers"], config["max_seq"], tie_embeddings=tie)
    if model_name not in ("rolejepa_final", "rolece_final", "rolece_dense"):
        raise ValueError(f"unknown model {model_name!r}")
    return SkillLatentExecutor(
        VOCAB_SIZE, config["dim"], config["heads"], config["layers"],
        config["ff"], config["hidden"], config["dec_hidden"],
        config["max_seq"], use_latent=(model_name == "rolejepa_final"),
        tie_embeddings=tie,
        jepa_target=str(config.get("jepa_target", "state")))


def param_breakdown(model: nn.Module) -> dict:
    """Group trainable/frozen parameters by architectural component."""
    out = {"trainable": {}, "frozen": {}}
    for name, param in model.named_parameters():
        bucket = out["trainable"] if param.requires_grad else out["frozen"]
        if name.startswith("target_state."):
            key = "target_state_frozen"
        elif name.startswith("jepa_predictor."):
            key = "jepa_predictor"
        elif name.startswith("encoder.tok."):
            key = "token_embedding"
        elif name.startswith("encoder.pos."):
            key = "pos_embedding"
        elif name.startswith("encoder.blocks."):
            key = "encoder_blocks"
        elif name.startswith("encoder.pool."):
            key = "encoder_pool"
        elif name.startswith("encoder.ln."):
            key = "encoder_ln"
        elif name.startswith("cell."):
            key = "recurrent_cell"
        elif name.startswith("dec_cell."):
            key = "decoder_cell"
        elif name.startswith("dec_ln."):
            key = "decoder_ln"
        elif name.startswith("ln."):
            key = "recurrence_ln"
        elif name.startswith("readout."):
            key = "readout"
        elif name.startswith("tok."):
            key = "token_embedding"
        elif name.startswith("pos."):
            key = "pos_embedding"
        elif name.startswith("blocks."):
            key = "blocks"
        elif name.startswith("head."):
            key = "head"
        else:
            key = name
        bucket[key] = bucket.get(key, 0) + param.numel()
    return {
        "trainable": dict(sorted(out["trainable"].items())),
        "frozen": dict(sorted(out["frozen"].items())),
    }


def compute_loss(model: SkillLatentExecutor, batch: dict,
                 device: torch.device, use_latent: bool,
                 dense_ce: bool = False,
                 sigreg_weight: float = DEFAULT_SIGREG_WEIGHT,
                 jepa_weight: float = DEFAULT_JEPA_WEIGHT
                 ) -> tuple[torch.Tensor, dict]:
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
        # Equivalent to masked CE over all B*S steps, but skips padded steps.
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
        mode = getattr(model, "jepa_target_mode", "state")
        if mode == "token":
            tids = result_ids[valid_steps]
            tmask = (result_mask[valid_steps] > 0.5) & (tids != EOS_ID)
            emb = model.encoder.tok(tids)
            denom = tmask.to(emb.dtype).sum(dim=1, keepdim=True).clamp(min=1)
            target_valid = (
                (emb * tmask.to(emb.dtype).unsqueeze(-1)).sum(dim=1)
                / denom).detach()
        elif mode in ("teacher", "teacher_direct"):
            if "teacher_latents" not in batch:
                raise RuntimeError("teacher_latents missing from batch")
            target_all = batch["teacher_latents"].to(device)
            if target_all.shape[-1] != model.dim:
                raise RuntimeError(
                    "teacher latents missing or wrong dim for teacher target")
            target_valid = target_all[valid_steps].detach()
            if mode == "teacher":
                jepa = F.mse_loss(
                    model.jepa_predictor(h_valid), target_valid)
            else:
                jepa = F.mse_loss(h_valid, target_valid)
        else:
            step_values = batch["step_values"].to(device)
            target_all = model.target_latents(step_values)
            target_valid = target_all[valid_steps].detach()
            jepa = F.mse_loss(h_valid, target_valid)
        if mode not in ("teacher", "teacher_direct"):
            jepa = F.mse_loss(h_valid, target_valid)
        sig = sigreg(h_valid)
        total = ce + float(jepa_weight) * jepa + float(sigreg_weight) * sig
        parts["jepa"] = float(jepa.detach())
        parts["sigreg"] = float(sig.detach())
    return total, parts


def compute_tokenlm_loss(model: SkillTokenLM, batch: dict,
                         device: torch.device) -> tuple[torch.Tensor, dict]:
    ids = batch["ids"].to(device)
    loss_mask = batch["loss_mask"].to(device)
    logits = model(ids)
    shift_logits = logits[:, :-1, :]
    shift_targets = ids[:, 1:]
    shift_mask = loss_mask[:, 1:] > 0.5
    ce = F.cross_entropy(shift_logits[shift_mask], shift_targets[shift_mask])
    return ce, {"ce": float(ce.detach())}


def _decode_ids(ids_row: list[int], tokenizer: Tokenizer) -> str:
    cut = []
    for token_id in ids_row:
        if token_id == EOS_ID:
            break
        cut.append(token_id)
    return tokenizer.decode(cut, skip_special_tokens=True)


def generate_executor_answers(model: SkillLatentExecutor, batch: dict,
                              tokenizer: Tokenizer, device: torch.device,
                              max_new_tokens: int,
                              collect_latents: bool = False):
    model.eval()
    with torch.no_grad():
        prompt_ids = batch["prompt_ids"].to(device)
        step_ids = batch["step_ids"].to(device)
        h_seq = model.rollout(
            prompt_ids, batch["prompt_mask"].to(device),
            step_ids, batch["step_mask"].to(device))
        lengths = batch["lengths"].to(device)
        steps = step_ids.shape[1]
        valid_steps = (torch.arange(steps, device=device).unsqueeze(0)
                       < lengths.unsqueeze(1))
        latents = h_seq[valid_steps].detach().cpu() if collect_latents else None
        rows = torch.arange(len(lengths), device=device)
        h_final = h_seq[rows, lengths - 1]
        ids = model.greedy_ids(h_final, max_new_tokens)
    texts = [_decode_ids(row, tokenizer) for row in ids.tolist()]
    return texts, latents


def generate_tokenlm_answers(model: SkillTokenLM, examples: list[dict],
                             sep_ids: list[int], tokenizer: Tokenizer,
                             device: torch.device,
                             max_new_tokens: int) -> list[str]:
    model.eval()
    prefixes = [tokenlm_prefix(ex, sep_ids) for ex in examples]
    streams = [list(prefix) for prefix in prefixes]
    done = [False] * len(streams)
    for _ in range(int(max_new_tokens)):
        if all(done):
            break
        max_len = max(len(stream) for stream in streams)
        ids = torch.zeros(len(streams), max_len, dtype=torch.long,
                          device=device)
        last_positions = []
        for index, stream in enumerate(streams):
            ids[index, :len(stream)] = torch.tensor(
                stream, dtype=torch.long, device=device)
            last_positions.append(len(stream) - 1)
        with torch.no_grad():
            logits = model(ids)
        positions = torch.tensor(last_positions, device=device)
        next_ids = logits[
            torch.arange(len(streams), device=device),
            positions].argmax(dim=-1).tolist()
        for index, token_id in enumerate(next_ids):
            if done[index]:
                continue
            streams[index].append(token_id)
            if token_id == EOS_ID:
                done[index] = True
    texts = []
    for index, stream in enumerate(streams):
        generated = stream[len(prefixes[index]):]
        texts.append(_decode_ids(generated, tokenizer))
    return texts


def evaluate_examples(model: nn.Module, model_name: str,
                      examples: list[dict], tokenizer: Tokenizer,
                      device: torch.device, batch_size: int = EVAL_BATCH,
                      max_new_tokens: int = DEFAULT_MAX_ANSWER_TOKENS,
                      collect_collapse: bool = True) -> dict:
    was_training = model.training
    texts = []
    collapse = None
    if model_name == "tokenlm":
        sep_ids = stream_sep_ids(tokenizer)
        for start in range(0, len(examples), batch_size):
            chunk = examples[start:start + batch_size]
            texts.extend(generate_tokenlm_answers(
                model, chunk, sep_ids, tokenizer, device, max_new_tokens))
    else:
        latent_chunks = []
        for start in range(0, len(examples), batch_size):
            chunk = examples[start:start + batch_size]
            batch = collate_executor(chunk, device=device)
            chunk_texts, latents = generate_executor_answers(
                model, batch, tokenizer, device, max_new_tokens,
                collect_latents=collect_collapse)
            texts.extend(chunk_texts)
            if collect_collapse and latents is not None:
                latent_chunks.append(latents)
        if collect_collapse and latent_chunks:
            collapse = collapse_metrics(torch.cat(latent_chunks, dim=0))
    if model.training != was_training:
        model.train(was_training)

    if len(texts) != len(examples):
        raise RuntimeError("prediction count mismatch")
    families = {}
    for family in FAMILIES:
        families[family] = {
            "exact": 0, "total": 0, "extracted": 0,
            "by_template": {}, "rows": [],
        }
    for example, output in zip(examples, texts):
        family = example["skill"]
        bucket = families[family]
        scoring_row = {"check": example["check"],
                       "final": example["final"]}
        passed = bool(score(scoring_row, output))
        extracted = bool(extract_ok(scoring_row, output))
        final_pred = extract_final(output)
        bucket["total"] += 1
        bucket["exact"] += int(passed)
        bucket["extracted"] += int(extracted)
        template = example["template"]
        tpl = bucket["by_template"].setdefault(
            template, {"exact": 0, "total": 0, "extracted": 0})
        tpl["total"] += 1
        tpl["exact"] += int(passed)
        tpl["extracted"] += int(extracted)
        bucket["rows"].append({
            "id": example["id"],
            "template": template,
            "prompt": example["prompt"],
            "expected": example["final"],
            "output": output,
            "final": final_pred,
            "passed": passed,
            "extracted": extracted,
        })
    for bucket in families.values():
        bucket["exact_rate"] = (
            round(bucket["exact"] / bucket["total"], 4)
            if bucket["total"] else 0.0)
        bucket["extraction_rate"] = (
            round(bucket["extracted"] / bucket["total"], 4)
            if bucket["total"] else 0.0)
        for tpl in bucket["by_template"].values():
            tpl["exact_rate"] = (
                round(tpl["exact"] / tpl["total"], 4)
                if tpl["total"] else 0.0)
            tpl["extraction_rate"] = (
                round(tpl["extracted"] / tpl["total"], 4)
                if tpl["total"] else 0.0)
    return {"families": families, "collapse": collapse}


def default_config(args) -> dict:
    return {
        "steps": int(args.steps),
        "batch": int(args.batch),
        "dim": int(args.dim),
        "heads": int(args.heads),
        "layers": int(args.layers),
        "ff": int(args.ff),
        "hidden": int(args.hidden),
        "dec_hidden": int(args.dec_hidden),
        "max_seq": int(args.max_seq),
        "max_answer_tokens": int(args.max_answer_tokens),
        "lr": float(args.lr),
        "warmup_steps": int(args.warmup_steps),
        "min_lr_ratio": float(args.min_lr_ratio),
        "weight_decay": float(args.weight_decay),
        "grad_clip": float(args.grad_clip),
        "ema_decay": float(args.ema_decay),
        "sigreg_weight": float(args.sigreg_weight),
        "jepa_weight": float(args.jepa_weight),
        "jepa_target": str(args.jepa_target),
        "tie_embeddings": bool(args.tie_embeddings),
        "schedule": SCHEDULE,
        "train_sampling": TRAIN_SAMPLING,
        "date_sample_fraction": DATE_SAMPLE_FRACTION,
        "eval_batch": EVAL_BATCH,
    }


def resolve_device(name: str) -> torch.device:
    if name == "cpu":
        return torch.device("cpu")
    if name == "cuda":
        if not torch.cuda.is_available():
            raise SystemExit("CUDA requested but not available")
        return torch.device("cuda")
    return torch.device("cuda" if torch.cuda.is_available() else "cpu")


def lr_multiplier(step: int, steps: int, warmup_steps: int,
                  min_lr_ratio: float) -> float:
    """Linear warmup then cosine decay to min_lr_ratio * base_lr."""
    steps = int(steps)
    if steps <= 0:
        return 1.0
    warmup = min(max(int(warmup_steps), 0), steps)
    if warmup > 0 and step < warmup:
        return float(step + 1) / float(warmup)
    span = max(1, steps - 1 - warmup)
    progress = min(max((int(step) - warmup) / span, 0.0), 1.0)
    floor = float(min_lr_ratio)
    return floor + (1.0 - floor) * 0.5 * (
        1.0 + math.cos(math.pi * progress))


def train_model(model_name: str, seed: int, config: dict,
                train_examples: list[dict], tokenizer: Tokenizer,
                device: torch.device,
                log_every: int = 0,
                eval_every: int = 0,
                diagnostic_eval=None
                ) -> tuple[nn.Module, int, int, float, dict, list[dict]]:
    torch.manual_seed(int(seed))
    random.seed(int(seed))
    if device.type == "cuda":
        torch.cuda.manual_seed_all(int(seed))
    model = build_model(model_name, config).to(device)
    params = sum(p.numel() for p in model.parameters())
    trainable = sum(p.numel() for p in model.parameters()
                    if p.requires_grad)
    optimizer = torch.optim.AdamW(
        [p for p in model.parameters() if p.requires_grad],
        lr=float(config["lr"]),
        weight_decay=float(config["weight_decay"]))
    arith = [ex for ex in train_examples if ex["skill"] == "arith"]
    date = [ex for ex in train_examples if ex["skill"] == "date"]
    if not arith:
        raise ValueError("train examples need arith rows")
    batch_size = int(config["batch"])
    if date:
        n_date = int(round(batch_size * float(config.get(
            "date_sample_fraction", 0.5))))
        n_date = max(1, min(batch_size - 1, n_date))
        n_arith = batch_size - n_date
    else:
        n_arith = batch_size
        n_date = 0
    rng = random.Random(int(seed) * 101 + 17)
    sep_ids = stream_sep_ids(tokenizer)
    started = time.time()
    last_parts = {}
    train_log = []
    total_steps = int(config["steps"])
    base_lr = float(config["lr"])
    warmup_steps = int(config["warmup_steps"])
    min_lr_ratio = float(config["min_lr_ratio"])
    log_every = int(log_every)
    model.train()
    use_latent = (model_name == "rolejepa_final")
    dense_ce = (model_name == "rolece_dense")
    for step in range(total_steps):
        lr = base_lr * lr_multiplier(
            step, total_steps, warmup_steps, min_lr_ratio)
        for group in optimizer.param_groups:
            group["lr"] = lr
        batch_examples = []
        for _ in range(n_arith):
            batch_examples.append(arith[rng.randrange(len(arith))])
        for _ in range(n_date):
            batch_examples.append(date[rng.randrange(len(date))])
        if model_name == "tokenlm":
            batch = collate_tokenlm(batch_examples, sep_ids, device=device)
            loss, parts = compute_tokenlm_loss(model, batch, device)
        else:
            batch = collate_executor(batch_examples, device=device)
            loss, parts = compute_loss(
                model, batch, device, use_latent=use_latent,
                dense_ce=dense_ce,
                sigreg_weight=float(config["sigreg_weight"]),
                jepa_weight=float(config.get(
                    "jepa_weight", DEFAULT_JEPA_WEIGHT)))
        optimizer.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(
            [p for p in model.parameters() if p.requires_grad],
            float(config["grad_clip"]))
        optimizer.step()
        if use_latent and hasattr(model, "target_encoder"):
            ema_update(model.target_encoder, model.encoder,
                       decay=float(config["ema_decay"]))
        last_parts = parts
        if log_every and ((step + 1) % log_every == 0
                          or step + 1 == total_steps):
            entry = {
                "step": step + 1,
                "lr": round(lr, 8),
                "elapsed": round(time.time() - started, 1),
                "parts": {key: round(float(value), 6)
                          for key, value in parts.items()},
            }
            if (diagnostic_eval is not None and eval_every
                    and ((step + 1) % int(eval_every) == 0
                         or step + 1 == total_steps)):
                entry["diagnostic_eval"] = diagnostic_eval(model)
            train_log.append(entry)
            print(
                f"[{model_name} s{seed}] step {step + 1}/{total_steps} "
                f"lr={lr:.3e} elapsed={entry['elapsed']:.1f}s "
                f"parts={entry['parts']} "
                f"diag={entry.get('diagnostic_eval', '')}",
                file=sys.stderr, flush=True)
    elapsed = round(time.time() - started, 1)
    model.eval()
    return model, params, trainable, elapsed, last_parts, train_log


def _diagnostic_fit_examples(train_examples: list[dict],
                             per_family: int = 120) -> list[dict]:
    selected = []
    for family in FAMILIES:
        rows = sorted([ex for ex in train_examples
                       if ex["skill"] == family],
                      key=lambda ex: ex["id"])
        count = min(int(per_family), len(rows))
        for index in range(count):
            selected.append(rows[index * len(rows) // count])
    return selected


def _write_json(path: str, payload: dict) -> None:
    if not path:
        return
    out_path = Path(path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(
        (json.dumps(payload, indent=2, ensure_ascii=False) + "\n").encode(
            "utf-8"))


def save_train_latents(model, train_examples, tokenizer, device, out_path):
    """Save per-step hidden states for train examples (teacher latents)."""
    model.eval()
    by_id = {}
    batch_size = 128
    with torch.no_grad():
        for start in range(0, len(train_examples), batch_size):
            chunk = train_examples[start:start + batch_size]
            batch = collate_executor(chunk, device=device)
            hs = model.rollout(batch["prompt_ids"], batch["prompt_mask"],
                               batch["step_ids"], batch["step_mask"])
            for row, ex in enumerate(chunk):
                steps = len(ex["step_masked_ids"])
                by_id[ex["id"]] = hs[row, :steps].detach().cpu()
    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    torch.save({"model": "rolece_dense", "latents": by_id}, str(path))
    return out_path


def attach_teacher_latents(examples, path):
    data = torch.load(str(path), map_location="cpu", weights_only=False)
    by_id = data["latents"] if isinstance(data, dict) else {}
    missing = []
    for ex in examples:
        latent = by_id.get(ex["id"])
        if latent is None:
            missing.append(ex["id"])
        else:
            ex["teacher_latent"] = latent
    if missing:
        raise SystemExit(
            f"teacher latents missing {len(missing)} examples e.g. {missing[:3]}")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=MODELS, default="rolejepa_final")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--steps", type=int, default=DEFAULT_STEPS)
    parser.add_argument("--batch", type=int, default=DEFAULT_BATCH)
    parser.add_argument("--dim", type=int, default=DEFAULT_DIM)
    parser.add_argument("--heads", type=int, default=DEFAULT_HEADS)
    parser.add_argument("--layers", type=int, default=DEFAULT_LAYERS)
    parser.add_argument("--ff", type=int, default=DEFAULT_FF)
    parser.add_argument("--hidden", type=int, default=DEFAULT_HIDDEN)
    parser.add_argument("--dec-hidden", type=int,
                        default=DEFAULT_DEC_HIDDEN)
    parser.add_argument("--max-seq", type=int, default=DEFAULT_MAX_SEQ)
    parser.add_argument("--max-answer-tokens", type=int,
                        default=DEFAULT_MAX_ANSWER_TOKENS)
    parser.add_argument("--lr", type=float, default=DEFAULT_LR)
    parser.add_argument("--warmup-steps", type=int,
                        default=DEFAULT_WARMUP_STEPS)
    parser.add_argument("--min-lr-ratio", type=float,
                        default=DEFAULT_MIN_LR_RATIO)
    parser.add_argument("--weight-decay", type=float,
                        default=DEFAULT_WEIGHT_DECAY)
    parser.add_argument("--grad-clip", type=float, default=DEFAULT_GRAD_CLIP)
    parser.add_argument("--ema-decay", type=float,
                        default=DEFAULT_EMA_DECAY)
    parser.add_argument("--sigreg-weight", type=float,
                        default=DEFAULT_SIGREG_WEIGHT)
    parser.add_argument("--jepa-weight", type=float,
                        default=DEFAULT_JEPA_WEIGHT)
    parser.add_argument("--jepa-target",
                        choices=("state", "token", "teacher",
                                 "teacher_direct"),
                        default=DEFAULT_JEPA_TARGET)
    parser.add_argument("--teacher-latents", default="")
    parser.add_argument("--save-train-latents", default="")
    parser.add_argument("--no-tie-embeddings", dest="tie_embeddings",
                        action="store_false",
                        default=DEFAULT_TIE_EMBEDDINGS)
    parser.add_argument("--log-every", type=int, default=DEFAULT_LOG_EVERY)
    parser.add_argument("--diagnostic-eval-every", type=int, default=0)
    parser.add_argument("--data-dir", default=str(DATA_DIR))
    parser.add_argument("--out", default="")
    parser.add_argument("--freeze-eval", action="store_true")
    parser.add_argument("--eval-manifest", default=str(EVAL_MANIFEST_PATH))
    parser.add_argument("--diagnostic", action="store_true")
    parser.add_argument("--diagnostic-limit", type=int, default=0)
    parser.add_argument("--device", choices=("auto", "cpu", "cuda"),
                        default="auto")
    args = parser.parse_args(argv)

    data_dir = Path(args.data_dir)
    if args.freeze_eval:
        freeze_eval_command(data_dir, args.out)
        return 0

    config = default_config(args)
    if config["steps"] < 0 or config["batch"] < 2:
        raise SystemExit("steps must be >= 0 and batch >= 2")
    device = resolve_device(args.device)
    tokenizer = load_tokenizer(data_dir)
    started_load = time.time()
    if (args.model == "rolejepa_final"
            and args.jepa_target in ("teacher", "teacher_direct")
            and not args.teacher_latents):
        raise SystemExit(
            "--teacher-latents is required for teacher JEPA target")
    if int(args.diagnostic_eval_every) > 0 and not args.diagnostic:
        raise SystemExit("diagnostic-eval-every requires --diagnostic")
    if args.diagnostic:
        raw_splits, source_shas = load_split_data(
            data_dir, tokenizer, expected_source_shas=SOURCE_SHAS_EXPECTED)
        examples = load_split_examples(raw_splits, tokenizer,
                                       ("train", "dev"))
        train_examples = examples["train"]
        if args.teacher_latents:
            attach_teacher_latents(train_examples, args.teacher_latents)
        dev_examples = examples["dev"]
        train_fit_examples = _diagnostic_fit_examples(train_examples)
        limit = int(args.diagnostic_limit)
        if limit > 0:
            def _balanced_limit(exs, cap):
                out = []
                for family in FAMILIES:
                    out.extend([ex for ex in exs
                                if ex["skill"] == family][:cap])
                return out

            dev_examples = _balanced_limit(dev_examples, limit)
            train_fit_examples = _balanced_limit(train_fit_examples, limit)

        def diagnostic_callback(model):
            stats = {}
            for label, exs in (("dev", dev_examples),
                               ("train_fit", train_fit_examples)):
                rep = evaluate_examples(
                    model, args.model, exs, tokenizer, device,
                    batch_size=config["eval_batch"],
                    max_new_tokens=config["max_answer_tokens"],
                    collect_collapse=False)
                stats[label] = {
                    "exact": {
                        fam: rep["families"][fam]["exact_rate"]
                        for fam in FAMILIES},
                    "extraction": {
                        fam: rep["families"][fam]["extraction_rate"]
                        for fam in FAMILIES},
                }
            return stats
    else:
        manifest_path = Path(args.eval_manifest)
        manifest = load_eval_manifest(manifest_path)
        raw_splits, source_shas, eval_by_family = \
            verify_manifest_against_data(manifest, data_dir)
        train_examples = load_split_examples(
            raw_splits, tokenizer, ("train",))["train"]
        if args.teacher_latents:
            attach_teacher_latents(train_examples, args.teacher_latents)
        eval_examples = []
        for family in FAMILIES:
            eval_examples.extend(eval_by_family[family])
        train_fit_examples = None
        diagnostic_callback = None
    load_seconds = round(time.time() - started_load, 1)
    model, params, trainable, elapsed, last_parts, train_log = train_model(
        args.model, args.seed, config, train_examples, tokenizer, device,
        log_every=int(args.log_every),
        eval_every=int(args.diagnostic_eval_every),
        diagnostic_eval=diagnostic_callback)
    if args.save_train_latents:
        save_train_latents(model, train_examples, tokenizer, device,
                           args.save_train_latents)
    breakdown = param_breakdown(model)
    if args.diagnostic:
        report = evaluate_examples(
            model, args.model, dev_examples, tokenizer, device,
            batch_size=config["eval_batch"],
            max_new_tokens=config["max_answer_tokens"],
            collect_collapse=(args.model != "tokenlm"))
        fit_report = evaluate_examples(
            model, args.model, train_fit_examples, tokenizer, device,
            batch_size=config["eval_batch"],
            max_new_tokens=config["max_answer_tokens"],
            collect_collapse=False)
        out = {
            "model": args.model,
            "seed": args.seed,
            **config,
            "diagnostic": True,
            "frozen_eval": False,
            "eval_split": "dev",
            "split_version": SPLIT_VERSION,
            "split_seed": SPLIT_SEED,
            "split_counts": {
                f"{family}_{split}": len(raw_splits[split][family])
                for family in FAMILIES for split in SPLITS},
            "input_shas": source_shas,
            "tokenizer_sha256": TOKENIZER_SHA256,
            "params": params,
            "trainable": trainable,
            "param_breakdown": breakdown,
            "device": str(device),
            "load_seconds": load_seconds,
            "seconds": elapsed,
            "saved_train_latents_sha256": (
                sha256_bytes(Path(args.save_train_latents).read_bytes())
                if args.save_train_latents else ""),
            "teacher_latents_sha256": (
                sha256_bytes(Path(args.teacher_latents).read_bytes())
                if args.teacher_latents else ""),
            "train_log": train_log,
            "last_loss_parts": last_parts,
            "train_fit": {
                "total": {fam: fit_report["families"][fam]["total"]
                          for fam in FAMILIES},
                "exact": {fam: fit_report["families"][fam]["exact"]
                          for fam in FAMILIES},
                "exact_rate": {
                    fam: fit_report["families"][fam]["exact_rate"]
                    for fam in FAMILIES},
                "extraction_rate": {
                    fam: fit_report["families"][fam]["extraction_rate"]
                    for fam in FAMILIES},
            },
            **report,
        }
    else:
        input_shas = dict(source_shas)
        report = evaluate_examples(
            model, args.model, eval_examples, tokenizer, device,
            batch_size=config["eval_batch"],
            max_new_tokens=config["max_answer_tokens"],
            collect_collapse=(args.model != "tokenlm"))
        manifest_path = Path(args.eval_manifest)
        out = {
            "model": args.model,
            "seed": args.seed,
            **config,
            "diagnostic": False,
            "frozen_eval": True,
            "eval_split": "eval",
            "split_version": SPLIT_VERSION,
            "split_seed": SPLIT_SEED,
            "eval_sha256": manifest["eval_sha256"],
            "eval_manifest": (
                str(manifest_path.resolve().relative_to(ROOT.resolve()))
                .replace("\\", "/")
                if manifest_path.resolve().is_relative_to(ROOT.resolve())
                else str(manifest_path)),
            "eval_manifest_sha256": sha256_bytes(
                manifest_path.read_bytes()),
            "input_shas": input_shas,
            "tokenizer_sha256": TOKENIZER_SHA256,
            "params": params,
            "trainable": trainable,
            "param_breakdown": breakdown,
            "device": str(device),
            "load_seconds": load_seconds,
            "seconds": elapsed,
            "saved_train_latents_sha256": (
                sha256_bytes(Path(args.save_train_latents).read_bytes())
                if args.save_train_latents else ""),
            "teacher_latents_sha256": (
                sha256_bytes(Path(args.teacher_latents).read_bytes())
                if args.teacher_latents else ""),
            "train_log": train_log,
            "last_loss_parts": last_parts,
            **report,
        }
    _write_json(args.out, out)
    print(json.dumps({
        "model": args.model,
        "seed": args.seed,
        "diagnostic": out["diagnostic"],
        "seconds": out["seconds"],
        "params": params,
        "trainable": trainable,
        "last_loss_parts": last_parts,
        "exact": {family: out["families"][family]["exact_rate"]
                  for family in FAMILIES},
        "extraction": {
            family: out["families"][family]["extraction_rate"]
            for family in FAMILIES},
    }, indent=2, ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
