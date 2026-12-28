"""CPU contract tests for Applied Round7 same-step teacher target + fresh E3 eval."""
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

import jepa_applied_round1_skill_fallback as r1  # noqa: E402
import jepa_applied_round2_aggregate as r2agg  # noqa: E402
import jepa_applied_round5_skill_fallback as r5  # noqa: E402
import jepa_applied_round7_eval as r7eval  # noqa: E402
import jepa_applied_round7_skill_fallback as r7  # noqa: E402
import jepa_applied_round7_aggregate as r7agg  # noqa: E402
import skill_acquisition_v24 as v24  # noqa: E402

DATA = ROOT / "data"
E3_MANIFEST_PATH = ROOT / "research" / "jepa_applied_round7_eval_manifest.json"


@pytest.fixture(scope="module")
def setup():
    data_dir = DATA
    tokenizer = r1.load_tokenizer(data_dir)
    raw_splits, source_shas = r1.load_split_data(
        data_dir, tokenizer, expected_source_shas=r1.SOURCE_SHAS_EXPECTED)
    raw_aug = r7eval.build_raw_round5_augmentation(raw_splits)
    legacy_eval = r7eval.legacy_round5_eval_examples(raw_splits, tokenizer)
    e1_info = r7eval.load_e1_prompt_hashes()
    e2_info = r7eval.load_e2_prompt_hashes()
    manifest, file_sha = r7eval.load_manifest_file(E3_MANIFEST_PATH)
    return {
        "data_dir": data_dir,
        "tokenizer": tokenizer,
        "raw_splits": raw_splits,
        "source_shas": source_shas,
        "raw_aug": raw_aug,
        "legacy_eval": legacy_eval,
        "e1_info": e1_info,
        "e2_info": e2_info,
        "manifest": manifest,
        "file_sha": file_sha,
    }


@pytest.fixture(scope="module")
def verified(setup):
    return r7eval.verify_e3_manifest(
        setup["manifest"], setup["data_dir"],
        tokenizer=setup["tokenizer"],
        expected_manifest_sha=r7eval.EXPECTED_E3_MANIFEST_SHA,
        expected_canonical_sha=r7eval.EXPECTED_E3_CANONICAL_SHA)


def test_e3_manifest_file_shas_and_counts(setup, verified):
    manifest = setup["manifest"]
    raw = E3_MANIFEST_PATH.read_bytes()
    assert b"\r\n" not in raw
    file_sha = hashlib.sha256(raw).hexdigest()
    assert file_sha == setup["file_sha"] == r7eval.EXPECTED_E3_MANIFEST_SHA
    assert file_sha == (
        "eb084975e992e258c367d055be36a7d06c19a2bb74841591a3466b880d52fa23")
    assert r7agg.EXPECTED_MANIFEST_SHA == r7eval.EXPECTED_E3_MANIFEST_SHA
    assert r7agg.EXPECTED_EVAL_SHA == r7eval.EXPECTED_E3_CANONICAL_SHA
    assert manifest["round"] == 7
    assert manifest["name"] == "jepa_applied_round7_eval"
    assert manifest["split_version"] == "skills_v24_applied_round7_eval_v1"
    assert manifest["split_seed"] == 20261226
    assert manifest["seed"] == 20261226
    assert manifest["prereg"] == "docs/JEPA_APPLIED_ROUND7_PREREG.md"
    assert manifest["canonical_eval_sha256"] == (
        r7eval.EXPECTED_E3_CANONICAL_SHA)
    assert manifest["eval_sha256"] == r7eval.EXPECTED_E3_CANONICAL_SHA
    assert manifest["canonical_eval_sha256"] == (
        "96830c674fd5c6ab7240f512ff4cc6338d24c7b3658f479c6460971534468a0a")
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
    assert manifest["rows"]["arith"][0]["id"] == "applied-round7-eval-arith-0000"
    assert manifest["rows"]["date"][0]["id"] == "applied-round7-eval-date-0000"
    assert verified["e3_manifest_verified"] is True
    assert verified["canonical_eval_sha256"] == (
        r7eval.EXPECTED_E3_CANONICAL_SHA)
    assert verified["deterministic"] == det
    assert len(verified["examples"]["arith"]) == 360
    assert len(verified["examples"]["date"]) == 360
    assert verified["holdout_mix_opened"] is False
    assert verified["overlap"] == {
        "source_train_dev_eval": 0,
        "round5_aug": 0,
        "legacy_round5_eval": 0,
        "product_e1": 0,
        "product_e2": 0,
        "internal_prompt": 0,
        "internal_id": 0,
    }
    for family in r1.FAMILIES:
        assert verified["overlap"]["product_e1"] == 0
        assert verified["overlap"]["product_e2"] == 0


