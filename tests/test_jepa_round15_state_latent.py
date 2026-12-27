"""Unit checks for JEPA Round15 real-token skill-trace executor (CPU, tiny)."""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from datetime import date, timedelta
from pathlib import Path

import pytest
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))
sys.path.insert(0, str(ROOT / "src"))

import jepa_round15_state_latent as r15  # noqa: E402
import jepa_round15_aggregate as r15agg  # noqa: E402

DATA = ROOT / "data"
MANIFEST = ROOT / "research" / "jepa_round15_eval_manifest.json"


@pytest.fixture(scope="module")
def tokenizer():
    return r15.load_tokenizer(DATA)


def _arith_row(answer: str, final: str, template: str = "h1",
               row_id: str = "test-arith",
               prompt: str | None = None) -> dict:
    return {
        "id": row_id,
        "skill": "arith",
        "prompt": prompt or (
            "A field has 22 rows of 8 plants; 15 are harvested. "
            "How many remain? End with 'Answer: <integer>'."),
        "answer": answer,
        "final": final,
        "template": template,
        "check": {"kind": "integer", "value": int(final)},
        "split": "train",
    }


def _date_row(answer: str, final: str, template: str = "d1",
              row_id: str = "test-date",
              prompt: str | None = None) -> dict:
    return {
        "id": row_id,
        "skill": "date",
        "prompt": prompt or (
            "What date is 113 days later than 2029-09-07? "
            "End with 'Answer: YYYY-MM-DD'."),
        "answer": answer,
        "final": final,
        "template": template,
        "check": {"kind": "iso_date", "value": final},
        "split": "train",
    }


def _tiny_examples(tokenizer):
    rows = [
        _arith_row("23 x 3 = 69; 69 - 9 = 60. Answer: 60", "60"),
        _arith_row("8 x 7 = 56; 10 + 56 = 66. Answer: 66", "66", "a3"),
    ]
    return r15.prepare_rows(rows, tokenizer)


def _tiny_config() -> dict:
    return {
        "dim": 16, "heads": 2, "layers": 1, "ff": 32, "hidden": 32,
        "dec_hidden": 16, "max_seq": 64, "tie_embeddings": True,
    }


def _fake_run(model: str, seed: int) -> dict:
    families = {}
    for family in r15.FAMILIES:
        families[family] = {
            "exact": 252, "total": r15agg.EVAL_TOTAL, "exact_rate": 0.70,
            "extracted": r15agg.EVAL_TOTAL, "extraction_rate": 1.0,
            "by_template": {"h1": {"exact": 252, "total": r15agg.EVAL_TOTAL,
                                   "exact_rate": 0.70,
                                   "extracted": r15agg.EVAL_TOTAL,
                                   "extraction_rate": 1.0}},
            "rows": [{} for _ in range(r15agg.EVAL_TOTAL)],
        }
    return {
        "model": model,
        "seed": seed,
        **r15agg.EXPECTED_CONFIG,
        "diagnostic": False,
        "frozen_eval": True,
        "eval_split": "eval",
        "split_version": r15.SPLIT_VERSION,
        "split_seed": r15.SPLIT_SEED,
        "eval_sha256": r15agg.EXPECTED_EVAL_SHA,
        "eval_manifest": r15agg.EXPECTED_MANIFEST_REL,
        "eval_manifest_sha256": "0" * 64,
        "input_shas": dict(r15agg.EXPECTED_INPUT_SHAS),
        "tokenizer_sha256": r15agg.EXPECTED_INPUT_SHAS["tokenizer"],
        "saved_train_latents_sha256": (
            "a" * 64 if model == "rolece_dense" else ""),
        "teacher_latents_sha256": (
            "a" * 64 if model == "rolejepa_final" else ""),
        "params": 100,
        "trainable": 100,
        "param_breakdown": {"trainable": {}, "frozen": {}},
        "device": "cpu",
        "seconds": 1.0,
        "last_loss_parts": {"ce": 1.0},
        "train_log": [],
        "families": families,
        "collapse": (
            None if model == "tokenlm" else
            {"effective_rank": 12.0, "energy_fraction": 0.5,
             "mean_cosine": 0.1}),
    }


