"""CPU contract tests for Applied Round11 residual 2-layer predictor + E7 eval."""
from __future__ import annotations

import builtins
import copy
import hashlib
import json
import re
import sys
from pathlib import Path

import pytest
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))

import jepa_applied_round1_skill_fallback as r1  # noqa: E702
import jepa_applied_round2_aggregate as r2agg  # noqa: E702
import jepa_applied_round5_skill_fallback as r5  # noqa: E702
import jepa_applied_round7_skill_fallback as r7  # noqa: E702
import jepa_applied_round11_eval as r11eval  # noqa: E702
import jepa_applied_round11_skill_fallback as r11  # noqa: E702
import jepa_applied_round11_aggregate as r11agg  # noqa: E702
import skill_acquisition_v24 as v24  # noqa: E702

DATA = ROOT / "data"
E6_MANIFEST_PATH = (
    ROOT / "research" / "jepa_applied_round10_eval_manifest.json")
E6_PROMPT_HASHES_PATH = (
    ROOT / "research" / "jepa_applied_round11_e6_prompt_hashes.json")
E7_MANIFEST_PATH = (
    ROOT / "research" / "jepa_applied_round11_eval_manifest.json")
E7_PROMPT_HASHES_PATH = (
    ROOT / "research" / "jepa_applied_round11_e7_prompt_hashes.json")


@pytest.fixture(scope="module")
def setup():
    data_dir = DATA
    tokenizer = r1.load_tokenizer(data_dir)
    raw_splits, source_shas = r1.load_split_data(
        data_dir, tokenizer, expected_source_shas=r1.SOURCE_SHAS_EXPECTED)
    raw_aug = r11eval.build_raw_round5_augmentation(raw_splits)
    legacy_eval = r11eval.legacy_round5_eval_examples(raw_splits, tokenizer)
    e1_info = r11eval.load_e1_prompt_hashes()
    e2_info = r11eval.load_e2_prompt_hashes()
    e3_info = r11eval.load_e3_prompt_hashes()
    e4_info = r11eval.load_e4_prompt_hashes()
    e5_info = r11eval.load_e5_prompt_hashes()
    e6_info = r11eval.load_e6_prompt_hashes()
    manifest, file_sha = r11eval.load_manifest_file(E7_MANIFEST_PATH)
    return {
        "data_dir": data_dir,
        "tokenizer": tokenizer,
        "raw_splits": raw_splits,
        "source_shas": source_shas,
        "raw_aug": raw_aug,
        "legacy_eval": legacy_eval,
        "e1_info": e1_info,
        "e2_info": e2_info,
        "e3_info": e3_info,
        "e4_info": e4_info,
        "e5_info": e5_info,
        "e6_info": e6_info,
        "manifest": manifest,
        "file_sha": file_sha,
    }


@pytest.fixture(scope="module")
def verified(setup):
    return r11eval.verify_e7_manifest(
        setup["manifest"], setup["data_dir"],
        tokenizer=setup["tokenizer"],
        expected_manifest_sha=r11eval.EXPECTED_E7_MANIFEST_SHA,
        expected_canonical_sha=r11eval.EXPECTED_E7_CANONICAL_SHA)


def test_e7_manifest_file_shas_and_counts(setup, verified):
    manifest = setup["manifest"]
    raw = E7_MANIFEST_PATH.read_bytes()
    assert b"\r\n" not in raw
    file_sha = hashlib.sha256(raw).hexdigest()
    assert file_sha == setup["file_sha"] == r11eval.EXPECTED_E7_MANIFEST_SHA
    assert file_sha == (
        "b9a4578e2028db51abfe0d68cdbc793fec636d98c3fab2abf18d12ec4f30a4cd")
    assert r11agg.EXPECTED_MANIFEST_SHA == r11eval.EXPECTED_E7_MANIFEST_SHA
    assert r11agg.EXPECTED_EVAL_SHA == r11eval.EXPECTED_E7_CANONICAL_SHA
    assert manifest["round"] == 11
    assert manifest["name"] == "jepa_applied_round11_eval"
    assert manifest["split_version"] == "skills_v24_applied_round11_eval_v1"
    assert manifest["split_seed"] == 20261230
    assert manifest["seed"] == 20261230
    assert manifest["prereg"] == "docs/JEPA_APPLIED_ROUND11_PREREG.md"
    assert manifest["canonical_eval_sha256"] == (
        r11eval.EXPECTED_E7_CANONICAL_SHA)
    assert manifest["eval_sha256"] == r11eval.EXPECTED_E7_CANONICAL_SHA
    assert manifest["canonical_eval_sha256"] == (
        "5af45c2d16f84c1e2dcd55b430a379f70dc858f97755fde1c55e7a7691cc5d1f")
    assert manifest["counts"]["arith_eval"] == 360
    assert manifest["counts"]["date_eval"] == 360
    assert manifest["counts"]["total"] == 720
    assert len(manifest["rows"]["arith"]) == 360
    assert len(manifest["rows"]["date"]) == 360
    det = manifest["split_audit"]["deterministic"]
    assert det == {
        "checked": 720,
        "deterministic_handled": 0,
        "route_mismatches": 0,
        "ok": True,
    }
    assert manifest["rows"]["arith"][0]["id"] == "applied-round11-eval-arith-0000"
    assert manifest["rows"]["date"][0]["id"] == "applied-round11-eval-date-0000"
    assert verified["e7_manifest_verified"] is True
    assert verified["canonical_eval_sha256"] == (
        r11eval.EXPECTED_E7_CANONICAL_SHA)
    assert verified["deterministic"] == det
    assert len(verified["examples"]["arith"]) == 360
    assert len(verified["examples"]["date"]) == 360
    assert verified["holdout_mix_opened"] is False
    assert manifest["provenance"]["e4_prompt_hashes_reference"] == {
        "path": "research/jepa_applied_round9_e4_prompt_hashes.json",
        "sha256": (
            "0107f5541f6524e9f017863f5ffce3718bbe0fd95135a32e0e726580cecc2825"),
        "source_manifest": (
            "research/jepa_applied_round8_eval_manifest.json"),
        "source_manifest_sha256": (
            "1932c8ea7fd5935607ba566c3cae2ce93ee6976e08fd28bd5840a53909253738"),
        "e4_canonical_sha256": (
            "0d3b92755010744492c09267fb5f1fd4d500d982e79e5d2e8e1a2b29eedaf008"),
    }
    assert manifest["provenance"]["e5_prompt_hashes_reference"] == {
        "path": "research/jepa_applied_round10_e5_prompt_hashes.json",
        "sha256": (
            "3b61b8758e790d4254585a114b07f2a317bcdb350d23b98396fb996be3d5573c"),
        "source_manifest": (
            "research/jepa_applied_round9_eval_manifest.json"),
        "source_manifest_sha256": (
            "77e6005736f39494116b2ac5b38f63e00ea761015dd7086b9b9e4c52c7e2c054"),
        "e5_canonical_sha256": (
            "a4a8729adb00501d608b33b4965efc33612bcae5b3b8d755ba15356ae8726d38"),
    }
    assert manifest["provenance"]["e6_prompt_hashes_reference"] == {
        "path": "research/jepa_applied_round11_e6_prompt_hashes.json",
        "sha256": (
            "1defc75e4cb24d3c79b4ca595a0683d620af7f0742d4a783b39ac4489cc1e071"),
        "source_manifest": (
            "research/jepa_applied_round10_eval_manifest.json"),
        "source_manifest_sha256": (
            "44098955e0783e80294f0b267d9e4802a4a94415885a0858b6ea70dd122d2389"),
        "e6_canonical_sha256": (
            "4c790d6e3eda71d5a00f052cd3ef75893ab9556d5657cdeab59faab5f384c608"),
    }
    for rows_key, overlap_key in (
            ("product_e4_eval_rows", "overlap_with_product_e4_eval"),
            ("product_e5_eval_rows", "overlap_with_product_e5_eval"),
            ("product_e6_eval_rows", "overlap_with_product_e6_eval")):
        assert manifest["split_audit"][rows_key] == 720
        assert manifest["split_audit"][overlap_key] == 0
    assert verified["overlap"] == {
        "source_train_dev_eval": 0,
        "round5_aug": 0,
        "legacy_round5_eval": 0,
        "product_e1": 0,
        "product_e2": 0,
        "product_e3": 0,
        "product_e4": 0,
        "product_e5": 0,
        "product_e6": 0,
        "internal_prompt": 0,
        "internal_id": 0,
    }
    for family in r1.FAMILIES:
        assert verified["overlap"]["product_e1"] == 0
        assert verified["overlap"]["product_e2"] == 0
        assert verified["overlap"]["product_e3"] == 0
        assert verified["overlap"]["product_e4"] == 0
        assert verified["overlap"]["product_e5"] == 0
        assert verified["overlap"]["product_e6"] == 0