def test_e3_generator_deterministic_regeneration_and_zero_overlap(setup):
    raw_splits = setup["raw_splits"]
    raw_aug = setup["raw_aug"]
    legacy_eval = setup["legacy_eval"]
    e1_info = setup["e1_info"]
    e2_info = setup["e2_info"]
    rows = r7eval.generate_e3_rows(
        raw_splits, raw_aug, legacy_eval, e1_info["all"], e2_info["all"])
    assert rows == setup["manifest"]["rows"]
    rows_again = r7eval.generate_e3_rows(
        raw_splits, raw_aug, legacy_eval, e1_info["all"], e2_info["all"])
    assert rows_again == rows

    # Full manifest regeneration is byte-identical to the frozen file.
    manifest2, meta2 = r7eval.build_e3_manifest(setup["data_dir"])
    raw2 = r7eval.serialize_manifest(manifest2)
    assert raw2 == E3_MANIFEST_PATH.read_bytes()
    assert hashlib.sha256(raw2).hexdigest() == (
        r7eval.EXPECTED_E3_MANIFEST_SHA)
    assert meta2["canonical_eval_sha256"] == (
        r7eval.EXPECTED_E3_CANONICAL_SHA)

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
    e3_prompt_hashes = {
        r7eval._prompt_hash(r["prompt"])
        for family in r1.FAMILIES for r in rows[family]}
    e3_prompts_norm = {
        r1.normalize_prompt(r["prompt"])
        for family in r1.FAMILIES for r in rows[family]}
    assert len(e3_prompt_hashes) == 720
    assert len(e3_prompts_norm) == 720
    source_hashes = {r7eval._prompt_hash(p) for p in source_prompts}
    aug_hashes = {r7eval._prompt_hash(p) for p in aug_prompts}
    legacy_hashes = {r7eval._prompt_hash(p) for p in legacy_prompts}
    assert len(source_hashes & e3_prompt_hashes) == 0
    assert len(aug_hashes & e3_prompt_hashes) == 0
    assert len(legacy_hashes & e3_prompt_hashes) == 0
    assert len(e1_info["all"] & e3_prompt_hashes) == 0
    assert len(e2_info["all"] & e3_prompt_hashes) == 0
    assert len(legacy_prompts & e3_prompts_norm) == 0
    assert len(source_prompts & e3_prompts_norm) == 0
    assert len(aug_prompts & e3_prompts_norm) == 0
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

    source_ids = {
        str(r["id"]) for split in ("train", "dev", "eval")
        for family in r1.FAMILIES for r in raw_splits[split][family]}
    legacy_ids = {
        str(r["id"]) for family in r1.FAMILIES for r in legacy_eval[family]}
    e3_ids = {str(r["id"]) for family in r1.FAMILIES for r in rows[family]}
    assert len(e3_ids) == 720
    assert not (e3_ids & source_ids)
    assert not (e3_ids & legacy_ids)
    assert not (set(e1_info["all"]) & e3_prompt_hashes)
    assert not (set(e2_info["all"]) & e3_prompt_hashes)


def test_e3_template_quotas_and_token_audit(setup, verified):
    manifest = setup["manifest"]
    assert r7eval.E3_FAMILY_TEMPLATE_QUOTAS == {
        "arith": {
            "a1": 46, "a2": 48, "a3": 46, "a4": 43,
            "a5": 44, "a6": 44, "a7": 45, "a8": 44},
        "date": {"d1": 150, "d2": 152, "d3": 29, "d4": 29},
    }
    assert sum(r7eval.E3_FAMILY_TEMPLATE_QUOTAS["arith"].values()) == 360
    assert sum(r7eval.E3_FAMILY_TEMPLATE_QUOTAS["date"].values()) == 360
    for family in r1.FAMILIES:
        assert r7eval.template_counts(manifest["rows"][family]) == (
            r7eval.E3_FAMILY_TEMPLATE_QUOTAS[family])
        assert manifest["templates"][f"{family}_eval"] == (
            r7eval.E3_FAMILY_TEMPLATE_QUOTAS[family])
        assert manifest["template_quotas"][family] == (
            r7eval.E3_FAMILY_TEMPLATE_QUOTAS[family])
        audit = manifest["token_length_audit"][family]
        assert audit["rows"] == 360
        assert audit["max_prompt_tokens"] > 0
        assert audit["max_masked_step_tokens"] > 0
        assert audit["max_final_tokens_with_eos"] > 0
    examples = verified["examples"]
    assert r7eval._token_audit(examples) == manifest["token_length_audit"]
    # Rows use the same frozen v24 templates and train-only date pool.
    assert manifest["provenance"]["date_pool_size"] == 244
    dates = [r["final"] for r in manifest["rows"]["date"]]
    start_dates = [
        re.search(r"\d{4}-\d{2}-\d{2}", r["prompt"]).group(0)
        for r in manifest["rows"]["date"]]
    assert all(d in set(r7eval.R5_DATE_POOL) for d in start_dates)
    assert all(re.fullmatch(r"\d{4}-\d{2}-\d{2}", d) for d in dates)
    assert all(r["final"] == r["check"]["value"]
               for r in manifest["rows"]["date"])
    assert not (set(r7eval.R5_DATE_POOL) & set(v24.HOLDOUT_DATES))
    assert all(r["check"]["kind"] == "integer"
               for r in manifest["rows"]["arith"])
    assert all(r["check"]["kind"] == "iso_date"
               for r in manifest["rows"]["date"])