def _write_tokenizer_dir(tmp_path):
    data_dir = tmp_path / "data"
    data_dir.mkdir(parents=True)
    shutil.copyfile(DATA / "chat_en_bpe8k.json",
                    data_dir / "chat_en_bpe8k.json")
    return data_dir


def test_frozen_eval_manifest_and_split_audit(tmp_path):
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    assert manifest["eval_sha256"] == r15agg.EXPECTED_EVAL_SHA
    data, problems = r15agg.verify_manifest(MANIFEST)
    assert data is not None and problems == []
    recomputed = r15.build_eval_manifest(
        DATA, expected_source_shas=r15.SOURCE_SHAS_EXPECTED)
    assert recomputed["eval_sha256"] == manifest["eval_sha256"]
    assert recomputed["input_shas"] == manifest["input_shas"]
    assert recomputed["counts"] == manifest["counts"]
    assert recomputed["templates"] == manifest["templates"]
    assert recomputed["split_audit"]["normalized_prompt_overlap"] == 0
    assert recomputed["split_audit"]["jaccard"] == 0.0
    assert all(recomputed["split_audit"]["strata_coverage_matched"].values())
    counts = recomputed["counts"]
    assert counts["arith_source"] == 12000
    assert counts["arith_train"] == 8400
    assert counts["arith_dev"] == 1800
    assert counts["arith_eval"] == 1800
    assert "no skills_v24 data" in manifest["holdout_usage"]
    assert manifest["generator"]["seed"] == r15.GEN_SEED
    assert manifest["generator"]["rows"] == 12000
    assert manifest["generator"]["max_multiplication_factor"] == 9
    for key, want in r15agg.EXPECTED_INPUT_SHAS.items():
        assert recomputed["input_shas"][key] == want

    with pytest.raises(ValueError):
        r15.verify_file_sha(MANIFEST, "0" * 64)

    tampered = tmp_path / "manifest.json"
    bad = dict(manifest)
    bad["eval_sha256"] = "1" * 64
    tampered.write_text(json.dumps(bad), encoding="utf-8")
    _, problems = r15agg.verify_manifest(tampered)
    assert any("eval sha" in problem for problem in problems)
    bad = dict(manifest)
    bad["input_shas"] = dict(manifest["input_shas"])
    bad["input_shas"]["generated_source"] = "2" * 64
    tampered.write_text(json.dumps(bad), encoding="utf-8")
    _, problems = r15agg.verify_manifest(tampered)
    assert any("input sha generated_source" in problem for problem in problems)
    bad = dict(manifest)
    bad["split_audit"] = dict(manifest["split_audit"])
    bad["split_audit"]["normalized_prompt_overlap"] = 1
    tampered.write_text(json.dumps(bad), encoding="utf-8")
    _, problems = r15agg.verify_manifest(tampered)
    assert any("overlap" in problem for problem in problems)


def test_deterministic_split_disjoint_strata(tokenizer):
    rows_by_family, shas = r15.load_source_rows(
        DATA, expected_source_shas=r15.SOURCE_SHAS_EXPECTED)
    split_a = r15.split_rows(rows_by_family, tokenizer, seed=r15.SPLIT_SEED)
    split_b = r15.split_rows(rows_by_family, tokenizer, seed=r15.SPLIT_SEED)
    for split in r15.SPLITS:
        for family in r15.FAMILIES:
            assert [row["id"] for row in split_a[split][family]] == [
                row["id"] for row in split_b[split][family]]
            assert len(split_a[split][family]) == (
                8400 if split == "train" else 1800)
    audit = r15.split_audit(split_a, rows_by_family, tokenizer)
    assert audit["normalized_prompt_overlap"] == 0
    assert audit["id_overlap"] == 0
    assert audit["jaccard"] == 0.0
    assert all(audit["strata_coverage_matched"].values())
    seen = set()
    for split in r15.SPLITS:
        for family in r15.FAMILIES:
            for row in split_a[split][family]:
                key = r15.normalize_prompt(row["prompt"])
                assert key not in seen
                seen.add(key)
    for key, want in r15agg.EXPECTED_INPUT_SHAS.items():
        if key != "tokenizer":
            assert shas[key] == want