def test_prompt_hash_references_e6_and_e7(setup):
    manifest = setup["manifest"]
    # E6 reference generated from frozen Round10 E6 manifest.
    e6_raw = E6_PROMPT_HASHES_PATH.read_bytes()
    assert b"\r\n" not in e6_raw
    assert hashlib.sha256(e6_raw).hexdigest() == (
        "1defc75e4cb24d3c79b4ca595a0683d620af7f0742d4a783b39ac4489cc1e071")
    assert r11eval.E6_PROMPT_HASHES_SHA == (
        "1defc75e4cb24d3c79b4ca595a0683d620af7f0742d4a783b39ac4489cc1e071")
    e6_ref = json.loads(e6_raw.decode("utf-8"))
    assert set(e6_ref) == {
        "e6_canonical_sha256", "families", "source_manifest",
        "source_manifest_sha256"}
    assert e6_ref["source_manifest"] == (
        "research/jepa_applied_round10_eval_manifest.json")
    assert e6_ref["source_manifest_sha256"] == (
        "44098955e0783e80294f0b267d9e4802a4a94415885a0858b6ea70dd122d2389")
    assert e6_ref["e6_canonical_sha256"] == (
        "4c790d6e3eda71d5a00f052cd3ef75893ab9556d5657cdeab59faab5f384c608")
    e6_manifest = json.loads(E6_MANIFEST_PATH.read_text(encoding="utf-8"))
    for family in r1.FAMILIES:
        expected_hashes = sorted(
            r11eval._prompt_hash(row["prompt"])
            for row in e6_manifest["rows"][family])
        assert e6_ref["families"][family] == expected_hashes
        assert len(expected_hashes) == 360
        assert len(set(expected_hashes)) == 360
    assert len(set(e6_ref["families"]["arith"])
               | set(e6_ref["families"]["date"])) == 720
    # E7 reference generated from frozen Round11 E7 manifest.
    e7_raw = E7_PROMPT_HASHES_PATH.read_bytes()
    assert b"\r\n" not in e7_raw
    assert hashlib.sha256(e7_raw).hexdigest() == (
        "a4171ee8e8826951a4ad8a7be6f8c75adf7cb5468b98d6df6122d591d1594b01")
    assert r11eval.E7_PROMPT_HASHES_SHA == (
        "a4171ee8e8826951a4ad8a7be6f8c75adf7cb5468b98d6df6122d591d1594b01")
    e7_ref = json.loads(e7_raw.decode("utf-8"))
    assert set(e7_ref) == {
        "e7_canonical_sha256", "families", "source_manifest",
        "source_manifest_sha256"}
    assert e7_ref["source_manifest"] == (
        "research/jepa_applied_round11_eval_manifest.json")
    assert e7_ref["source_manifest_sha256"] == (
        "b9a4578e2028db51abfe0d68cdbc793fec636d98c3fab2abf18d12ec4f30a4cd")
    assert e7_ref["e7_canonical_sha256"] == (
        "5af45c2d16f84c1e2dcd55b430a379f70dc858f97755fde1c55e7a7691cc5d1f")
    for family in r1.FAMILIES:
        expected_hashes = sorted(
            r11eval._prompt_hash(row["prompt"])
            for row in manifest["rows"][family])
        assert e7_ref["families"][family] == expected_hashes
        assert len(expected_hashes) == 360
        assert len(set(expected_hashes)) == 360
    assert len(set(e7_ref["families"]["arith"])
               | set(e7_ref["families"]["date"])) == 720


def test_e7_generator_deterministic_regeneration_and_zero_overlap(setup):
    raw_splits = setup["raw_splits"]
    raw_aug = setup["raw_aug"]
    legacy_eval = setup["legacy_eval"]
    e1_info = setup["e1_info"]
    e2_info = setup["e2_info"]
    e3_info = setup["e3_info"]
    e4_info = setup["e4_info"]
    e5_info = setup["e5_info"]
    e6_info = setup["e6_info"]
    rows = r11eval.generate_e7_rows(
        raw_splits, raw_aug, legacy_eval, e1_info["all"], e2_info["all"],
        e3_info["all"], e4_info["all"], e5_info["all"], e6_info["all"])
    assert rows == setup["manifest"]["rows"]
    rows_again = r11eval.generate_e7_rows(
        raw_splits, raw_aug, legacy_eval, e1_info["all"], e2_info["all"],
        e3_info["all"], e4_info["all"], e5_info["all"], e6_info["all"])
    assert rows_again == rows

    # Full manifest regeneration is byte-identical to the frozen file.
    manifest2, meta2 = r11eval.build_e7_manifest(setup["data_dir"])
    raw2 = r11eval.serialize_manifest(manifest2)
    assert raw2 == E7_MANIFEST_PATH.read_bytes()
    assert hashlib.sha256(raw2).hexdigest() == (
        r11eval.EXPECTED_E7_MANIFEST_SHA)
    assert meta2["canonical_eval_sha256"] == (
        r11eval.EXPECTED_E7_CANONICAL_SHA)

    # Zero overlap with every excluded set and internally.
    source_prompts = {
        r1.normalize_prompt(r["prompt"])
        for split in ("train", "dev", "eval")
        for family in r1.FAMILIES
        for r in raw_splits[split][family]}
    aug_prompts = {
        r1.normalize_prompt(r["prompt"])
        for family in r1.FAMILIES for r in raw_aug[family]}
    legacy_prompts = {
        r1.normalize_prompt(r["prompt"])
        for family in r1.FAMILIES for r in legacy_eval[family]}
    e7_prompt_hashes = {
        r11eval._prompt_hash(r["prompt"])
        for family in r1.FAMILIES for r in rows[family]}
    e7_prompts_norm = {
        r1.normalize_prompt(r["prompt"])
        for family in r1.FAMILIES for r in rows[family]}
    assert len(e7_prompt_hashes) == 720
    assert len(e7_prompts_norm) == 720
    source_hashes = {r11eval._prompt_hash(p) for p in source_prompts}
    aug_hashes = {r11eval._prompt_hash(p) for p in aug_prompts}
    legacy_hashes = {r11eval._prompt_hash(p) for p in legacy_prompts}
    assert len(source_hashes & e7_prompt_hashes) == 0
    assert len(aug_hashes & e7_prompt_hashes) == 0
    assert len(legacy_hashes & e7_prompt_hashes) == 0
    assert len(e1_info["all"] & e7_prompt_hashes) == 0
    assert len(e2_info["all"] & e7_prompt_hashes) == 0
    assert len(e3_info["all"] & e7_prompt_hashes) == 0
    assert len(e4_info["all"] & e7_prompt_hashes) == 0
    assert len(e5_info["all"] & e7_prompt_hashes) == 0
    assert len(e6_info["all"] & e7_prompt_hashes) == 0
    assert len(legacy_prompts & e7_prompts_norm) == 0
    assert len(source_prompts & e7_prompts_norm) == 0
    assert len(aug_prompts & e7_prompts_norm) == 0
    assert len(e1_info["all"]) == 720
    assert {f: len(e1_info["families"][f]) for f in r1.FAMILIES} == {
        "arith": 360, "date": 360}
    assert len(e2_info["all"]) == 720
    assert {f: len(e2_info["families"][f]) for f in r1.FAMILIES} == {
        "arith": 360, "date": 360}
    assert e2_info["source_manifest_sha256"] == (
        "2ef754d7d466031facc2f16a262d5852d29c945b4968cb834b93a19bcff08f2c")
    assert e2_info["e2_canonical_sha256"] == (
        "abef082944395e2d38934b6471f902e222a3cf435b96064b98e4834bea34ce62")
    assert len(e3_info["all"]) == 720
    assert {f: len(e3_info["families"][f]) for f in r1.FAMILIES} == {
        "arith": 360, "date": 360}
    assert e3_info["file_sha256"] == (
        "ded231d274480e9394b777f677911e9702e95b1eee527a4f5418b92989998148")
    assert e3_info["source_manifest"] == (
        "research/jepa_applied_round7_eval_manifest.json")
    assert e3_info["source_manifest_sha256"] == (
        "eb084975e992e258c367d055be36a7d06c19a2bb74841591a3466b880d52fa23")
    assert e3_info["e3_canonical_sha256"] == (
        "96830c674fd5c6ab7240f512ff4cc6338d24c7b3658f479c6460971534468a0a")
    raw_e3 = json.loads((ROOT / "research" / (
        "jepa_applied_round8_e3_prompt_hashes.json")).read_text(encoding="utf-8"))
    assert all(raw_e3["families"][f] == sorted(raw_e3["families"][f])
               for f in r1.FAMILIES)

    source_ids = {
        str(r["id"]) for split in ("train", "dev", "eval")
        for family in r1.FAMILIES for r in raw_splits[split][family]}
    legacy_ids = {
        str(r["id"]) for family in r1.FAMILIES for r in legacy_eval[family]}
    e7_ids = {str(r["id"]) for family in r1.FAMILIES for r in rows[family]}
    assert len(e7_ids) == 720
    assert not (e7_ids & source_ids)
    assert not (e7_ids & legacy_ids)
    assert not (set(e1_info["all"]) & e7_prompt_hashes)
    assert not (set(e2_info["all"]) & e7_prompt_hashes)
    assert not (set(e3_info["all"]) & e7_prompt_hashes)
    assert not (set(e4_info["all"]) & e7_prompt_hashes)
    assert not (set(e5_info["all"]) & e7_prompt_hashes)
    assert not (set(e6_info["all"]) & e7_prompt_hashes)
    for info, ref_name, manifest_name, manifest_sha, canon_key, canon_sha in (
        (e4_info, "jepa_applied_round9_e4_prompt_hashes.json",
         "research/jepa_applied_round8_eval_manifest.json",
         "1932c8ea7fd5935607ba566c3cae2ce93ee6976e08fd28bd5840a53909253738",
         "e4_canonical_sha256",
         "0d3b92755010744492c09267fb5f1fd4d500d982e79e5d2e8e1a2b29eedaf008"),
        (e5_info, "jepa_applied_round10_e5_prompt_hashes.json",
         "research/jepa_applied_round9_eval_manifest.json",
         "77e6005736f39494116b2ac5b38f63e00ea761015dd7086b9b9e4c52c7e2c054",
         "e5_canonical_sha256",
         "a4a8729adb00501d608b33b4965efc33612bcae5b3b8d755ba15356ae8726d38"),
        (e6_info, "jepa_applied_round11_e6_prompt_hashes.json",
         "research/jepa_applied_round10_eval_manifest.json",
         "44098955e0783e80294f0b267d9e4802a4a94415885a0858b6ea70dd122d2389",
         "e6_canonical_sha256",
         "4c790d6e3eda71d5a00f052cd3ef75893ab9556d5657cdeab59faab5f384c608"),
    ):
        assert len(info["all"]) == 720
        assert {f: len(info["families"][f]) for f in r1.FAMILIES} == {
            "arith": 360, "date": 360}
        assert info["source_manifest"] == manifest_name
        assert info["source_manifest_sha256"] == manifest_sha
        assert info[canon_key] == canon_sha
        raw = json.loads((ROOT / "research" / ref_name).read_text(
            encoding="utf-8"))
        assert all(raw["families"][f] == sorted(raw["families"][f])
                   for f in r1.FAMILIES)
    # E7 prompt-hash reference regeneration is byte-identical to the frozen
    # file and matches the E7 manifest rows.
    e7_ref = json.loads(E7_PROMPT_HASHES_PATH.read_text(encoding="utf-8"))
    for family in r1.FAMILIES:
        want = sorted(r11eval._prompt_hash(row["prompt"])
                      for row in setup["manifest"]["rows"][family])
        assert e7_ref["families"][family] == want
    assert e7_ref["source_manifest"] == (
        "research/jepa_applied_round11_eval_manifest.json")
    assert e7_ref["source_manifest_sha256"] == (
        r11eval.EXPECTED_E7_MANIFEST_SHA)
    assert e7_ref["e7_canonical_sha256"] == (
        r11eval.EXPECTED_E7_CANONICAL_SHA)
    e7_payload = {
        "e7_canonical_sha256": r11eval.EXPECTED_E7_CANONICAL_SHA,
        "families": {
            family: sorted(
                r11eval._prompt_hash(row["prompt"])
                for row in setup["manifest"]["rows"][family])
            for family in r1.FAMILIES},
        "source_manifest": "research/jepa_applied_round11_eval_manifest.json",
        "source_manifest_sha256": r11eval.EXPECTED_E7_MANIFEST_SHA,
    }
    e7_raw = (
        json.dumps(e7_payload, indent=1, sort_keys=True, ensure_ascii=False)
        + "\n").encode("utf-8")
    assert e7_raw == E7_PROMPT_HASHES_PATH.read_bytes()