def test_e3_manifest_tamper_rejection(setup):
    manifest = setup["manifest"]
    data_dir = setup["data_dir"]
    tokenizer = setup["tokenizer"]

    # Cheap structural rejections before recomputation.
    bad = copy.deepcopy(manifest)
    bad["split_seed"] = 20261225
    with pytest.raises(ValueError, match="split_seed"):
        r7eval.verify_e3_manifest(bad, data_dir, tokenizer=tokenizer)
    bad = copy.deepcopy(manifest)
    bad["rows"]["arith"][0]["id"] = "product-eval-arith-0000"
    with pytest.raises(ValueError, match="id sequence"):
        r7eval.verify_e3_manifest(bad, data_dir, tokenizer=tokenizer)
    bad = copy.deepcopy(manifest)
    bad["rows"]["arith"] = bad["rows"]["arith"][:-1]
    with pytest.raises(ValueError, match="row count"):
        r7eval.verify_e3_manifest(bad, data_dir, tokenizer=tokenizer)
    bad = copy.deepcopy(manifest)
    bad["rows"]["date"][1]["prompt"] = bad["rows"]["date"][0]["prompt"]
    with pytest.raises(ValueError, match="duplicate prompts"):
        r7eval.verify_e3_manifest(bad, data_dir, tokenizer=tokenizer)
    bad = copy.deepcopy(manifest)
    bad["counts"]["total"] = 719
    with pytest.raises(ValueError, match="counts mismatch"):
        r7eval.verify_e3_manifest(bad, data_dir, tokenizer=tokenizer)
    bad = copy.deepcopy(manifest)
    bad["templates"]["arith_eval"]["a1"] = 47
    with pytest.raises(ValueError, match="template table"):
        r7eval.verify_e3_manifest(bad, data_dir, tokenizer=tokenizer)
    with pytest.raises(ValueError, match="expected"):
        r7eval.verify_e3_manifest(
            manifest, data_dir, tokenizer=tokenizer,
            expected_manifest_sha="0" * 64)

    # Deep rejections after recomputation.
    bad = copy.deepcopy(manifest)
    bad["eval_sha256"] = "0" * 64
    with pytest.raises(ValueError, match="eval_sha256|canonical"):
        r7eval.verify_e3_manifest(bad, data_dir, tokenizer=tokenizer)
    bad = copy.deepcopy(manifest)
    bad["rows_sha256"]["arith"] = "0" * 64
    with pytest.raises(ValueError, match="rows_sha256"):
        r7eval.verify_e3_manifest(bad, data_dir, tokenizer=tokenizer)
    bad = copy.deepcopy(manifest)
    bad["split_audit"]["overlap_with_product_e1_eval"] = 1
    with pytest.raises(ValueError, match="split_audit"):
        r7eval.verify_e3_manifest(bad, data_dir, tokenizer=tokenizer)
    bad = copy.deepcopy(manifest)
    bad["split_audit"]["overlap_with_product_e2_eval"] = 1
    with pytest.raises(ValueError, match="split_audit"):
        r7eval.verify_e3_manifest(bad, data_dir, tokenizer=tokenizer)
    with pytest.raises(ValueError, match="canonical SHA"):
        r7eval.verify_e3_manifest(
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
    }
    assert r7eval.HELPER_FILE_SHAS == expected
    assert r7eval.verify_helper_shas(ROOT) == expected

    # Copy helpers as LF -> passes; copy as CRLF -> also passes because
    # verification LF-normalizes bytes.
    for rel in expected:
        raw = (ROOT / rel).read_bytes().replace(b"\r\n", b"\n")
        dst = tmp_path / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(raw.replace(b"\n", b"\r\n"))
        assert hashlib.sha256(dst.read_bytes()).hexdigest() != expected[rel]
    assert r7eval.verify_helper_shas(tmp_path) == expected
    # Unchanged checked-out E1 reference matches its LF-normalized pin; the
    # new E2 prompt-hash reference in this worktree is LF with a raw LF SHA.
    e1_raw = (ROOT / "research/jepa_applied_round6_e1_prompt_hashes.json").read_bytes()
    assert hashlib.sha256(e1_raw.replace(b"\r\n", b"\n")).hexdigest() == (
        expected["research/jepa_applied_round6_e1_prompt_hashes.json"])
    e2_raw = (ROOT / "research/jepa_applied_round7_e2_prompt_hashes.json").read_bytes()
    assert b"\r\n" not in e2_raw
    assert hashlib.sha256(e2_raw).hexdigest() == expected[
        "research/jepa_applied_round7_e2_prompt_hashes.json"]
    # Mutating a non-newline byte fails.
    bad = tmp_path / "research/jepa_applied_round5_skill_fallback.py"
    bad.write_bytes(bad.read_bytes() + b"# tamper\n")
    with pytest.raises(ValueError, match="helper SHA mismatch"):
        r7eval.verify_helper_shas(tmp_path)

    # Frozen R5 aug / legacy eval pins.
    assert r7eval.R5_AUG_MANIFEST_SHA == expected[
        "research/jepa_applied_round5_aug_manifest.json"]
    assert r7eval.R5_AUG_CANONICAL_SHA == (
        "992f48fc87cefe2bf946b98add90ef80458ae0d2e36b629ee40067b382ca775c")
    assert r7eval.R5_AUG_ROWS_SHA == {
        "arith": "10e7a4627de3a048711db4063c3fa2519a8f18e9cdf4e54686f618ecbcf09274",
        "date": "c1afa276c67e4f4d164b0945c2f12a4b8244a7d948b4153ae8030c5df8193473",
    }
    assert r7eval.LEGACY_ROUND5_EVAL_MANIFEST_SHA == (
        "aa30e93c863333f4fd1930af0d6d1134ce5e40455a73c11eda42f278f2a69dc2")
    assert r7eval.LEGACY_ROUND5_EVAL_CANONICAL_SHA == (
        "1d54792e24df5cfad3b76d8d9faf52b39de85275878b5ed67c08a626162e1624")
    assert r7eval.E1_PROMPT_HASHES_SHA == expected[
        "research/jepa_applied_round6_e1_prompt_hashes.json"]
    assert r7eval.E2_PROMPT_HASHES_SHA == expected[
        "research/jepa_applied_round7_e2_prompt_hashes.json"]
    assert r7eval.E2_SOURCE_MANIFEST_SHA == expected[
        "research/jepa_applied_round6_eval_manifest.json"]
    assert r7eval.E2_CANONICAL_SHA == (
        "abef082944395e2d38934b6471f902e222a3cf435b96064b98e4834bea34ce62")