def test_parse_trace_masking_and_no_gold_leakage(tokenizer):
    examples = _tiny_examples(tokenizer)
    first, add_template = examples
    assert first["masked_steps"] == [
        "23 x 3 = <mask>", "<mask> - 9 = <mask>"]
    assert first["gold_steps"] == ["23 x 3 = 69", "69 - 9 = 60"]
    assert first["step_masked_ids"][0].count(r15.MASK_ID) == 1
    assert first["step_masked_ids"][1].count(r15.MASK_ID) == 2
    for result in first["step_results"]:
        assert result not in " ".join(first["masked_steps"])
    assert first["step_result_ids"][-1] == first["final_ids"]
    assert first["final_ids"][-1] == r15.EOS_ID
    assert first["step_result_values"] == [69, 60]

    assert add_template["masked_steps"] == [
        "8 x 7 = <mask>", "10 + <mask> = <mask>"]
    assert add_template["step_result_values"] == [56, 66]
    odd = r15.parse_trace(
        _arith_row("5 x 6 = 30; 30 + 30 = 60. Answer: 60", "60"),
        tokenizer)
    assert odd["masked_steps"] == [
        "5 x 6 = <mask>", "<mask> + <mask> = <mask>"]
    assert odd["step_result_values"] == [30, 60]
    single = r15.parse_trace(
        _arith_row("22 - 3 = 19. Answer: 19", "19"), tokenizer)
    assert single["masked_steps"] == ["22 - 3 = <mask>"]
    assert single["step_result_values"] == [19]
    assert len(single["step_masked_ids"]) == 1


def test_shapes_padding_causality_and_tied_embeddings(tokenizer):
    examples = _tiny_examples(tokenizer)
    cfg = _tiny_config()
    torch.manual_seed(0)
    jepa = r15.build_model("rolejepa_final", cfg)
    batch = r15.collate_executor(examples)
    h_seq = jepa.rollout(batch["prompt_ids"], batch["prompt_mask"],
                         batch["step_ids"], batch["step_mask"])
    assert h_seq.shape == (2, 2, cfg["dim"])
    assert torch.isfinite(h_seq).all()
    rows = torch.arange(2)
    last = batch["lengths"] - 1
    h_final = h_seq[rows, last]
    logits = jepa.decode_logits(
        h_final, batch["result_ids"][rows, last])
    assert logits.shape == (2, batch["result_ids"].shape[2], r15.VOCAB_SIZE)
    assert torch.isfinite(logits).all()
    # Tied readout: logits are exactly linear projection of the token
    # embedding matrix.
    assert not hasattr(jepa, "readout")
    expected = torch.nn.functional.linear(
        h_final, jepa.encoder.tok.weight)
    assert torch.allclose(
        jepa.readout_logits(h_final), expected, atol=1e-5)

    single = r15.collate_executor(examples[:1])
    h_single = jepa.rollout(
        single["prompt_ids"], single["prompt_mask"],
        single["step_ids"], single["step_mask"])
    assert torch.allclose(h_single[0], h_seq[0], atol=1e-5)
    assert hasattr(jepa, "target_state")
    assert all(not p.requires_grad for p in jepa.target_state.parameters())
    assert sum(p.numel() for p in jepa.parameters() if p.requires_grad) < \
        sum(p.numel() for p in jepa.parameters())
    gold_a = jepa.target_latents(batch["step_values"])
    assert gold_a.shape == (2, 2, cfg["dim"])
    assert batch["step_values"].shape == (2, 2)
    assert int(batch["step_values"][0, 0]) == 69
    changed = batch["step_values"].clone()
    changed[0, 0] = (int(changed[0, 0]) + 1) % r15.VALUE_VOCAB
    gold_b = jepa.target_latents(changed)
    assert not torch.allclose(gold_a[0, 0], gold_b[0, 0])
    changed[0, 0] = -1
    with pytest.raises(ValueError):
        jepa.target_latents(changed)
    # Online rollout/logits never depend on gold/dense targets.
    assert torch.allclose(
        jepa.rollout(batch["prompt_ids"], batch["prompt_mask"],
                     batch["step_ids"], batch["step_mask"]),
        h_seq, atol=1e-6)

    ce_final = r15.build_model("rolece_final", cfg)
    assert not hasattr(ce_final, "target_state")
    assert sum(p.numel() for p in ce_final.parameters()) == \
        sum(p.numel() for p in ce_final.parameters() if p.requires_grad)

    lm = r15.build_model("tokenlm", cfg)
    assert not hasattr(lm, "head")
    sep_ids = r15.stream_sep_ids(tokenizer)
    lm_batch = r15.collate_tokenlm(examples, sep_ids)
    lm_logits = lm(lm_batch["ids"])
    assert lm_logits.shape == (
        2, lm_batch["ids"].shape[1], r15.VOCAB_SIZE)
    assert torch.isfinite(lm_logits).all()
    single_lm = r15.collate_tokenlm(examples[:1], sep_ids)
    lm_single = lm(single_lm["ids"])
    prefix = r15.tokenlm_prefix(examples[0], sep_ids)
    assert torch.allclose(
        lm_single[0, len(prefix) - 1],
        lm_logits[0, len(prefix) - 1], atol=1e-5)