def test_e7_template_quotas_and_token_audit(setup, verified):
    manifest = setup["manifest"]
    assert r11eval.E7_FAMILY_TEMPLATE_QUOTAS == {
        "arith": {
            "a1": 46, "a2": 48, "a3": 46, "a4": 43,
            "a5": 44, "a6": 44, "a7": 45, "a8": 44},
        "date": {"d1": 150, "d2": 152, "d3": 29, "d4": 29},
    }
    assert sum(r11eval.E7_FAMILY_TEMPLATE_QUOTAS["arith"].values()) == 360
    assert sum(r11eval.E7_FAMILY_TEMPLATE_QUOTAS["date"].values()) == 360
    for family in r1.FAMILIES:
        assert r11eval.template_counts(manifest["rows"][family]) == (
            r11eval.E7_FAMILY_TEMPLATE_QUOTAS[family])
        assert manifest["templates"][f"{family}_eval"] == (
            r11eval.E7_FAMILY_TEMPLATE_QUOTAS[family])
        assert manifest["template_quotas"][family] == (
            r11eval.E7_FAMILY_TEMPLATE_QUOTAS[family])
        audit = manifest["token_length_audit"][family]
        assert audit["rows"] == 360
        assert audit["max_prompt_tokens"] > 0
        assert audit["max_masked_step_tokens"] > 0
        assert audit["max_final_tokens_with_eos"] > 0
    examples = verified["examples"]
    assert r11eval._token_audit(examples) == manifest["token_length_audit"]
    # Rows use the same frozen v24 templates and train-only date pool.
    assert manifest["provenance"]["date_pool_size"] == 244
    dates = [r["final"] for r in manifest["rows"]["date"]]
    start_dates = [
        re.search(r"\d{4}-\d{2}-\d{2}", r["prompt"]).group(0)
        for r in manifest["rows"]["date"]]
    assert all(d in set(r11eval.R5_DATE_POOL) for d in start_dates)
    assert all(re.fullmatch(r"\d{4}-\d{2}-\d{2}", d) for d in dates)
    assert all(r["final"] == r["check"]["value"]
               for r in manifest["rows"]["date"])
    assert not (set(r11eval.R5_DATE_POOL) & set(v24.HOLDOUT_DATES))
    assert all(r["check"]["kind"] == "integer"
               for r in manifest["rows"]["arith"])
    assert all(r["check"]["kind"] == "iso_date"
               for r in manifest["rows"]["date"])


def test_e7_manifest_tamper_rejection(setup):
    manifest = setup["manifest"]
    data_dir = setup["data_dir"]
    tokenizer = setup["tokenizer"]

    # Cheap structural rejections before recomputation.
    bad = copy.deepcopy(manifest)
    bad["split_seed"] = 20261225
    with pytest.raises(ValueError, match="split_seed"):
        r11eval.verify_e7_manifest(bad, data_dir, tokenizer=tokenizer)
    bad = copy.deepcopy(manifest)
    bad["rows"]["arith"][0]["id"] = "product-eval-arith-0000"
    with pytest.raises(ValueError, match="id sequence"):
        r11eval.verify_e7_manifest(bad, data_dir, tokenizer=tokenizer)
    bad = copy.deepcopy(manifest)
    bad["rows"]["arith"] = bad["rows"]["arith"][:-1]
    with pytest.raises(ValueError, match="row count"):
        r11eval.verify_e7_manifest(bad, data_dir, tokenizer=tokenizer)
    bad = copy.deepcopy(manifest)
    bad["rows"]["date"][1]["prompt"] = bad["rows"]["date"][0]["prompt"]
    with pytest.raises(ValueError, match="duplicate prompts"):
        r11eval.verify_e7_manifest(bad, data_dir, tokenizer=tokenizer)
    bad = copy.deepcopy(manifest)
    bad["counts"]["total"] = 719
    with pytest.raises(ValueError, match="counts mismatch"):
        r11eval.verify_e7_manifest(bad, data_dir, tokenizer=tokenizer)
    bad = copy.deepcopy(manifest)
    bad["templates"]["arith_eval"]["a1"] = 47
    with pytest.raises(ValueError, match="template table"):
        r11eval.verify_e7_manifest(bad, data_dir, tokenizer=tokenizer)
    with pytest.raises(ValueError, match="expected"):
        r11eval.verify_e7_manifest(
            manifest, data_dir, tokenizer=tokenizer,
            expected_manifest_sha="0" * 64)

    # Deep rejections after recomputation.
    bad = copy.deepcopy(manifest)
    bad["eval_sha256"] = "0" * 64
    with pytest.raises(ValueError, match="eval_sha256|canonical"):
        r11eval.verify_e7_manifest(bad, data_dir, tokenizer=tokenizer)
    bad = copy.deepcopy(manifest)
    bad["rows_sha256"]["arith"] = "0" * 64
    with pytest.raises(ValueError, match="rows_sha256"):
        r11eval.verify_e7_manifest(bad, data_dir, tokenizer=tokenizer)
    bad = copy.deepcopy(manifest)
    bad["split_audit"]["overlap_with_product_e1_eval"] = 1
    with pytest.raises(ValueError, match="split_audit"):
        r11eval.verify_e7_manifest(bad, data_dir, tokenizer=tokenizer)
    bad = copy.deepcopy(manifest)
    bad["split_audit"]["overlap_with_product_e2_eval"] = 1
    with pytest.raises(ValueError, match="split_audit"):
        r11eval.verify_e7_manifest(bad, data_dir, tokenizer=tokenizer)
    bad = copy.deepcopy(manifest)
    bad["split_audit"]["overlap_with_product_e3_eval"] = 1
    with pytest.raises(ValueError, match="split_audit"):
        r11eval.verify_e7_manifest(bad, data_dir, tokenizer=tokenizer)
    bad = copy.deepcopy(manifest)
    bad["split_audit"]["overlap_with_product_e4_eval"] = 1
    with pytest.raises(ValueError, match="split_audit"):
        r11eval.verify_e7_manifest(bad, data_dir, tokenizer=tokenizer)
    bad = copy.deepcopy(manifest)
    bad["split_audit"]["overlap_with_product_e5_eval"] = 1
    with pytest.raises(ValueError, match="split_audit"):
        r11eval.verify_e7_manifest(bad, data_dir, tokenizer=tokenizer)
    bad = copy.deepcopy(manifest)
    bad["split_audit"]["overlap_with_product_e6_eval"] = 1
    with pytest.raises(ValueError, match="split_audit"):
        r11eval.verify_e7_manifest(bad, data_dir, tokenizer=tokenizer)
    bad = copy.deepcopy(manifest)
    bad["provenance"]["e6_prompt_hashes_reference"]["sha256"] = "0" * 64
    with pytest.raises(ValueError, match="provenance e6"):
        r11eval.verify_e7_manifest(bad, data_dir, tokenizer=tokenizer)
    bad = copy.deepcopy(manifest)
    bad["name"] = "jepa_applied_round10_eval"
    with pytest.raises(ValueError, match="name"):
        r11eval.verify_e7_manifest(bad, data_dir, tokenizer=tokenizer)
    bad = copy.deepcopy(manifest)
    bad["round"] = 10
    with pytest.raises(ValueError, match="round"):
        r11eval.verify_e7_manifest(bad, data_dir, tokenizer=tokenizer)
    with pytest.raises(ValueError, match="canonical SHA"):
        r11eval.verify_e7_manifest(
            manifest, data_dir, tokenizer=tokenizer,
            expected_canonical_sha="0" * 64)