def test_same_step_teacher_target_semantics_and_loss():
    # Stub model + identity predictor: same-step teacher target, no shift.
    class _StubExecutor(torch.nn.Module):
        def __init__(self, h_seq, mode="teacher"):
            super().__init__()
            self.dim = 2
            self.jepa_target_mode = mode
            self.h_seq = h_seq
            self.jepa_predictor = torch.nn.Identity()

        def rollout(self, prompt_ids, prompt_mask, step_ids, step_mask):
            return self.h_seq

        def decode_logits(self, h, target_ids):
            return torch.zeros(h.shape[0], target_ids.shape[1], 4)

    h_seq = torch.tensor([
        [[1.0, 0.0], [2.0, 0.0]],  # 2-step arith row
        [[4.0, 0.0], [77.0, 0.0]],  # 1-step date row (step 1 padded)
    ], requires_grad=True)
    batch = {
        "prompt_ids": torch.zeros(2, 2, dtype=torch.long),
        "prompt_mask": torch.ones(2, 2),
        "step_ids": torch.zeros(2, 2, 1, dtype=torch.long),
        "step_mask": torch.ones(2, 2, 1),
        "result_ids": torch.ones(2, 2, 1, dtype=torch.long),
        "result_mask": torch.ones(2, 2, 1),
        "lengths": torch.tensor([2, 1]),
        "teacher_latents": torch.tensor([
            [[1.0, 2.0], [3.0, 4.0]],
            [[5.0, 6.0], [999.0, 999.0]],  # padded sentinel must be ignored
        ]),
    }
    stub = _StubExecutor(h_seq)
    total, parts = r7.round7_compute_loss(
        stub, batch, torch.device("cpu"), use_latent=True,
        dense_ce=False, sigreg_weight=0.0, jepa_weight=3.0)
    h_valid = torch.tensor([[1.0, 0.0], [2.0, 0.0], [4.0, 0.0]])
    # Same-step targets for valid steps: step t -> teacher_latents[row, t].
    target_valid = torch.tensor([[1.0, 2.0], [3.0, 4.0], [5.0, 6.0]])
    expected_jepa = torch.mean((h_valid - target_valid) ** 2)
    assert abs(parts["jepa"] - float(expected_jepa)) < 1e-6
    ce = float(parts["ce"])
    assert abs(float(total.detach()) - (
        ce + 3.0 * float(expected_jepa))) < 1e-5
    # Next-step shifting would use [[3,4],[3,4],[5,6]]; Round7 must not.
    shifted_target = torch.tensor([[3.0, 4.0], [3.0, 4.0], [5.0, 6.0]])
    shifted_jepa = torch.mean((h_valid - shifted_target) ** 2)
    assert abs(float(expected_jepa) - float(shifted_jepa)) > 1e-3
    assert abs(parts["jepa"] - float(shifted_jepa)) > 1e-3
    assert float(expected_jepa) < 100.0  # padded 999 sentinel not included

    # Next-step mode is explicitly rejected by the Round7 loss hook.
    bad_stub = _StubExecutor(h_seq, mode="teacher_next")
    with pytest.raises(RuntimeError, match="forbids"):
        r7.round7_compute_loss(
            bad_stub, batch, torch.device("cpu"), use_latent=True)

    # Missing/wrong-dim teacher latents raise on the frozen Round1 path.
    bad_batch = dict(batch)
    bad_batch.pop("teacher_latents")
    with pytest.raises(RuntimeError, match="teacher_latents missing"):
        r7.round7_compute_loss(
            stub, bad_batch, torch.device("cpu"), use_latent=True)
    bad_batch = dict(batch)
    bad_batch["teacher_latents"] = torch.zeros(2, 2, 3)
    with pytest.raises(RuntimeError, match="wrong dim"):
        r7.round7_compute_loss(
            stub, bad_batch, torch.device("cpu"), use_latent=True)

    # No leftover next-step shift helpers in the Round7 trainer.
    assert not hasattr(r7, "shift_teacher_targets")
    assert not hasattr(r7, "compute_loss_teacher_next")


