"""CPU contract tests for Applied Round2 train-only augmentation."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))

import jepa_applied_round1_skill_fallback as fb  # noqa: E402
import jepa_applied_round2_skill_fallback as r2  # noqa: E402


def _setup():
    data_dir = ROOT / "data"
    tokenizer = fb.load_tokenizer(data_dir)
    raw_splits, source_shas = fb.load_split_data(
        data_dir, tokenizer, expected_source_shas=fb.SOURCE_SHAS_EXPECTED)
    return data_dir, tokenizer, raw_splits, source_shas


def test_frozen_aug_manifest_matches_generator_and_no_leakage():
    data_dir, tokenizer, raw_splits, source_shas = _setup()
    manifest, file_sha = r2.load_aug_manifest()
    raw_aug = r2.generate_raw_augmentation(raw_splits)
    r2.verify_augmentation(manifest, raw_aug, raw_splits,
                           manifest["arith_count"], manifest["date_count"])
    assert manifest["arith_count"] == 6000
    assert manifest["date_count"] == 4000
    assert manifest["canonical_sha256"] == (
        "6ad45550570babe71b8b316148a5e80baaef53dd1cb718e47bd660bd7dede788")
    assert all(v == 0 for v in manifest["source_prompt_overlap"].values())
    assert all(v == 0 for v in manifest["dev_eval_prompt_overlap"].values())
    assert all(v == n for v, n in zip(
        manifest["unique_prompt_counts"].values(), (6000, 4000)))
    assert manifest["rows_sha256"]["arith"] == (
        "6190901cc08d9ac1649fe6c2257f8f66d51232ef3be156e2059d9c0956a539f2")
    assert manifest["rows_sha256"]["date"] == (
        "9937d0db6fcae7aca6405abc2357761b2f18fb8113d7c738a228c78c709464ab")
    assert file_sha


def test_augmented_train_examples_parse_and_have_unique_ids():
    data_dir, tokenizer, raw_splits, source_shas = _setup()
    raw_aug = r2.generate_raw_augmentation(raw_splits)
    train, n_orig, n_aug = r2.build_train_examples(
        raw_splits, tokenizer, raw_aug)
    assert n_orig == 3360 and n_aug == 10000 and len(train) == 13360
    ids = [ex["id"] for ex in train]
    assert len(set(ids)) == len(ids)
    assert sum(1 for ex in train if ex["skill"] == "arith") == 1680 + 6000
    assert sum(1 for ex in train if ex["skill"] == "date") == 1680 + 4000
    source_ids = {r["id"] for split in ("train", "dev", "eval")
                  for fam in fb.FAMILIES for r in raw_splits[split][fam]}
    aug_ids = {i for i in ids if i.startswith(("arith-aug-", "date-aug-"))}
    assert len(aug_ids) == 10000
    assert not (aug_ids & source_ids)


def test_frozen_eval_and_config_constants_unchanged():
    assert r2.EXPECTED_EVAL_SHA == (
        "1d54792e24df5cfad3b76d8d9faf52b39de85275878b5ed67c08a626162e1624")
    assert r2.EXPECTED_EVAL_MANIFEST_SHA == (
        "aa30e93c863333f4fd1930af0d6d1134ce5e40455a73c11eda42f278f2a69dc2")
    agg_text = (ROOT / "research" / "jepa_applied_round2_aggregate.py").read_text(
        encoding="utf-8")
    assert "STEPS = 3500" in agg_text
    assert "EXPECTED_CONFIG[\"steps\"] = STEPS" in agg_text