def test_helper_sha_lf_normalization(tmp_path):
    expected = {
        "research/jepa_applied_round1_skill_fallback.py":
            "7ae6abc4819f0a8240b0f71d78dba8a71400f19654845c7ce93bde467f79bed6",
        "research/jepa_applied_round5_skill_fallback.py":
            "74f70fe75e714278bed5b3d24e03db4cfa5fe058d2e537dedb545f96cc0ab0b0",
        "research/jepa_applied_round5_aug_manifest.json":
            "f107c02a55ac21318a175df012ead375c1953976fb429d11fd2418d6e6fd2cf2",
        "research/skill_acquisition_v24.py":
            "8bf274b2c197bc8f5594e2ddea27ab7f6f35b1abd4082dbbf55ff3fcabc48ba6",
        "research/eval_skill_trace.py":
            "e9a12aa33c81628c8707d0175b7d2ea3497814955e9189584c3372b9bc95efd1",
        "research/jepa_applied_round6_e1_prompt_hashes.json":
            "33adf9df893f5176c2a8a23602e8327e47c2835eeaf39997ee41886c2e5589f2",
        "research/jepa_applied_round7_e2_prompt_hashes.json":
            "c841de75e8784c0edda091e62fa97cd398e8fd1bc8cbd8b4d28bd89c61112ac7",
        "research/jepa_applied_round6_eval_manifest.json":
            "2ef754d7d466031facc2f16a262d5852d29c945b4968cb834b93a19bcff08f2c",
        "research/jepa_applied_round8_e3_prompt_hashes.json":
            "ded231d274480e9394b777f677911e9702e95b1eee527a4f5418b92989998148",
        "research/jepa_applied_round7_eval_manifest.json":
            "eb084975e992e258c367d055be36a7d06c19a2bb74841591a3466b880d52fa23",
        "research/jepa_applied_round9_e4_prompt_hashes.json":
            "0107f5541f6524e9f017863f5ffce3718bbe0fd95135a32e0e726580cecc2825",
        "research/jepa_applied_round8_eval_manifest.json":
            "1932c8ea7fd5935607ba566c3cae2ce93ee6976e08fd28bd5840a53909253738",
        "research/jepa_applied_round10_e5_prompt_hashes.json":
            "3b61b8758e790d4254585a114b07f2a317bcdb350d23b98396fb996be3d5573c",
        "research/jepa_applied_round9_eval_manifest.json":
            "77e6005736f39494116b2ac5b38f63e00ea761015dd7086b9b9e4c52c7e2c054",
        "research/jepa_applied_round11_e6_prompt_hashes.json":
            "1defc75e4cb24d3c79b4ca595a0683d620af7f0742d4a783b39ac4489cc1e071",
        "research/jepa_applied_round10_eval_manifest.json":
            "44098955e0783e80294f0b267d9e4802a4a94415885a0858b6ea70dd122d2389",
    }
    assert r11eval.HELPER_FILE_SHAS == expected
    assert r11eval.verify_helper_shas(ROOT) == expected

    # Copy helpers as LF -> passes; copy as CRLF -> also passes because
    # verification LF-normalizes bytes.
    for rel in expected:
        raw = (ROOT / rel).read_bytes().replace(b"\r\n", b"\n")
        dst = tmp_path / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(raw.replace(b"\n", b"\r\n"))
        assert hashlib.sha256(dst.read_bytes()).hexdigest() != expected[rel]
    assert r11eval.verify_helper_shas(tmp_path) == expected
    # Unchanged checked-out E1/E2 references match their LF-normalized pins;
    # the new E3 prompt-hash reference in this worktree is LF with a raw LF SHA.
    e1_raw = (ROOT / "research/jepa_applied_round6_e1_prompt_hashes.json").read_bytes()
    assert hashlib.sha256(e1_raw.replace(b"\r\n", b"\n")).hexdigest() == (
        expected["research/jepa_applied_round6_e1_prompt_hashes.json"])
    e2_raw = (ROOT / "research/jepa_applied_round7_e2_prompt_hashes.json").read_bytes()
    assert hashlib.sha256(e2_raw.replace(b"\r\n", b"\n")).hexdigest() == expected[
        "research/jepa_applied_round7_e2_prompt_hashes.json"]
    e3_raw = (ROOT / "research/jepa_applied_round8_e3_prompt_hashes.json").read_bytes()
    assert hashlib.sha256(e3_raw.replace(b"\r\n", b"\n")).hexdigest() == expected[
        "research/jepa_applied_round8_e3_prompt_hashes.json"]
    for ref_name in ("jepa_applied_round9_e4_prompt_hashes.json",
                     "jepa_applied_round10_e5_prompt_hashes.json",
                     "jepa_applied_round11_e6_prompt_hashes.json"):
        raw = (ROOT / "research" / ref_name).read_bytes()
        assert hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest() == expected[
            "research/" + ref_name]
    # New E6/E7 references in this worktree are LF with raw LF SHAs.
    e6_raw = E6_PROMPT_HASHES_PATH.read_bytes()
    assert b"\r\n" not in e6_raw
    assert hashlib.sha256(e6_raw).hexdigest() == expected[
        "research/jepa_applied_round11_e6_prompt_hashes.json"]
    e7_raw = E7_PROMPT_HASHES_PATH.read_bytes()
    assert b"\r\n" not in e7_raw
    assert hashlib.sha256(e7_raw).hexdigest() == (
        "a4171ee8e8826951a4ad8a7be6f8c75adf7cb5468b98d6df6122d591d1594b01")
    # Mutating a non-newline byte fails.
    bad = tmp_path / "research/jepa_applied_round5_skill_fallback.py"
    bad.write_bytes(bad.read_bytes() + b"# tamper\n")
    with pytest.raises(ValueError, match="helper SHA mismatch"):
        r11eval.verify_helper_shas(tmp_path)

    # Frozen R5 aug / legacy eval pins.
    assert r11eval.R5_AUG_MANIFEST_SHA == expected[
        "research/jepa_applied_round5_aug_manifest.json"]
    assert r11eval.R5_AUG_CANONICAL_SHA == (
        "992f48fc87cefe2bf946b98add90ef80458ae0d2e36b629ee40067b382ca775c")
    assert r11eval.R5_AUG_ROWS_SHA == {
        "arith": "10e7a4627de3a048711db4063c3fa2519a8f18e9cdf4e54686f618ecbcf09274",
        "date": "c1afa276c67e4f4d164b0945c2f12a4b8244a7d948b4153ae8030c5df8193473",
    }
    assert r11eval.LEGACY_ROUND5_EVAL_MANIFEST_SHA == (
        "aa30e93c863333f4fd1930af0d6d1134ce5e40455a73c11eda42f278f2a69dc2")
    assert r11eval.LEGACY_ROUND5_EVAL_CANONICAL_SHA == (
        "1d54792e24df5cfad3b76d8d9faf52b39de85275878b5ed67c08a626162e1624")
    assert r11eval.E1_PROMPT_HASHES_SHA == expected[
        "research/jepa_applied_round6_e1_prompt_hashes.json"]
    assert r11eval.E2_PROMPT_HASHES_SHA == expected[
        "research/jepa_applied_round7_e2_prompt_hashes.json"]
    assert r11eval.E2_SOURCE_MANIFEST_SHA == expected[
        "research/jepa_applied_round6_eval_manifest.json"]
    assert r11eval.E2_CANONICAL_SHA == (
        "abef082944395e2d38934b6471f902e222a3cf435b96064b98e4834bea34ce62")
    assert r11eval.E3_PROMPT_HASHES_SHA == expected[
        "research/jepa_applied_round8_e3_prompt_hashes.json"]
    assert r11eval.E3_SOURCE_MANIFEST == (
        "research/jepa_applied_round7_eval_manifest.json")
    assert r11eval.E3_SOURCE_MANIFEST_SHA == expected[
        "research/jepa_applied_round7_eval_manifest.json"]
    assert r11eval.E3_CANONICAL_SHA == (
        "96830c674fd5c6ab7240f512ff4cc6338d24c7b3658f479c6460971534468a0a")
    assert r11eval.E4_PROMPT_HASHES_SHA == expected[
        "research/jepa_applied_round9_e4_prompt_hashes.json"]
    assert r11eval.E4_SOURCE_MANIFEST == (
        "research/jepa_applied_round8_eval_manifest.json")
    assert r11eval.E4_SOURCE_MANIFEST_SHA == expected[
        "research/jepa_applied_round8_eval_manifest.json"]
    assert r11eval.E4_CANONICAL_SHA == (
        "0d3b92755010744492c09267fb5f1fd4d500d982e79e5d2e8e1a2b29eedaf008")
    assert r11eval.E5_PROMPT_HASHES_SHA == expected[
        "research/jepa_applied_round10_e5_prompt_hashes.json"]
    assert r11eval.E5_SOURCE_MANIFEST == (
        "research/jepa_applied_round9_eval_manifest.json")
    assert r11eval.E5_SOURCE_MANIFEST_SHA == expected[
        "research/jepa_applied_round9_eval_manifest.json"]
    assert r11eval.E5_CANONICAL_SHA == (
        "a4a8729adb00501d608b33b4965efc33612bcae5b3b8d755ba15356ae8726d38")
    assert r11eval.E6_PROMPT_HASHES_SHA == expected[
        "research/jepa_applied_round11_e6_prompt_hashes.json"]
    assert r11eval.E6_SOURCE_MANIFEST == (
        "research/jepa_applied_round10_eval_manifest.json")
    assert r11eval.E6_SOURCE_MANIFEST_SHA == expected[
        "research/jepa_applied_round10_eval_manifest.json"]
    assert r11eval.E6_CANONICAL_SHA == (
        "4c790d6e3eda71d5a00f052cd3ef75893ab9556d5657cdeab59faab5f384c608")
    assert r11eval.EXPECTED_E7_MANIFEST_SHA == (
        "b9a4578e2028db51abfe0d68cdbc793fec636d98c3fab2abf18d12ec4f30a4cd")
    assert r11eval.EXPECTED_E7_CANONICAL_SHA == (
        "5af45c2d16f84c1e2dcd55b430a379f70dc858f97755fde1c55e7a7691cc5d1f")
    assert r11eval.E7_PROMPT_HASHES_SHA == (
        "a4171ee8e8826951a4ad8a7be6f8c75adf7cb5468b98d6df6122d591d1594b01")