def test_trainer_config_choices_params_and_augmentation(setup):
    assert r7.ROUND7_ROUND == 7
    assert r7.ROUND7_STEPS == 32000
    assert r7.ROUND7_DIM == 128
    assert r7.ROUND7_JEPA_TARGET == "teacher"
    assert r7.JEPA_TARGET_CHOICES == ("teacher",)
    assert r7.EVAL_MANIFEST_REL == (
        "research/jepa_applied_round7_eval_manifest.json")
    assert r7.EXPECTED_E3_MANIFEST_SHA == r7eval.EXPECTED_E3_MANIFEST_SHA
    assert r7.EXPECTED_E3_CANONICAL_SHA == r7eval.EXPECTED_E3_CANONICAL_SHA

    parser = r7.build_parser()
    args = parser.parse_args([])
    config = r7.config_from_args(args)
    assert config == r7agg.EXPECTED_CONFIG
    assert config["steps"] == 32000 and config["dim"] == 128
    assert config["jepa_target"] == "teacher"
    assert parser.parse_args(["--jepa-target", "teacher"]).jepa_target == (
        "teacher")
    for bad_choice in ("state", "token", "teacher_direct", "teacher_next",
                       "bogus"):
        with pytest.raises(SystemExit):
            parser.parse_args(["--jepa-target", bad_choice])
    assert Path(parser.parse_args([]).eval_manifest).name == (
        "jepa_applied_round7_eval_manifest.json")
    assert Path(parser.parse_args([]).aug_manifest).name == (
        "jepa_applied_round5_aug_manifest.json")

    # Smoke build through the Round7 wrapper: params unchanged and predictor
    # present for rolejepa_final with same-step teacher target.
    cfg = dict(r7agg.EXPECTED_CONFIG)
    expected_params = {
        "rolece_dense": 1725952,
        "rolejepa_final": 1791872,
        "rolece_final": 1725952,
        "tokenlm": 1330304,
    }
    for model_name, want in expected_params.items():
        model = r7.round7_build_model(model_name, cfg)
        assert sum(p.numel() for p in model.parameters()) == want
        if model_name == "rolejepa_final":
            assert model.jepa_target_mode == "teacher"
            assert hasattr(model, "jepa_predictor")
        else:
            assert not hasattr(model, "jepa_predictor")
    with pytest.raises(ValueError, match="jepa_target='teacher'"):
        r7.round7_build_model(
            "rolejepa_final", {**cfg, "jepa_target": "teacher_next"})
    bad_args = parser.parse_args([])
    bad_args.jepa_target = "teacher_next"
    with pytest.raises(SystemExit, match="jepa_target must be"):
        r7.config_from_args(bad_args)

    # Hook monkeypatch is active only inside train context and restored after.
    orig_build, orig_loss = r1.build_model, r1.compute_loss
    with r7.round7_r1_hooks():
        assert r1.build_model is r7.round7_build_model
        assert r1.compute_loss is r7.round7_compute_loss
    assert r1.build_model is orig_build
    assert r1.compute_loss is orig_loss

    # teacher-latents requirement for rolejepa_final teacher target.
    with pytest.raises(SystemExit, match="teacher-latents is required"):
        r7.main([
            "--model", "rolejepa_final", "--jepa-target", "teacher",
            "--data-dir", str(setup["data_dir"])])

    # Trainer augmentation copy reproduces the frozen Round5 manifest bytes.
    raw_aug = r7.generate_raw_augmentation(setup["raw_splits"])
    assert raw_aug == setup["raw_aug"] == r5.generate_raw_augmentation(
        setup["raw_splits"])
    manifest, file_sha = r7.load_aug_manifest()
    assert file_sha == r7.EXPECTED_AUG_MANIFEST_SHA == (
        "f107c02a55ac21318a175df012ead375c1953976fb429d11fd2418d6e6fd2cf2")
    assert manifest["canonical_sha256"] == (
        "992f48fc87cefe2bf946b98add90ef80458ae0d2e36b629ee40067b382ca775c")
    assert manifest["rows_sha256"] == {
        "arith": "10e7a4627de3a048711db4063c3fa2519a8f18e9cdf4e54686f618ecbcf09274",
        "date": "c1afa276c67e4f4d164b0945c2f12a4b8244a7d948b4153ae8030c5df8193473",
    }
    r7.verify_augmentation(
        manifest, raw_aug, setup["raw_splits"], 10000, 10000)
    train, n_orig, n_aug = r7.build_train_examples(
        setup["raw_splits"], setup["tokenizer"], raw_aug)
    assert n_orig == 3360 and n_aug == 20000 and len(train) == 23360
    assert len({ex["id"] for ex in train}) == 23360
    assert sum(1 for ex in train if ex["skill"] == "arith") == 1680 + 10000
    assert sum(1 for ex in train if ex["skill"] == "date") == 1680 + 10000