def test_loss_parts_final_dense_jepa_tokenlm(tokenizer):
    examples = _tiny_examples(tokenizer)
    cfg = _tiny_config()
    batch = r15.collate_executor(examples)
    device = torch.device("cpu")

    jepa = r15.build_model("rolejepa_final", cfg)
    loss, parts = r15.compute_loss(
        jepa, batch, device, use_latent=True, dense_ce=False)
    assert torch.isfinite(loss)
    assert set(parts) == {"ce", "jepa", "sigreg"}
    assert all(torch.isfinite(torch.tensor(v)) for v in parts.values())

    ce_final = r15.build_model("rolece_final", cfg)
    loss, parts = r15.compute_loss(
        ce_final, batch, device, use_latent=False, dense_ce=False)
    assert torch.isfinite(loss)
    assert set(parts) == {"ce"}

    dense = r15.build_model("rolece_dense", cfg)
    loss, parts = r15.compute_loss(
        dense, batch, device, use_latent=False, dense_ce=True)
    assert torch.isfinite(loss)
    assert set(parts) == {"ce"}

    lm = r15.build_model("tokenlm", cfg)
    lm_batch = r15.collate_tokenlm(examples, r15.stream_sep_ids(tokenizer))
    loss, parts = r15.compute_tokenlm_loss(lm, lm_batch, device)
    assert torch.isfinite(loss)
    assert set(parts) == {"ce"}


def test_train_path_never_reads_holdout_and_diagnostic_cpu(
        tmp_path, tokenizer):
    data_dir = _write_tokenizer_dir(tmp_path)
    rows_by_family, input_shas = r15.load_source_rows(
        data_dir, expected_source_shas=r15.SOURCE_SHAS_EXPECTED)
    assert len(rows_by_family["arith"]) == 12000
    assert input_shas["generator_script"] == r15.GENERATOR_SCRIPT_SHA256
    assert input_shas["generated_source"] == r15.GENERATED_SOURCE_SHA256
    assert input_shas["tokenizer"] == r15.TOKENIZER_SHA256
    split = r15.split_rows(rows_by_family, tokenizer, seed=r15.SPLIT_SEED)
    assert len(split["train"]["arith"]) == 8400
    assert len(split["dev"]["arith"]) == 1800
    assert len(split["eval"]["arith"]) == 1800
    assert not (data_dir / "skills_v24").exists()

    out_path = tmp_path / "diagnostic.json"
    rc = r15.main([
        "--model", "rolejepa_final", "--seed", "0", "--steps", "1",
        "--batch", "2", "--dim", "16", "--heads", "2", "--layers", "1",
        "--ff", "32", "--hidden", "32", "--dec-hidden", "16",
        "--max-seq", "64", "--max-answer-tokens", "4",
        "--data-dir", str(data_dir), "--device", "cpu",
        "--diagnostic", "--jepa-target", "state",
        "--diagnostic-limit", "8",
        "--log-every", "1", "--out", str(out_path),
    ])
    assert rc == 0
    report = json.loads(out_path.read_text(encoding="utf-8"))
    assert report["diagnostic"] is True
    assert report["frozen_eval"] is False
    assert report["eval_split"] == "dev"
    assert "eval_sha256" not in report
    assert report["split_counts"] == {
        "arith_train": 8400, "arith_dev": 1800, "arith_eval": 1800,
    }
    assert set(report["last_loss_parts"]) == {"ce", "jepa", "sigreg"}
    assert set(report["families"]) == set(r15.FAMILIES)
    assert report["families"]["arith"]["total"] == 8
    assert report["collapse"] is not None
    assert "readout" not in report["param_breakdown"]["trainable"]
    assert "target_state_frozen" in report["param_breakdown"]["frozen"]
    assert len(report["train_log"]) == 1
    assert not (data_dir / "skills_v24").exists()