class _ZeroPredictor(torch.nn.Module):
    def forward(self, h):
        return torch.zeros_like(h)


class _StubExecutor(torch.nn.Module):
    def __init__(self, h_seq, mode="teacher", predictor=None, residual=True):
        super().__init__()
        self.dim = 2
        self.jepa_target_mode = mode
        self.h_seq = h_seq
        self.jepa_predictor = (
            torch.nn.Identity() if predictor is None else predictor)
        if residual is not None:
            self.jepa_predictor_residual = residual

    def rollout(self, prompt_ids, prompt_mask, step_ids, step_mask):
        return self.h_seq

    def decode_logits(self, h, target_ids):
        return torch.zeros(h.shape[0], target_ids.shape[1], 4)


def _stub_batch(lengths, teacher_latents, steps):
    batch = len(lengths)
    return {
        "prompt_ids": torch.zeros(batch, 2, dtype=torch.long),
        "prompt_mask": torch.ones(batch, 2),
        "step_ids": torch.zeros(batch, steps, 1, dtype=torch.long),
        "step_mask": torch.ones(batch, steps, 1),
        "result_ids": torch.ones(batch, steps, 1, dtype=torch.long),
        "result_mask": torch.ones(batch, steps, 1),
        "lengths": torch.tensor(lengths),
        "teacher_latents": torch.tensor(teacher_latents),
    }


def test_date_one_step_loss_residual_formula():
    # Date rows have 1 valid step (non-final set empty); residual predictor
    # pred_valid = h_valid + predictor(h_valid) is used for base MSE.
    h_seq = torch.tensor([
        [[1.0, 0.0]],
        [[4.0, 0.0]],
    ], requires_grad=True)
    batch = _stub_batch([1, 1], [
        [[1.0, 2.0]],
        [[5.0, 6.0]],
    ], steps=1)
    identity_stub = _StubExecutor(h_seq)
    total11, parts11 = r11.round11_compute_loss(
        identity_stub, batch, torch.device("cpu"), use_latent=True,
        dense_ce=False, sigreg_weight=0.1, jepa_weight=2.0)
    h_valid = torch.tensor([[1.0, 0.0], [4.0, 0.0]])
    target_valid = torch.tensor([[1.0, 2.0], [5.0, 6.0]])
    pred_residual = h_valid + h_valid  # Identity predictor -> 2 * h
    expected_jepa = float(torch.mean((pred_residual - target_valid) ** 2))
    assert abs(parts11["jepa"] - expected_jepa) < 1e-6
    expected_total = (
        float(parts11["ce"]) + 2.0 * expected_jepa
        + 0.1 * float(parts11["sigreg"]))
    assert abs(float(total11.detach()) - expected_total) < 1e-5
    # Date-only batch has no non-final steps: aux=1 and aux=0 are identical.
    total0, parts0 = r11.round11_compute_loss(
        identity_stub, batch, torch.device("cpu"), use_latent=True,
        dense_ce=False, sigreg_weight=0.1, jepa_weight=2.0,
        jepa_aux_nonfinal_weight=0.0)
    assert torch.equal(total11.detach(), total0.detach())
    assert parts11 == parts0
    # Zero predictor reduces to pred=h_valid, equal to Round7 with identity.
    zero_stub = _StubExecutor(h_seq, predictor=_ZeroPredictor())
    total_zero, parts_zero = r11.round11_compute_loss(
        zero_stub, batch, torch.device("cpu"), use_latent=True,
        dense_ce=False, sigreg_weight=0.1, jepa_weight=2.0)
    r7_stub = _StubExecutor(h_seq, predictor=torch.nn.Identity())
    total7, parts7 = r7.round7_compute_loss(
        r7_stub, batch, torch.device("cpu"), use_latent=True,
        dense_ce=False, sigreg_weight=0.1, jepa_weight=2.0)
    assert torch.equal(total_zero.detach(), total7.detach())
    assert parts_zero == parts7
    expected_base = float(torch.mean((h_valid - target_valid) ** 2))
    assert abs(parts_zero["jepa"] - expected_base) < 1e-6


def test_aux_nonfinal_weighting_residual_and_padded_exclusion():
    # Row 0: 2-step arith (step0 non-final weight 2, step1 final weight 1).
    # Row 1: 1-step date (step0 final weight 1; step1 padded sentinel ignored).
    h_seq = torch.tensor([
        [[1.0, 0.0], [2.0, 0.0]],
        [[4.0, 0.0], [77.0, 0.0]],
    ], requires_grad=True)
    batch = _stub_batch([2, 1], [
        [[1.0, 1.0], [3.0, 3.0]],
        [[5.0, 5.0], [999.0, 999.0]],
    ], steps=2)
    stub = _StubExecutor(h_seq)  # Identity predictor => pred = 2 * h_valid
    total, parts = r11.round11_compute_loss(
        stub, batch, torch.device("cpu"), use_latent=True,
        dense_ce=False, sigreg_weight=0.0, jepa_weight=3.0)
    # Per-step same-step MSE over dim=2 for the 3 valid steps on pred=2h.
    h_valid = torch.tensor([[1.0, 0.0], [2.0, 0.0], [4.0, 0.0]])
    target_valid = torch.tensor([[1.0, 1.0], [3.0, 3.0], [5.0, 5.0]])
    pred_valid = 2.0 * h_valid
    m0 = ((2.0 - 1.0) ** 2 + (0.0 - 1.0) ** 2) / 2.0      # 1.0 (non-final)
    m1 = ((4.0 - 3.0) ** 2 + (0.0 - 3.0) ** 2) / 2.0      # 5.0 (final)
    m2 = ((8.0 - 5.0) ** 2 + (0.0 - 5.0) ** 2) / 2.0      # 17.0 (final)
    n_valid = 3
    base = (m0 + m1 + m2) / n_valid
    expected = (m0 + m1 + m2 + 1.0 * m0) / n_valid
    assert abs(m0 - 1.0) < 1e-6 and abs(m1 - 5.0) < 1e-6
    assert abs(m2 - 17.0) < 1e-6
    assert abs(parts["jepa"] - expected) < 1e-6
    assert abs(parts["jepa"] - base) > 1e-3
    ce = float(parts["ce"])
    assert abs(float(total.detach()) - (ce + 3.0 * expected)) < 1e-5
    # Padded sentinel (999) and padded h (77) are excluded; expected = 8.0.
    assert abs(parts["jepa"] - 8.0) < 1e-6
    # No target shift: shifted targets would differ materially.
    shifted_target = torch.stack(
        [target_valid[1], target_valid[2], target_valid[2]])
    shifted_jepa = float(torch.mean((pred_valid - shifted_target) ** 2))
    assert abs(parts["jepa"] - shifted_jepa) > 1e-3
    # Explicit frozen weight 1.0 matches the default; aux=0 gives base.
    total_explicit, parts_explicit = r11.round11_compute_loss(
        stub, batch, torch.device("cpu"), use_latent=True,
        dense_ce=False, sigreg_weight=0.0, jepa_weight=3.0,
        jepa_aux_nonfinal_weight=1.0)
    assert torch.equal(total.detach(), total_explicit.detach())
    assert parts == parts_explicit
    total0, parts0 = r11.round11_compute_loss(
        stub, batch, torch.device("cpu"), use_latent=True,
        dense_ce=False, sigreg_weight=0.0, jepa_weight=3.0,
        jepa_aux_nonfinal_weight=0.0)
    assert abs(parts0["jepa"] - base) < 1e-6
    assert abs(float(total0.detach()) - (ce + 3.0 * base)) < 1e-5
    # Zero predictor + aux=0 reduces to Round7/Round1 base MSE on h_valid.
    zero_stub = _StubExecutor(h_seq, predictor=_ZeroPredictor())
    total_zero0, parts_zero0 = r11.round11_compute_loss(
        zero_stub, batch, torch.device("cpu"), use_latent=True,
        dense_ce=False, sigreg_weight=0.0, jepa_weight=3.0,
        jepa_aux_nonfinal_weight=0.0)
    r7_stub = _StubExecutor(h_seq, predictor=torch.nn.Identity())
    total7, parts7 = r7.round7_compute_loss(
        r7_stub, batch, torch.device("cpu"), use_latent=True,
        dense_ce=False, sigreg_weight=0.0, jepa_weight=3.0)
    assert torch.equal(total_zero0.detach(), total7.detach())
    assert parts_zero0 == parts7
    assert abs(parts_zero0["jepa"] - float(torch.mean(
        (h_valid - target_valid) ** 2))) < 1e-6

    # Next-step mode is explicitly rejected by the Round11 loss hook.
    bad_stub = _StubExecutor(h_seq, mode="teacher_next")
    with pytest.raises(RuntimeError, match="forbids"):
        r11.round11_compute_loss(
            bad_stub, batch, torch.device("cpu"), use_latent=True)
    # residual=False and missing residual flag are rejected by the loss hook.
    for bad_residual in (False, None):
        bad_stub = _StubExecutor(
            h_seq, predictor=_ZeroPredictor(), residual=bad_residual)
        with pytest.raises(RuntimeError, match="residual JEPA predictor"):
            r11.round11_compute_loss(
                bad_stub, batch, torch.device("cpu"), use_latent=True)
    # Missing/wrong-dim teacher latents raise.
    bad_batch = dict(batch)
    bad_batch.pop("teacher_latents")
    with pytest.raises(RuntimeError, match="teacher_latents missing"):
        r11.round11_compute_loss(
            stub, bad_batch, torch.device("cpu"), use_latent=True)
    bad_batch = dict(batch)
    bad_batch["teacher_latents"] = torch.zeros(2, 2, 3)
    with pytest.raises(RuntimeError, match="wrong dim"):
        r11.round11_compute_loss(
            stub, bad_batch, torch.device("cpu"), use_latent=True)
    # No leftover next-step shift helpers in the Round11 trainer.
    assert not hasattr(r11, "shift_teacher_targets")
    assert not hasattr(r11, "compute_loss_teacher_next")