def _fake_bucket(family: str, exact_count: int,
                 extraction_count: int = 360) -> dict:
    templates = r7agg.EVAL_TEMPLATE_COUNTS[family]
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
        "round": 7,
        "model": model,
        "seed": seed,
        **r7agg.EXPECTED_CONFIG,
        "diagnostic": False,
        "frozen_eval": True,
        "eval_split": "eval",
        "split_version": r7eval.E3_SPLIT_VERSION,
        "split_seed": r7eval.E3_SEED,
        "eval_sha256": r7agg.EXPECTED_EVAL_SHA,
        "eval_canonical_sha256": r7agg.EXPECTED_EVAL_SHA,
        "eval_manifest": r7agg.EXPECTED_MANIFEST_REL,
        "eval_manifest_sha256": r7agg.EXPECTED_MANIFEST_SHA,
        "input_shas": dict(r7agg.EXPECTED_INPUT_SHAS),
        "tokenizer_sha256": r7agg.EXPECTED_INPUT_SHAS["tokenizer"],
        "params": r7agg.EXPECTED_PARAMS[model],
        "trainable": r7agg.EXPECTED_PARAMS[model],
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
            "version": r7agg.AUG_VERSION,
            "manifest_sha256": r7agg.EXPECTED_AUG_MANIFEST_SHA,
            "canonical_sha256": r7agg.EXPECTED_AUG_CANONICAL_SHA,
            "rows_sha256": dict(r7agg.EXPECTED_AUG_ROWS_SHA),
            **r7agg.EXPECTED_AUG_COUNTS,
            "date_template_rows": dict(
                r7agg.EXPECTED_AUG_DATE_TEMPLATE_ROWS),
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
        for seed in r7agg.SEEDS:
            (path / f"run_{model}_s{seed}.json").write_bytes(
                (json.dumps(_fake_run(model, seed)) + "\n").encode("utf-8"))