def test_aggregate_rejects_altered_config_sha_and_ceiling(tmp_path):
    artifacts = tmp_path / "artifacts"
    artifacts.mkdir()
    for model in r15.MODELS:
        for seed in r15.SEEDS:
            path = artifacts / f"run_{model}_s{seed}.json"
            path.write_bytes(
                (json.dumps(_fake_run(model, seed)) + "\n").encode("utf-8"))
    runs, problems = r15agg.load_runs(artifacts)
    assert problems == []
    summary = {"models": r15agg.summarize_runs(runs)}
    gates, outcome, details = r15agg.compute_gates(summary)
    assert gates["G1"] is True
    assert gates["G2"] is False  # .70 - .70 = 0
    assert outcome == "NO-GO"
    assert details["ceiling_rule"]["triggered"] is False

    summary = {"models": r15agg.summarize_runs(runs)}
    for model in ("rolejepa_final", "rolece_dense"):
        for family in r15.FAMILIES:
            summary["models"][model]["families"][family]["exact"]["mean"] = 0.80
            summary["models"][model]["families"][family][
                "extraction_rate"]["mean"] = 1.0
    summary["models"]["rolejepa_final"]["combined"]["exact"]["mean"] = 0.80
    summary["models"]["rolejepa_final"]["combined"]["extraction_rate"][
        "mean"] = 1.0
    for model in ("rolece_final", "tokenlm"):
        for family in r15.FAMILIES:
            summary["models"][model]["families"][family]["exact"]["mean"] = 0.50
        summary["models"][model]["combined"]["exact"]["mean"] = 0.50
    summary["models"]["rolejepa_final"]["collapse_mean"] = {
        "effective_rank": 12.0, "energy_fraction": 0.5, "mean_cosine": 0.1}
    gates, outcome, details = r15agg.compute_gates(summary)
    assert gates == {"G1": True, "G2": True, "G3": True, "G4": True}
    assert outcome == "PASS"
    summary["models"]["rolece_final"]["families"]["arith"]["exact"][
        "mean"] = 0.90
    summary["models"]["rolece_final"]["combined"]["exact"]["mean"] = 0.70
    gates, outcome, details = r15agg.compute_gates(summary)
    assert gates["G2"] is False
    assert outcome == "NO-GO"
    assert details["ceiling_rule"]["triggered"] is True

    path = artifacts / "run_rolejepa_final_s0.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    good = json.dumps(data)
    data["steps"] = 500
    path.write_text(json.dumps(data), encoding="utf-8")
    _, problems = r15agg.load_runs(artifacts)
    assert any("config steps" in problem for problem in problems)
    path.write_text(good, encoding="utf-8")

    data = json.loads(good)
    data["eval_sha256"] = "3" * 64
    path.write_text(json.dumps(data), encoding="utf-8")
    _, problems = r15agg.load_runs(artifacts)
    assert any("eval sha mismatch" in problem for problem in problems)
    path.write_text(good, encoding="utf-8")

    data = json.loads(good)
    data["input_shas"] = dict(data["input_shas"])
    data["input_shas"]["generated_source"] = "4" * 64
    path.write_text(json.dumps(data), encoding="utf-8")
    _, problems = r15agg.load_runs(artifacts)
    assert any("input sha generated_source" in problem for problem in problems)
    data = json.loads(good)
    data["diagnostic"] = True
    path.write_text(json.dumps(data), encoding="utf-8")
    _, problems = r15agg.load_runs(artifacts)
    assert any("non-final" in problem for problem in problems)
    path.write_text(good, encoding="utf-8")

    data = json.loads(good)
    data["split_version"] = "wrong"
    path.write_text(json.dumps(data), encoding="utf-8")
    _, problems = r15agg.load_runs(artifacts)
    assert any("split_version" in problem for problem in problems)
    path.write_text(good, encoding="utf-8")

    path.unlink()
    _, problems = r15agg.load_runs(artifacts)
    assert any("missing" in problem for problem in problems)