def test_non_latent_control_loss_does_not_require_residual_marker():
    # rolece_dense/rolece_final run with use_latent=False and carry no
    # residual marker on the module; they must not hit the latent-teacher
    # residual guard.
    h_seq = torch.tensor([
        [[1.0, 0.0]],
        [[4.0, 0.0]],
    ], requires_grad=True)
    batch = _stub_batch([1, 1], [
        [[1.0, 2.0]],
        [[5.0, 6.0]],
    ], steps=1)
    control_stub = _StubExecutor(h_seq, residual=None)
    assert not hasattr(control_stub, "jepa_predictor_residual")
    total, parts = r11.round11_compute_loss(
        control_stub, batch, torch.device("cpu"), use_latent=False,
        dense_ce=False, sigreg_weight=0.1, jepa_weight=2.0)
    assert set(parts) == {"ce"}
    assert abs(float(total.detach()) - parts["ce"]) < 1e-7


def test_trainer_config_choices_params_and_augmentation(setup):
    assert r11.ROUND11_ROUND == 11
    assert r11.ROUND11_STEPS == 32000
    assert r11.ROUND11_DIM == 128
    assert r11.ROUND11_JEPA_TARGET == "teacher"
    assert r11.ROUND11_JEPA_AUX_NONFINAL_WEIGHT == 1.0
    assert r11.ROUND11_JEPA_PREDICTOR_RESIDUAL is True
    assert r11.ROUND11_JEPA_PREDICTOR_LAYERS == 2
    assert r11.JEPA_TARGET_CHOICES == ("teacher",)
    assert r11.EVAL_MANIFEST_REL == (
        "research/jepa_applied_round11_eval_manifest.json")
    assert r11.EXPECTED_E7_MANIFEST_SHA == r11eval.EXPECTED_E7_MANIFEST_SHA
    assert r11.EXPECTED_E7_CANONICAL_SHA == r11eval.EXPECTED_E7_CANONICAL_SHA

    parser = r11.build_parser()
    args = parser.parse_args([])
    config = r11.config_from_args(args)
    assert config == r11agg.EXPECTED_CONFIG
    assert config["steps"] == 32000 and config["dim"] == 128
    assert config["jepa_target"] == "teacher"
    assert config["jepa_aux_nonfinal_weight"] == 1.0
    assert config["jepa_predictor_residual"] is True
    assert "jepa_predictor_layers" not in config
    assert parser.parse_args(["--jepa-target", "teacher"]).jepa_target == (
        "teacher")
    assert parser.parse_args(
        ["--jepa-aux-nonfinal-weight", "1.0"]).jepa_aux_nonfinal_weight == 1.0
    assert parser.parse_args(
        ["--jepa-predictor-residual", "true"]).jepa_predictor_residual == (
            "true")
    for bad_choice in ("state", "token", "teacher_direct", "teacher_next",
                       "bogus"):
        with pytest.raises(SystemExit):
            parser.parse_args(["--jepa-target", bad_choice])
    with pytest.raises(SystemExit):
        parser.parse_args(["--jepa-predictor-residual", "bogus"])
    with pytest.raises(SystemExit):
        parser.parse_args(["--jepa-predictor-layers", "3"])
    assert Path(parser.parse_args([]).eval_manifest).name == (
        "jepa_applied_round11_eval_manifest.json")
    assert Path(parser.parse_args([]).aug_manifest).name == (
        "jepa_applied_round5_aug_manifest.json")

    # Smoke build through the Round11 wrapper: params unchanged vs Round8 and
    # residual 2-layer predictor present for rolejepa_final teacher target.
    cfg = dict(r11agg.EXPECTED_CONFIG)
    expected_params = {
        "rolece_dense": 1725952,
        "rolejepa_final": 1791872,
        "rolece_final": 1725952,
        "tokenlm": 1330304,
    }
    for model_name, want in expected_params.items():
        model = r11.round11_build_model(model_name, cfg)
        assert sum(p.numel() for p in model.parameters()) == want
        if model_name == "rolejepa_final":
            assert model.jepa_target_mode == "teacher"
            assert model.jepa_predictor_residual is True
            assert hasattr(model, "jepa_predictor")
            pred = model.jepa_predictor
            assert isinstance(pred, torch.nn.Sequential)
            assert len(pred) == 3
            assert len(list(pred.modules())) == 4  # container + 3 children
            assert isinstance(pred[0], torch.nn.Linear)
            assert (pred[0].in_features, pred[0].out_features) == (128, 256)
            assert isinstance(pred[1], torch.nn.GELU)
            assert isinstance(pred[2], torch.nn.Linear)
            assert (pred[2].in_features, pred[2].out_features) == (256, 128)
            assert sum(p.numel() for p in pred.parameters()) == 65920
        else:
            assert not hasattr(model, "jepa_predictor")
            assert not hasattr(model, "jepa_predictor_residual")
    with pytest.raises(ValueError, match="jepa_target='teacher'"):
        r11.round11_build_model(
            "rolejepa_final", {**cfg, "jepa_target": "teacher_next"})
    with pytest.raises(ValueError, match="jepa_predictor_residual=True"):
        r11.round11_build_model(
            "rolejepa_final", {**cfg, "jepa_predictor_residual": False})
    cfg_missing = dict(cfg)
    cfg_missing.pop("jepa_predictor_residual")
    with pytest.raises(ValueError, match="jepa_predictor_residual=True"):
        r11.round11_build_model("rolejepa_final", cfg_missing)
    with pytest.raises(ValueError, match="2-layer"):
        r11.round11_build_model(
            "rolejepa_final", {**cfg, "jepa_predictor_layers": 3})
    # 2-layer config key (if explicitly passed) is accepted.
    model2 = r11.round11_build_model(
        "rolejepa_final", {**cfg, "jepa_predictor_layers": 2})
    assert sum(p.numel() for p in model2.parameters()) == 1791872

    bad_args = parser.parse_args([])
    bad_args.jepa_target = "teacher_next"
    with pytest.raises(SystemExit, match="jepa_target must be"):
        r11.config_from_args(bad_args)
    bad_args = parser.parse_args(["--jepa-aux-nonfinal-weight", "0.5"])
    with pytest.raises(SystemExit, match="jepa_aux_nonfinal_weight must be"):
        r11.config_from_args(bad_args)
    bad_args = parser.parse_args(["--jepa-predictor-residual", "false"])
    with pytest.raises(SystemExit, match="jepa_predictor_residual must be"):
        r11.config_from_args(bad_args)
    bad_args = parser.parse_args([])
    del bad_args.jepa_predictor_residual
    with pytest.raises(SystemExit, match="jepa_predictor_residual must be"):
        r11.config_from_args(bad_args)
    bad_args = parser.parse_args([])
    bad_args.jepa_predictor_layers = 3
    with pytest.raises(SystemExit, match="2-layer"):
        r11.config_from_args(bad_args)

    # Hook monkeypatch is active only inside train context and restored after.
    orig_build, orig_loss = r1.build_model, r1.compute_loss
    with r11.round11_r1_hooks():
        assert r1.build_model is r11.round11_build_model
        assert r1.compute_loss is r11.round11_compute_loss
    assert r1.build_model is orig_build
    assert r1.compute_loss is orig_loss

    # teacher-latents requirement for rolejepa_final teacher target.
    with pytest.raises(SystemExit, match="teacher-latents is required"):
        r11.main([
            "--model", "rolejepa_final", "--jepa-target", "teacher",
            "--data-dir", str(setup["data_dir"])])

    # Trainer augmentation copy reproduces the frozen Round5 manifest bytes.
    raw_aug = r11.generate_raw_augmentation(setup["raw_splits"])
    assert raw_aug == setup["raw_aug"] == r5.generate_raw_augmentation(
        setup["raw_splits"])
    manifest, file_sha = r11.load_aug_manifest()
    assert file_sha == r11.EXPECTED_AUG_MANIFEST_SHA == (
        "f107c02a55ac21318a175df012ead375c1953976fb429d11fd2418d6e6fd2cf2")
    assert manifest["canonical_sha256"] == (
        "992f48fc87cefe2bf946b98add90ef80458ae0d2e36b629ee40067b382ca775c")
    assert manifest["rows_sha256"] == {
        "arith": "10e7a4627de3a048711db4063c3fa2519a8f18e9cdf4e54686f618ecbcf09274",
        "date": "c1afa276c67e4f4d164b0945c2f12a4b8244a7d948b4153ae8030c5df8193473",
    }
    r11.verify_augmentation(
        manifest, raw_aug, setup["raw_splits"], 10000, 10000)
    train, n_orig, n_aug = r11.build_train_examples(
        setup["raw_splits"], setup["tokenizer"], raw_aug)
    assert n_orig == 3360 and n_aug == 20000 and len(train) == 23360
    assert len({ex["id"] for ex in train}) == 23360
    assert sum(1 for ex in train if ex["skill"] == "arith") == 1680 + 10000
    assert sum(1 for ex in train if ex["skill"] == "date") == 1680 + 10000