def test_aggregate_load_runs_and_main_synthetic(tmp_path):
    assert r7agg.ROUND == 7
    assert r7agg.SEEDS == (9, 10, 11)
    assert r7agg.STEPS == 32000
    assert r7agg.EXPECTED_CONFIG["steps"] == 32000
    assert r7agg.EXPECTED_CONFIG["dim"] == 128
    assert r7agg.EXPECTED_CONFIG["jepa_target"] == "teacher"
    assert r7agg.EXPECTED_PARAMS == {
        "rolece_dense": 1725952, "rolejepa_final": 1791872,
        "rolece_final": 1725952, "tokenlm": 1330304}
    assert r7agg.EXPECTED_EVAL_SHA == r7eval.EXPECTED_E3_CANONICAL_SHA
    assert r7agg.EXPECTED_MANIFEST_SHA == r7eval.EXPECTED_E3_MANIFEST_SHA
    assert r7agg.EXPECTED_MANIFEST_REL == (
        "research/jepa_applied_round7_eval_manifest.json")
    assert r7agg.EXPECTED_AUG_MANIFEST_SHA == (
        "f107c02a55ac21318a175df012ead375c1953976fb429d11fd2418d6e6fd2cf2")
    assert r7agg.EXPECTED_AUG_CANONICAL_SHA == (
        "992f48fc87cefe2bf946b98add90ef80458ae0d2e36b629ee40067b382ca775c")

    art = tmp_path / "artifacts"
    _write_fake_artifacts(art)
    runs, problems = r7agg.load_runs(art)
    assert problems == []
    assert set(runs) == set(r1.MODELS)
    for model in r1.MODELS:
        assert set(runs[model]) == {9, 10, 11}
    summary_models = r7agg.summarize_runs(runs)
    assert summary_models["rolejepa_final"]["families"]["arith"]["exact"][
        "seeds"] == [0.9, 0.9, 0.9]
    assert summary_models["rolejepa_final"]["params"] == [1791872] * 3

    # Frozen round/steps/dim/target/manifest/aug provenance are enforced.
    path = art / "run_rolece_dense_s9.json"
    original = json.loads(path.read_text(encoding="utf-8"))
    for field, value in (("round", 6), ("steps", 16000), ("dim", 96),
                         ("jepa_target", "teacher_next"), ("seed", 0)):
        bad = copy.deepcopy(original)
        bad[field] = value
        path.write_text(json.dumps(bad), encoding="utf-8")
        _, probs = r7agg.load_runs(art)
        assert probs
        path.write_text(json.dumps(original), encoding="utf-8")
    bad = copy.deepcopy(original)
    bad["eval_manifest_sha256"] = "0" * 64
    path.write_text(json.dumps(bad), encoding="utf-8")
    _, probs = r7agg.load_runs(art)
    assert probs
    bad = copy.deepcopy(original)
    bad["augmentation"]["manifest_sha256"] = "0" * 64
    path.write_text(json.dumps(bad), encoding="utf-8")
    _, probs = r7agg.load_runs(art)
    assert probs
    path.write_text(json.dumps(original), encoding="utf-8")

    out = tmp_path / "summary.json"
    rc = r7agg.main([
        "--artifacts", str(art), "--out", str(out),
        "--manifest", str(E3_MANIFEST_PATH), "--data-dir", str(DATA)])
    assert rc == 0
    summary = json.loads(out.read_text(encoding="utf-8"))
    assert summary["integrity_ok"] is True
    assert summary["problems"] == []
    assert summary["round"] == 7
    assert summary["prereg"] == "docs/JEPA_APPLIED_ROUND7_PREREG.md"
    assert summary["manifest"] == (
        "research/jepa_applied_round7_eval_manifest.json")
    assert summary["manifest_sha256"] == r7eval.EXPECTED_E3_MANIFEST_SHA
    assert summary["manifest_sha256"] == (
        "eb084975e992e258c367d055be36a7d06c19a2bb74841591a3466b880d52fa23")
    assert summary["eval_sha256"] == r7eval.EXPECTED_E3_CANONICAL_SHA
    assert summary["eval_sha256"] == (
        "96830c674fd5c6ab7240f512ff4cc6338d24c7b3658f479c6460971534468a0a")
    assert summary["gates"] == {
        "G0": True, "G1": True, "G2": True, "G3": True, "G4": True}
    assert summary["outcome"] == "PASS"
    assert summary["round7_strict_g2"] is True
    assert summary["underlying_g2_rules"] == {
        "each_family_rule": True,
        "combined_rule": True,
        "ceiling_triggered": False,
        "round7_strict": True,
    }
    assert summary["gate_details"]["G2"]["round7_strict"] is True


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
    gates, outcome, _ = r7agg.compute_gates(_synthetic_summary(_base_exact()))
    assert gates == {"G0": True, "G1": True, "G2": True, "G3": True,
                     "G4": True}
    assert outcome == "PASS"

    # Strict G2: each-family gap >= .10 on both arith and date passes.
    exact = _base_exact()
    exact["rolejepa_final"] = {"arith": 0.65, "date": 0.65}
    gates, outcome, details = r7agg.compute_gates(
        _synthetic_summary(exact))
    assert gates["G2"] is True
    assert details["G2"]["each_family_rule"] is True
    assert details["G2"]["round7_strict"] is True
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
    gates, outcome, details = r7agg.compute_gates(summary)
    assert gates["G2"] is False
    assert outcome == "NO-GO"
    assert details["G2"]["each_family_rule"] is False
    assert details["G2"]["combined_rule"] is True
    assert details["G2"]["round7_strict"] is False
    assert gates["G0"] is True and gates["G1"] is True

    # Round6 NO-GO shape (arith gap -0.0139, date gap +.1870, combined .0866)
    # also fails strict G2 (and even the legacy combined rule here).
    exact = _base_exact()
    exact["rolece_final"] = {"arith": 0.60, "date": 0.60}
    exact["rolejepa_final"] = {"arith": 0.5861, "date": 0.7870}
    gates, outcome, details = r7agg.compute_gates(
        _synthetic_summary(exact))
    assert gates["G2"] is False and outcome == "NO-GO"
    assert details["G2"]["each_family_rule"] is False
    assert details["G2"]["combined_rule"] is False
    assert details["G2"]["round7_strict"] is False

    # Ceiling rule: rolece_final family mean >= .90 forces G2/NO-GO even when
    # the each-family gap is >= .10.
    exact = _base_exact()
    exact["rolece_final"] = {"arith": 0.55, "date": 0.90}
    exact["rolejepa_final"] = {"arith": 0.75, "date": 1.0}
    gates, outcome, details = r7agg.compute_gates(
        _synthetic_summary(exact))
    assert details["G2"]["each_family_rule"] is True
    assert details["G2"]["ceiling_triggered"] is True
    assert details["G2"]["round7_strict"] is False
    assert gates["G2"] is False and outcome == "NO-GO"

    # G1 dense anchor thresholds and G0 integrity.
    exact = _base_exact()
    exact["rolece_dense"]["date"] = 0.49
    gates, outcome, _ = r7agg.compute_gates(_synthetic_summary(exact))
    assert gates["G1"] is False and outcome == "NO-GO"
    extraction = {m: {"arith": 1.0, "date": 1.0} for m in r1.MODELS}
    extraction["rolece_dense"]["arith"] = 0.94
    gates, outcome, _ = r7agg.compute_gates(
        _synthetic_summary(_base_exact(), extraction=extraction))
    assert gates["G1"] is False and outcome == "NO-GO"
    gates, outcome, _ = r7agg.compute_gates(
        _synthetic_summary(_base_exact(), integrity_ok=False))
    assert gates["G0"] is False and outcome == "NO-GO"

    # G3 failure with G0+G1+strict-G2 true -> PARTIAL.
    exact = _base_exact()
    exact["tokenlm"] = {"arith": 0.61, "date": 0.61}
    gates, outcome, _ = r7agg.compute_gates(_synthetic_summary(exact))
    assert gates["G3"] is False and outcome == "PARTIAL"
    # G3 combined rule passes with each-family gap >= 0.
    exact["tokenlm"] = {"arith": 0.60, "date": 0.10}
    exact["rolejepa_final"] = {"arith": 0.71, "date": 0.70}
    gates, _, details = r7agg.compute_gates(_synthetic_summary(exact))
    assert gates["G3"] is True
    assert details["G3"]["combined_rule"] is True

    # G4 collapse thresholds -> PARTIAL when G0+G1+G2 hold.
    gates, outcome, _ = r7agg.compute_gates(_synthetic_summary(
        _base_exact(),
        collapse={"effective_rank": 2.9, "energy_fraction": 0.8,
                  "mean_cosine": 0.1}))
    assert gates["G4"] is False and outcome == "PARTIAL"
    gates, outcome, _ = r7agg.compute_gates(_synthetic_summary(
        _base_exact(),
        collapse={"effective_rank": 10.0, "energy_fraction": 0.04,
                  "mean_cosine": 0.1}))
    assert gates["G4"] is False and outcome == "PARTIAL"
    extraction = {m: {"arith": 1.0, "date": 1.0} for m in r1.MODELS}
    extraction["rolejepa_final"]["date"] = 0.94
    gates, outcome, _ = r7agg.compute_gates(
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
    r7eval.verify_e3_manifest(
        setup["manifest"], setup["data_dir"],
        tokenizer=setup["tokenizer"],
        expected_manifest_sha=r7eval.EXPECTED_E3_MANIFEST_SHA,
        expected_canonical_sha=r7eval.EXPECTED_E3_CANONICAL_SHA)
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