def _fake_bucket(family: str, exact_count: int,
                 extraction_count: int = 360) -> dict:
    templates = r11agg.EVAL_TEMPLATE_COUNTS[family]
    row_templates = []
    for template, count in sorted(templates.items()):
        row_templates.extend([template] * count)
    assert len(row_templates) == 360
    rows = []
    by_template = {
        template: {"exact": 0, "total": 0, "extracted": 0,
                   "verifier_pass": 0}
        for template in templates
    }
    for index, template in enumerate(row_templates):
        passed = index < exact_count
        extracted = index < extraction_count
        rows.append({
            "id": f"{family}-row-{index:04d}",
            "template": template,
            "prompt": f"prompt-{family}-{index}",
            "expected": "1",
            "output": "1",
            "final": "1",
            "passed": passed,
            "extracted": extracted,
        })
        bucket = by_template[template]
        bucket["total"] += 1
        bucket["exact"] += int(passed)
        bucket["extracted"] += int(extracted)
        bucket["verifier_pass"] += int(extracted)
    for bucket in by_template.values():
        bucket["exact_rate"] = round(bucket["exact"] / bucket["total"], 4)
        bucket["extraction_rate"] = round(
            bucket["extracted"] / bucket["total"], 4)
        bucket["verifier_pass_rate"] = bucket["extraction_rate"]
    return {
        "exact": exact_count,
        "total": 360,
        "exact_rate": round(exact_count / 360, 4),
        "extracted": extraction_count,
        "extraction_rate": round(extraction_count / 360, 4),
        "verifier_pass": extraction_count,
        "verifier_pass_rate": round(extraction_count / 360, 4),
        "by_template": by_template,
        "rows": rows,
    }


def _fake_run(model: str, seed: int,
              exact_counts: dict | None = None) -> dict:
    if exact_counts is None:
        exact_counts = {
            "rolece_dense": {"arith": 252, "date": 252},
            "rolejepa_final": {"arith": 324, "date": 324},
            "rolece_final": {"arith": 216, "date": 216},
            "tokenlm": {"arith": 54, "date": 54},
        }[model]
    return {
        "round": 11,
        "model": model,
        "seed": seed,
        **r11agg.EXPECTED_CONFIG,
        "diagnostic": False,
        "frozen_eval": True,
        "eval_split": "eval",
        "split_version": r11eval.E7_SPLIT_VERSION,
        "split_seed": r11eval.E7_SEED,
        "eval_sha256": r11agg.EXPECTED_EVAL_SHA,
        "eval_canonical_sha256": r11agg.EXPECTED_EVAL_SHA,
        "eval_manifest": r11agg.EXPECTED_MANIFEST_REL,
        "eval_manifest_sha256": r11agg.EXPECTED_MANIFEST_SHA,
        "input_shas": dict(r11agg.EXPECTED_INPUT_SHAS),
        "tokenizer_sha256": r11agg.EXPECTED_INPUT_SHAS["tokenizer"],
        "params": r11agg.EXPECTED_PARAMS[model],
        "trainable": r11agg.EXPECTED_PARAMS[model],
        "param_breakdown": {"trainable": {}, "frozen": {}},
        "device": "cpu",
        "load_seconds": 0.1,
        "seconds": 1.0,
        "saved_train_latents_sha256": (
            "a" * 64 if model == "rolece_dense" else ""),
        "teacher_latents_sha256": (
            "a" * 64 if model == "rolejepa_final" else ""),
        "saved_model_sha256": "",
        "last_loss_parts": {"ce": 1.0},
        "train_log": [],
        "augmentation": {
            "version": r11agg.AUG_VERSION,
            "manifest_sha256": r11agg.EXPECTED_AUG_MANIFEST_SHA,
            "canonical_sha256": r11agg.EXPECTED_AUG_CANONICAL_SHA,
            "rows_sha256": dict(r11agg.EXPECTED_AUG_ROWS_SHA),
            **r11agg.EXPECTED_AUG_COUNTS,
            "date_template_rows": dict(
                r11agg.EXPECTED_AUG_DATE_TEMPLATE_ROWS),
        },
        "families": {
            family: _fake_bucket(family, exact_counts[family])
            for family in r1.FAMILIES
        },
        "collapse": (
            None if model == "tokenlm" else
            {"effective_rank": 12.0, "energy_fraction": 0.5,
             "mean_cosine": 0.1}),
    }


def _write_fake_artifacts(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    for model in r1.MODELS:
        for seed in r11agg.SEEDS:
            (path / f"run_{model}_s{seed}.json").write_bytes(
                (json.dumps(_fake_run(model, seed)) + "\n").encode("utf-8"))


def test_aggregate_load_runs_and_main_synthetic(tmp_path):
    assert r11agg.ROUND == 11
    assert r11agg.SEEDS == (21, 22, 23)
    assert r11agg.STEPS == 32000
    assert r11agg.EXPECTED_CONFIG["steps"] == 32000
    assert r11agg.EXPECTED_CONFIG["dim"] == 128
    assert r11agg.EXPECTED_CONFIG["jepa_target"] == "teacher"
    assert r11agg.EXPECTED_CONFIG["jepa_aux_nonfinal_weight"] == 1.0
    assert r11agg.EXPECTED_CONFIG["jepa_predictor_residual"] is True
    assert "jepa_predictor_layers" not in r11agg.EXPECTED_CONFIG
    assert r11agg.EXPECTED_PARAMS == {
        "rolece_dense": 1725952, "rolejepa_final": 1791872,
        "rolece_final": 1725952, "tokenlm": 1330304}
    assert r11agg.EXPECTED_EVAL_SHA == r11eval.EXPECTED_E7_CANONICAL_SHA
    assert r11agg.EXPECTED_MANIFEST_SHA == r11eval.EXPECTED_E7_MANIFEST_SHA
    assert r11agg.EXPECTED_MANIFEST_REL == (
        "research/jepa_applied_round11_eval_manifest.json")
    assert r11agg.EXPECTED_AUG_MANIFEST_SHA == (
        "f107c02a55ac21318a175df012ead375c1953976fb429d11fd2418d6e6fd2cf2")
    assert r11agg.EXPECTED_AUG_CANONICAL_SHA == (
        "992f48fc87cefe2bf946b98add90ef80458ae0d2e36b629ee40067b382ca775c")

    art = tmp_path / "artifacts"
    _write_fake_artifacts(art)
    runs, problems = r11agg.load_runs(art)
    assert problems == []
    assert set(runs) == set(r1.MODELS)
    for model in r1.MODELS:
        assert set(runs[model]) == {21, 22, 23}
    summary_models = r11agg.summarize_runs(runs)
    assert summary_models["rolejepa_final"]["families"]["arith"]["exact"][
        "seeds"] == [0.9, 0.9, 0.9]
    assert summary_models["rolejepa_final"]["params"] == [1791872] * 3

    # Exactly 12 runs expected: extra run files are rejected.
    extra = art / "run_rolece_dense_s24.json"
    extra.write_text("{}", encoding="utf-8")
    _, probs = r11agg.load_runs(art)
    assert any("extra run" in prob for prob in probs)
    extra.unlink()
    # Missing run is rejected.
    moved = art / "run_tokenlm_s23.json"
    moved.rename(art / "run_tokenlm_s23.json.bak")
    _, probs = r11agg.load_runs(art)
    assert any("missing" in prob for prob in probs)
    (art / "run_tokenlm_s23.json.bak").rename(moved)

    # Frozen round/seeds/steps/dim/target/residual/manifest/aug are enforced.
    path = art / "run_rolece_dense_s21.json"
    original = json.loads(path.read_text(encoding="utf-8"))
    for field, value in (("round", 10), ("steps", 16000), ("dim", 96),
                         ("jepa_target", "teacher_next"),
                         ("jepa_aux_nonfinal_weight", 0.5),
                         ("jepa_predictor_residual", False), ("seed", 0)):
        bad = copy.deepcopy(original)
        bad[field] = value
        path.write_text(json.dumps(bad), encoding="utf-8")
        _, probs = r11agg.load_runs(art)
        assert probs
        path.write_text(json.dumps(original), encoding="utf-8")
    bad = copy.deepcopy(original)
    bad["jepa_predictor_residual"] = 1
    path.write_text(json.dumps(bad), encoding="utf-8")
    _, probs = r11agg.load_runs(art)
    assert any("jepa_predictor_residual must be True" in prob
               for prob in probs)
    bad = copy.deepcopy(original)
    bad["jepa_predictor_layers"] = 3
    path.write_text(json.dumps(bad), encoding="utf-8")
    _, probs = r11agg.load_runs(art)
    assert any("unexpected jepa_predictor_layers" in prob for prob in probs)
    bad = copy.deepcopy(original)
    bad["eval_manifest_sha256"] = "0" * 64
    path.write_text(json.dumps(bad), encoding="utf-8")
    _, probs = r11agg.load_runs(art)
    assert probs
    bad = copy.deepcopy(original)
    bad["augmentation"]["manifest_sha256"] = "0" * 64
    path.write_text(json.dumps(bad), encoding="utf-8")
    _, probs = r11agg.load_runs(art)
    assert probs
    path.write_text(json.dumps(original), encoding="utf-8")

    out = tmp_path / "summary.json"
    rc = r11agg.main([
        "--artifacts", str(art), "--out", str(out),
        "--manifest", str(E7_MANIFEST_PATH), "--data-dir", str(DATA)])
    assert rc == 0
    summary = json.loads(out.read_text(encoding="utf-8"))
    assert summary["integrity_ok"] is True
    assert summary["problems"] == []
    assert summary["round"] == 11
    assert summary["prereg"] == "docs/JEPA_APPLIED_ROUND11_PREREG.md"
    assert summary["manifest"] == (
        "research/jepa_applied_round11_eval_manifest.json")
    assert summary["manifest_sha256"] == r11eval.EXPECTED_E7_MANIFEST_SHA
    assert summary["manifest_sha256"] == (
        "b9a4578e2028db51abfe0d68cdbc793fec636d98c3fab2abf18d12ec4f30a4cd")
    assert summary["eval_sha256"] == r11eval.EXPECTED_E7_CANONICAL_SHA
    assert summary["eval_sha256"] == (
        "5af45c2d16f84c1e2dcd55b430a379f70dc858f97755fde1c55e7a7691cc5d1f")
    assert summary["gates"] == {
        "G0": True, "G1": True, "G2": True, "G3": True, "G4": True}
    assert summary["outcome"] == "PASS"
    assert summary["round11_strict_g2"] is True
    assert summary["underlying_g2_rules"] == {
        "each_family_rule": True,
        "combined_rule": True,
        "ceiling_triggered": False,
        "round11_strict": True,
    }
    assert summary["gate_details"]["G2"]["round11_strict"] is True


def _synthetic_summary(exact, extraction=None, collapse=None,
                       integrity_ok=True):
    models = {}
    for model in r1.MODELS:
        families = {}
        for family in r1.FAMILIES:
            value = exact[model][family]
            ext = (1.0 if extraction is None
                   else extraction[model][family])
            families[family] = {
                "exact": {"mean": value},
                "extraction_rate": {"mean": ext},
                "verifier_pass_rate": {"mean": ext},
            }
        combined_exact = sum(
            exact[model][f] for f in r1.FAMILIES) / len(r1.FAMILIES)
        combined_ext = sum(
            (1.0 if extraction is None else extraction[model][f])
            for f in r1.FAMILIES) / len(r1.FAMILIES)
        models[model] = {
            "families": families,
            "combined": {
                "exact": {"mean": combined_exact},
                "extraction_rate": {"mean": combined_ext},
                "verifier_pass_rate": {"mean": combined_ext},
            },
            "collapse_mean": (
                None if model == "tokenlm" else
                (collapse or {"effective_rank": 10.0,
                              "energy_fraction": 0.8,
                              "mean_cosine": 0.1})),
        }
    return {"integrity_ok": integrity_ok, "models": models}


def _base_exact():
    return {
        "rolece_dense": {"arith": 0.55, "date": 0.55},
        "rolejepa_final": {"arith": 0.70, "date": 0.70},
        "rolece_final": {"arith": 0.55, "date": 0.55},
        "tokenlm": {"arith": 0.10, "date": 0.10},
    }


def test_aggregate_gate_logic_strict_g2_g3_g4():
    # All gates true -> PASS.
    gates, outcome, _ = r11agg.compute_gates(_synthetic_summary(_base_exact()))
    assert gates == {"G0": True, "G1": True, "G2": True, "G3": True,
                     "G4": True}
    assert outcome == "PASS"

    # Strict G2: each-family gap >= .10 on both arith and date passes.
    exact = _base_exact()
    exact["rolejepa_final"] = {"arith": 0.65, "date": 0.65}
    gates, outcome, details = r11agg.compute_gates(
        _synthetic_summary(exact))
    assert gates["G2"] is True
    assert details["G2"]["each_family_rule"] is True
    assert details["G2"]["round11_strict"] is True
    assert outcome == "PASS"

    # Combined-only pass (mirrors Round5: gaps .0675/.1399, combined .1037)
    # must fail strict G2 -> NO-GO even though legacy combined_rule is true.
    exact = _base_exact()
    exact["rolece_final"] = {"arith": 0.60, "date": 0.60}
    exact["rolejepa_final"] = {"arith": 0.6675, "date": 0.74}
    summary = _synthetic_summary(exact)
    legacy_gates, legacy_outcome, legacy_details = (
        r2agg.compute_gates(summary))
    assert legacy_gates["G2"] is True
    assert legacy_details["G2"]["combined_rule"] is True
    assert legacy_details["G2"]["each_family_rule"] is False
    assert legacy_outcome == "PASS"
    gates, outcome, details = r11agg.compute_gates(summary)
    assert gates["G2"] is False
    assert outcome == "NO-GO"
    assert details["G2"]["each_family_rule"] is False
    assert details["G2"]["combined_rule"] is True
    assert details["G2"]["round11_strict"] is False
    assert gates["G0"] is True and gates["G1"] is True

    # Round6 NO-GO shape (arith gap -0.0139, date gap +.1870, combined .0866)
    # also fails strict G2 (and even the legacy combined rule here).
    exact = _base_exact()
    exact["rolece_final"] = {"arith": 0.60, "date": 0.60}
    exact["rolejepa_final"] = {"arith": 0.5861, "date": 0.7870}
    gates, outcome, details = r11agg.compute_gates(
        _synthetic_summary(exact))
    assert gates["G2"] is False and outcome == "NO-GO"
    assert details["G2"]["each_family_rule"] is False
    assert details["G2"]["combined_rule"] is False
    assert details["G2"]["round11_strict"] is False

    # Ceiling rule: rolece_final family mean >= .90 forces G2/NO-GO even when
    # the each-family gap is >= .10.
    exact = _base_exact()
    exact["rolece_final"] = {"arith": 0.55, "date": 0.90}
    exact["rolejepa_final"] = {"arith": 0.75, "date": 1.0}
    gates, outcome, details = r11agg.compute_gates(
        _synthetic_summary(exact))
    assert details["G2"]["each_family_rule"] is True
    assert details["G2"]["ceiling_triggered"] is True
    assert details["G2"]["round11_strict"] is False
    assert gates["G2"] is False and outcome == "NO-GO"

    # G1 dense anchor thresholds and G0 integrity.
    exact = _base_exact()
    exact["rolece_dense"]["date"] = 0.49
    gates, outcome, _ = r11agg.compute_gates(_synthetic_summary(exact))
    assert gates["G1"] is False and outcome == "NO-GO"
    extraction = {m: {"arith": 1.0, "date": 1.0} for m in r1.MODELS}
    extraction["rolece_dense"]["arith"] = 0.94
    gates, outcome, _ = r11agg.compute_gates(
        _synthetic_summary(_base_exact(), extraction=extraction))
    assert gates["G1"] is False and outcome == "NO-GO"
    gates, outcome, _ = r11agg.compute_gates(
        _synthetic_summary(_base_exact(), integrity_ok=False))
    assert gates["G0"] is False and outcome == "NO-GO"

    # G3 failure with G0+G1+strict-G2 true -> PARTIAL.
    exact = _base_exact()
    exact["tokenlm"] = {"arith": 0.61, "date": 0.61}
    gates, outcome, _ = r11agg.compute_gates(_synthetic_summary(exact))
    assert gates["G3"] is False and outcome == "PARTIAL"
    # G3 combined rule passes with each-family gap >= 0.
    exact["tokenlm"] = {"arith": 0.60, "date": 0.10}
    exact["rolejepa_final"] = {"arith": 0.71, "date": 0.70}
    gates, _, details = r11agg.compute_gates(_synthetic_summary(exact))
    assert gates["G3"] is True
    assert details["G3"]["combined_rule"] is True

    # G4 collapse thresholds -> PARTIAL when G0+G1+G2 hold.
    gates, outcome, _ = r11agg.compute_gates(_synthetic_summary(
        _base_exact(),
        collapse={"effective_rank": 2.9, "energy_fraction": 0.8,
                  "mean_cosine": 0.1}))
    assert gates["G4"] is False and outcome == "PARTIAL"
    gates, outcome, _ = r11agg.compute_gates(_synthetic_summary(
        _base_exact(),
        collapse={"effective_rank": 10.0, "energy_fraction": 0.04,
                  "mean_cosine": 0.1}))
    assert gates["G4"] is False and outcome == "PARTIAL"
    extraction = {m: {"arith": 1.0, "date": 1.0} for m in r1.MODELS}
    extraction["rolejepa_final"]["date"] = 0.94
    gates, outcome, _ = r11agg.compute_gates(
        _synthetic_summary(_base_exact(), extraction=extraction))
    assert gates["G4"] is False and outcome == "PARTIAL"


def test_no_holdout_or_mix_opened(setup, monkeypatch):
    opened = []
    orig_path_open = Path.open
    orig_open = builtins.open

    def tracked_path_open(self, *args, **kwargs):
        opened.append(str(self))
        return orig_path_open(self, *args, **kwargs)

    def tracked_open(file, *args, **kwargs):
        opened.append(str(file))
        return orig_open(file, *args, **kwargs)

    monkeypatch.setattr(Path, "open", tracked_path_open)
    monkeypatch.setattr(builtins, "open", tracked_open)
    r11eval.verify_e7_manifest(
        setup["manifest"], setup["data_dir"],
        tokenizer=setup["tokenizer"],
        expected_manifest_sha=r11eval.EXPECTED_E7_MANIFEST_SHA,
        expected_canonical_sha=r11eval.EXPECTED_E7_CANONICAL_SHA)
    assert opened
    lowered = [path.replace("\\", "/").lower() for path in opened]
    assert not any("holdout" in path or "mix" in path or "skills_v26" in path
                   for path in lowered)
    assert any("skills_v24/arith_train.jsonl" in path for path in lowered)
    assert any("skills_v24/date_train.jsonl" in path for path in lowered)
    assert any("jepa_applied_round7_e2_prompt_hashes.json" in path
               for path in lowered)
    assert any("jepa_applied_round6_e1_prompt_hashes.json" in path
               for path in lowered)
    assert any("jepa_applied_round8_e3_prompt_hashes.json" in path
               for path in lowered)
    assert any("jepa_applied_round7_eval_manifest.json" in path
               for path in lowered)
    assert any("jepa_applied_round9_e4_prompt_hashes.json" in path
               for path in lowered)
    assert any("jepa_applied_round8_eval_manifest.json" in path
               for path in lowered)
    assert any("jepa_applied_round10_e5_prompt_hashes.json" in path
               for path in lowered)
    assert any("jepa_applied_round9_eval_manifest.json" in path
               for path in lowered)
    assert any("jepa_applied_round11_e6_prompt_hashes.json" in path
               for path in lowered)
    assert any("jepa_applied_round10_eval_manifest.json" in path
               for path in lowered)
