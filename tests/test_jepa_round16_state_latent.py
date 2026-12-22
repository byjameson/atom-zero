"""Unit checks for JEPA Round16 multi-family skill-trace executor (CPU, tiny)."""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import pytest
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))
sys.path.insert(0, str(ROOT / "src"))

import jepa_round16_state_latent as r16  # noqa: E402
import jepa_round16_aggregate as r16agg  # noqa: E402

DATA = ROOT / "data"
MANIFEST = ROOT / "research" / "jepa_round16_eval_manifest.json"
ROUND14_EVAL_SHA = (
    "70f08356ba58e4a35bc302209d7423a751d3a24f3579cd54297670cb6a35d252")
ROUND15_EVAL_SHA = (
    "613eb1f8f48302e740ebe390a01e58ee540589eb899f73a116665bb9c1a1a7b7")


@pytest.fixture(scope="module")
def tokenizer():
    return r16.load_tokenizer(DATA)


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
            "What date is 5 days after 2026-01-12? "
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
        _date_row(
            "Start 2026-01-12; add 5 days = 2026-01-17. Answer: 2026-01-17",
            "2026-01-17"),
    ]
    return r16.prepare_rows(rows, tokenizer)


def _tiny_config() -> dict:
    return {
        "dim": 16, "heads": 2, "layers": 1, "ff": 32, "hidden": 32,
        "dec_hidden": 16, "max_seq": 64, "tie_embeddings": True,
    }


def _fake_run(model: str, seed: int) -> dict:
    families = {}
    for family in r16.FAMILIES:
        families[family] = {
            "exact": 630, "total": r16agg.EVAL_TOTAL, "exact_rate": 0.70,
            "extracted": r16agg.EVAL_TOTAL, "extraction_rate": 1.0,
            "by_template": {"a1" if family == "arith" else "d1": {
                "exact": 630, "total": r16agg.EVAL_TOTAL,
                "exact_rate": 0.70,
                "extracted": r16agg.EVAL_TOTAL,
                "extraction_rate": 1.0}},
            "rows": [{} for _ in range(r16agg.EVAL_TOTAL)],
        }
    return {
        "model": model,
        "seed": seed,
        **r16agg.EXPECTED_CONFIG,
        "diagnostic": False,
        "frozen_eval": True,
        "eval_split": "eval",
        "split_version": r16.SPLIT_VERSION,
        "split_seed": r16.SPLIT_SEED,
        "eval_sha256": r16agg.EXPECTED_EVAL_SHA,
        "eval_manifest": r16agg.EXPECTED_MANIFEST_REL,
        "eval_manifest_sha256": "0" * 64,
        "input_shas": dict(r16agg.EXPECTED_INPUT_SHAS),
        "tokenizer_sha256": r16agg.EXPECTED_INPUT_SHAS["tokenizer"],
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
    assert manifest["eval_sha256"] == r16agg.EXPECTED_EVAL_SHA
    assert manifest["eval_sha256"] not in (
        ROUND14_EVAL_SHA, ROUND15_EVAL_SHA)
    data, problems = r16agg.verify_manifest(MANIFEST)
    assert data is not None and problems == []
    recomputed = r16.build_eval_manifest(
        DATA, expected_source_shas=r16.SOURCE_SHAS_EXPECTED)
    assert recomputed["eval_sha256"] == manifest["eval_sha256"]
    assert recomputed["input_shas"] == manifest["input_shas"]
    assert recomputed["counts"] == manifest["counts"]
    assert recomputed["templates"] == manifest["templates"]
    assert recomputed["split_audit"]["normalized_prompt_overlap"] == 0
    assert recomputed["split_audit"]["id_overlap"] == 0
    assert recomputed["split_audit"]["jaccard"] == 0.0
    assert all(recomputed["split_audit"]["strata_coverage_matched"].values())
    counts = recomputed["counts"]
    for family in ("arith", "date"):
        assert counts[f"{family}_source"] == 6000
        assert counts[f"{family}_train"] == 4200
        assert counts[f"{family}_dev"] == 900
        assert counts[f"{family}_eval"] == 900
    assert "no skills_v24 data" in manifest["holdout_usage"]
    generator = manifest["generator"]
    assert generator["seed"] == r16.GEN_SEED == 1616
    assert generator["rows_total"] == 12000
    assert generator["arith"]["rows"] == 6000
    assert generator["arith"]["templates"] == list(r16.GEN_TEMPLATES)
    assert generator["arith"]["max_multiplication_factor"] == 9
    assert generator["date"]["rows"] == 6000
    assert generator["date"]["templates"] == list(r16.GEN_DATE_TEMPLATES)
    assert generator["date"]["holdout"] is False
    assert generator["date"]["pool_years"] == list(r16.DATE_POOL_YEARS)
    assert generator["date"]["pool_size"] == 228
    assert generator["date"]["calibration_mixture"][
        "same_month_rows"] == 4800
    assert generator["date"]["calibration_mixture"][
        "cross_month_rows"] == 1200
    assert manifest["split_version"] == (
        "skills_v24_generated_multifamily_stratified_v4")
    assert manifest["split_seed"] == 16
    for key, want in r16agg.EXPECTED_INPUT_SHAS.items():
        assert recomputed["input_shas"][key] == want
    # Tokenizer lengths fit the frozen defaults for both families.
    assert r16.DEFAULT_MAX_SEQ == 128
    assert r16.DEFAULT_MAX_ANSWER_TOKENS == 12
    assert r16.DEFAULT_STEPS == 3000
    assert r16agg.EXPECTED_CONFIG["steps"] == 3000
    assert r16agg.EXPECTED_CONFIG["date_sample_fraction"] == 0.5
    for family in ("arith", "date"):
        for split in r16.SPLITS:
            lengths = recomputed["split_audit"][
                "final_token_len_stats"][family][split]
            assert lengths and max(int(k) for k in lengths) <= (
                r16.DEFAULT_MAX_ANSWER_TOKENS - 1)

    with pytest.raises(ValueError):
        r16.verify_file_sha(MANIFEST, "0" * 64)

    tampered = tmp_path / "manifest.json"
    bad = dict(manifest)
    bad["eval_sha256"] = "1" * 64
    tampered.write_text(json.dumps(bad), encoding="utf-8")
    _, problems = r16agg.verify_manifest(tampered)
    assert any("eval sha" in problem for problem in problems)
    bad = dict(manifest)
    bad["input_shas"] = dict(manifest["input_shas"])
    bad["input_shas"]["generated_source_arith"] = "2" * 64
    tampered.write_text(json.dumps(bad), encoding="utf-8")
    _, problems = r16agg.verify_manifest(tampered)
    assert any(
        "input sha generated_source_arith" in problem
        for problem in problems)
    bad = dict(manifest)
    bad["input_shas"] = dict(manifest["input_shas"])
    bad["input_shas"]["generated_source_date"] = "3" * 64
    tampered.write_text(json.dumps(bad), encoding="utf-8")
    _, problems = r16agg.verify_manifest(tampered)
    assert any(
        "input sha generated_source_date" in problem
        for problem in problems)
    bad = dict(manifest)
    bad["split_audit"] = dict(manifest["split_audit"])
    bad["split_audit"]["normalized_prompt_overlap"] = 1
    tampered.write_text(json.dumps(bad), encoding="utf-8")
    _, problems = r16agg.verify_manifest(tampered)
    assert any("overlap" in problem for problem in problems)
    bad = dict(manifest)
    bad["counts"] = dict(manifest["counts"])
    bad["counts"]["date_eval"] = 1800
    tampered.write_text(json.dumps(bad), encoding="utf-8")
    _, problems = r16agg.verify_manifest(tampered)
    assert any("manifest count date_eval" in problem for problem in problems)


def test_deterministic_split_disjoint_strata(tokenizer):
    rows_by_family, shas = r16.load_source_rows(
        DATA, expected_source_shas=r16.SOURCE_SHAS_EXPECTED)
    assert len(rows_by_family["arith"]) == 6000
    assert len(rows_by_family["date"]) == 6000
    assert len({row["prompt"] for row in rows_by_family["date"]}) == 6000
    assert len({row["id"] for row in rows_by_family["arith"]}
               | {row["id"] for row in rows_by_family["date"]}) == 12000
    for row in rows_by_family["date"]:
        for holdout_date in ("2029-",):
            assert holdout_date not in row["prompt"]
            assert holdout_date not in row["answer"]
    split_a = r16.split_rows(rows_by_family, tokenizer, seed=r16.SPLIT_SEED)
    split_b = r16.split_rows(rows_by_family, tokenizer, seed=r16.SPLIT_SEED)
    for split in r16.SPLITS:
        for family in r16.FAMILIES:
            assert [row["id"] for row in split_a[split][family]] == [
                row["id"] for row in split_b[split][family]]
            want = 4200 if split == "train" else 900
            assert len(split_a[split][family]) == want
    audit = r16.split_audit(split_a, rows_by_family, tokenizer)
    assert audit["normalized_prompt_overlap"] == 0
    assert audit["id_overlap"] == 0
    assert audit["jaccard"] == 0.0
    assert all(audit["strata_coverage_matched"].values())
    assert set(audit["templates"]["arith_train"]) == set(r16.GEN_TEMPLATES)
    assert set(audit["templates"]["date_train"]) == set(
        r16.GEN_DATE_TEMPLATES)
    seen = set()
    for split in r16.SPLITS:
        for family in r16.FAMILIES:
            for row in split_a[split][family]:
                key = r16.normalize_prompt(row["prompt"])
                assert key not in seen
                seen.add(key)
    assert len(seen) == 12000
    for key, want in r16agg.EXPECTED_INPUT_SHAS.items():
        if key != "tokenizer":
            assert shas[key] == want


def test_parse_trace_masking_and_no_gold_leakage(tokenizer):
    examples = _tiny_examples(tokenizer)
    first, add_template, date_ex = examples
    assert first["masked_steps"] == [
        "23 x 3 = <mask>", "<mask> - 9 = <mask>"]
    assert first["gold_steps"] == ["23 x 3 = 69", "69 - 9 = 60"]
    assert first["step_masked_ids"][0].count(r16.MASK_ID) == 1
    assert first["step_masked_ids"][1].count(r16.MASK_ID) == 2
    for result in first["step_results"]:
        assert result not in " ".join(first["masked_steps"])
    assert first["step_result_ids"][-1] == first["final_ids"]
    assert first["final_ids"][-1] == r16.EOS_ID
    assert first["step_result_values"] == [69, 60]

    assert add_template["masked_steps"] == [
        "8 x 7 = <mask>", "10 + <mask> = <mask>"]
    assert add_template["step_result_values"] == [56, 66]

    assert date_ex["masked_steps"] == [
        "Start 2026-01-12; add 5 days = <mask>"]
    assert date_ex["gold_steps"] == [
        "Start 2026-01-12; add 5 days = 2026-01-17"]
    assert len(date_ex["step_masked_ids"]) == 1
    assert date_ex["step_masked_ids"][0].count(r16.MASK_ID) == 1
    assert "2026-01-17" not in date_ex["masked_steps"][0]
    assert date_ex["step_result_ids"][-1] == date_ex["final_ids"]
    assert date_ex["final_ids"][-1] == r16.EOS_ID
    assert date_ex["step_result_values"] == [0]
    assert date_ex["check"] == {
        "kind": "iso_date", "value": "2026-01-17"}
    odd = r16.parse_trace(
        _arith_row("5 x 6 = 30; 30 + 30 = 60. Answer: 60", "60"),
        tokenizer)
    assert odd["masked_steps"] == [
        "5 x 6 = <mask>", "<mask> + <mask> = <mask>"]
    assert odd["step_result_values"] == [30, 60]
    single = r16.parse_trace(
        _arith_row("22 - 3 = 19. Answer: 19", "19"), tokenizer)
    assert single["masked_steps"] == ["22 - 3 = <mask>"]
    assert single["step_result_values"] == [19]
    assert len(single["step_masked_ids"]) == 1
    date_weeks = r16.parse_trace(
        _date_row(
            "Start 2026-02-23; subtract 3 weeks = 2026-02-02. "
            "Answer: 2026-02-02",
            "2026-02-02", "d4",
            prompt=("Subtract 3 weeks from 2026-02-23; end with "
                    "'Answer: YYYY-MM-DD'.")),
        tokenizer)
    assert date_weeks["masked_steps"] == [
        "Start 2026-02-23; subtract 3 weeks = <mask>"]
    assert date_weeks["step_result_values"] == [0]


def test_shapes_padding_causality_and_tied_embeddings(tokenizer):
    examples = _tiny_examples(tokenizer)
    cfg = _tiny_config()
    torch.manual_seed(0)
    jepa = r16.build_model("rolejepa_final", cfg)
    batch = r16.collate_executor(examples)
    h_seq = jepa.rollout(batch["prompt_ids"], batch["prompt_mask"],
                         batch["step_ids"], batch["step_mask"])
    assert h_seq.shape == (3, 2, cfg["dim"])
    assert torch.isfinite(h_seq).all()
    rows = torch.arange(3)
    last = batch["lengths"] - 1
    assert batch["lengths"].tolist() == [2, 2, 1]
    h_final = h_seq[rows, last]
    logits = jepa.decode_logits(
        h_final, batch["result_ids"][rows, last])
    assert logits.shape == (3, batch["result_ids"].shape[2], r16.VOCAB_SIZE)
    assert torch.isfinite(logits).all()
    # Tied readout: logits are exactly linear projection of the token
    # embedding matrix.
    assert not hasattr(jepa, "readout")
    expected = torch.nn.functional.linear(
        h_final, jepa.encoder.tok.weight)
    assert torch.allclose(
        jepa.readout_logits(h_final), expected, atol=1e-5)

    single = r16.collate_executor(examples[:1])
    h_single = jepa.rollout(
        single["prompt_ids"], single["prompt_mask"],
        single["step_ids"], single["step_mask"])
    assert torch.allclose(h_single[0], h_seq[0], atol=1e-5)
    assert hasattr(jepa, "target_state")
    assert all(not p.requires_grad for p in jepa.target_state.parameters())
    assert sum(p.numel() for p in jepa.parameters() if p.requires_grad) < \
        sum(p.numel() for p in jepa.parameters())
    gold_a = jepa.target_latents(batch["step_values"])
    assert gold_a.shape == (3, 2, cfg["dim"])
    assert batch["step_values"].shape == (3, 2)
    assert int(batch["step_values"][0, 0]) == 69
    assert int(batch["step_values"][2, 0]) == 0  # date step value dummy
    changed = batch["step_values"].clone()
    changed[0, 0] = (int(changed[0, 0]) + 1) % r16.VALUE_VOCAB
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

    teacher_cfg = dict(cfg, jepa_target="teacher")
    teacher_model = r16.build_model("rolejepa_final", teacher_cfg)
    assert hasattr(teacher_model, "jepa_predictor")
    assert not hasattr(teacher_model, "target_state")

    ce_final = r16.build_model("rolece_final", cfg)
    assert not hasattr(ce_final, "target_state")
    assert sum(p.numel() for p in ce_final.parameters()) == \
        sum(p.numel() for p in ce_final.parameters() if p.requires_grad)

    lm = r16.build_model("tokenlm", cfg)
    assert not hasattr(lm, "head")
    sep_ids = r16.stream_sep_ids(tokenizer)
    lm_batch = r16.collate_tokenlm(examples, sep_ids)
    lm_logits = lm(lm_batch["ids"])
    assert lm_logits.shape == (
        3, lm_batch["ids"].shape[1], r16.VOCAB_SIZE)
    assert torch.isfinite(lm_logits).all()
    single_lm = r16.collate_tokenlm(examples[:1], sep_ids)
    lm_single = lm(single_lm["ids"])
    prefix = r16.tokenlm_prefix(examples[0], sep_ids)
    assert torch.allclose(
        lm_single[0, len(prefix) - 1],
        lm_logits[0, len(prefix) - 1], atol=1e-5)


def test_loss_parts_final_dense_jepa_tokenlm(tokenizer):
    examples = _tiny_examples(tokenizer)
    cfg = _tiny_config()
    batch = r16.collate_executor(examples)
    device = torch.device("cpu")

    jepa = r16.build_model("rolejepa_final", cfg)
    loss, parts = r16.compute_loss(
        jepa, batch, device, use_latent=True, dense_ce=False)
    assert torch.isfinite(loss)
    assert set(parts) == {"ce", "jepa", "sigreg"}
    assert all(torch.isfinite(torch.tensor(v)) for v in parts.values())

    ce_final = r16.build_model("rolece_final", cfg)
    loss, parts = r16.compute_loss(
        ce_final, batch, device, use_latent=False, dense_ce=False)
    assert torch.isfinite(loss)
    assert set(parts) == {"ce"}

    dense = r16.build_model("rolece_dense", cfg)
    loss, parts = r16.compute_loss(
        dense, batch, device, use_latent=False, dense_ce=True)
    assert torch.isfinite(loss)
    assert set(parts) == {"ce"}

    lm = r16.build_model("tokenlm", cfg)
    lm_batch = r16.collate_tokenlm(examples, r16.stream_sep_ids(tokenizer))
    loss, parts = r16.compute_tokenlm_loss(lm, lm_batch, device)
    assert torch.isfinite(loss)
    assert set(parts) == {"ce"}

    # Teacher-target JEPA consumes per-step teacher latents (detached).
    teacher_examples = []
    for index, ex in enumerate(examples):
        item = dict(ex)
        steps = len(ex["step_masked_ids"])
        item["teacher_latent"] = torch.full(
            (steps, cfg["dim"]), float(index + 1) * 0.1)
        teacher_examples.append(item)
    teacher_batch = r16.collate_executor(teacher_examples)
    assert teacher_batch["teacher_latents"].shape == (
        3, 2, cfg["dim"])
    teacher_cfg = dict(cfg, jepa_target="teacher")
    teacher = r16.build_model("rolejepa_final", teacher_cfg)
    loss, parts = r16.compute_loss(
        teacher, teacher_batch, device, use_latent=True, dense_ce=False)
    assert torch.isfinite(loss)
    assert set(parts) == {"ce", "jepa", "sigreg"}
    with pytest.raises(RuntimeError):
        r16.compute_loss(
            teacher, batch, device, use_latent=True, dense_ce=False)


def test_train_path_never_reads_holdout_and_diagnostic_cpu(
        tmp_path, tokenizer):
    data_dir = _write_tokenizer_dir(tmp_path)
    rows_by_family, input_shas = r16.load_source_rows(
        data_dir, expected_source_shas=r16.SOURCE_SHAS_EXPECTED)
    assert len(rows_by_family["arith"]) == 6000
    assert len(rows_by_family["date"]) == 6000
    assert input_shas["generator_script"] == r16.GENERATOR_SCRIPT_SHA256
    assert input_shas["generated_source_arith"] == (
        r16.GENERATED_SOURCE_SHA256["arith"])
    assert input_shas["generated_source_date"] == (
        r16.GENERATED_SOURCE_SHA256["date"])
    assert input_shas["tokenizer"] == r16.TOKENIZER_SHA256
    split = r16.split_rows(rows_by_family, tokenizer, seed=r16.SPLIT_SEED)
    for family in r16.FAMILIES:
        assert len(split["train"][family]) == 4200
        assert len(split["dev"][family]) == 900
        assert len(split["eval"][family]) == 900
    assert not (data_dir / "skills_v24").exists()

    out_path = tmp_path / "diagnostic.json"
    rc = r16.main([
        "--model", "rolejepa_final", "--seed", "0", "--steps", "1",
        "--batch", "2", "--dim", "16", "--heads", "2", "--layers", "1",
        "--ff", "32", "--hidden", "32", "--dec-hidden", "16",
        "--max-seq", "64", "--max-answer-tokens", "8",
        "--data-dir", str(data_dir), "--device", "cpu",
        "--diagnostic", "--jepa-target", "state",
        "--diagnostic-limit", "4",
        "--log-every", "1", "--out", str(out_path),
    ])
    assert rc == 0
    report = json.loads(out_path.read_text(encoding="utf-8"))
    assert report["diagnostic"] is True
    assert report["frozen_eval"] is False
    assert report["eval_split"] == "dev"
    assert "eval_sha256" not in report
    assert report["split_counts"] == {
        "arith_train": 4200, "arith_dev": 900, "arith_eval": 900,
        "date_train": 4200, "date_dev": 900, "date_eval": 900,
    }
    assert set(report["last_loss_parts"]) == {"ce", "jepa", "sigreg"}
    assert set(report["families"]) == set(r16.FAMILIES)
    assert report["families"]["arith"]["total"] == 4
    assert report["families"]["date"]["total"] == 4
    assert report["collapse"] is not None
    assert "readout" not in report["param_breakdown"]["trainable"]
    assert "target_state_frozen" in report["param_breakdown"]["frozen"]
    assert len(report["train_log"]) == 1
    assert not (data_dir / "skills_v24").exists()


def test_aggregate_rejects_altered_config_sha_and_ceiling(tmp_path):
    artifacts = tmp_path / "artifacts"
    artifacts.mkdir()
    for model in r16.MODELS:
        for seed in r16.SEEDS:
            path = artifacts / f"run_{model}_s{seed}.json"
            path.write_bytes(
                (json.dumps(_fake_run(model, seed)) + "\n").encode("utf-8"))
    runs, problems = r16agg.load_runs(artifacts)
    assert problems == []
    summary = {"models": r16agg.summarize_runs(runs)}
    gates, outcome, details = r16agg.compute_gates(summary)
    assert gates["G1"] is True
    assert gates["G2"] is False  # .70 - .70 = 0
    assert outcome == "NO-GO"
    assert details["ceiling_rule"]["triggered"] is False

    summary = {"models": r16agg.summarize_runs(runs)}
    for model in ("rolejepa_final", "rolece_dense"):
        for family in r16.FAMILIES:
            summary["models"][model]["families"][family]["exact"]["mean"] = 0.80
            summary["models"][model]["families"][family][
                "extraction_rate"]["mean"] = 1.0
    summary["models"]["rolejepa_final"]["combined"]["exact"]["mean"] = 0.80
    summary["models"]["rolejepa_final"]["combined"]["extraction_rate"][
        "mean"] = 1.0
    for model in ("rolece_final", "tokenlm"):
        for family in r16.FAMILIES:
            summary["models"][model]["families"][family]["exact"]["mean"] = 0.50
        summary["models"][model]["combined"]["exact"]["mean"] = 0.50
    summary["models"]["rolejepa_final"]["collapse_mean"] = {
        "effective_rank": 12.0, "energy_fraction": 0.5, "mean_cosine": 0.1}
    gates, outcome, details = r16agg.compute_gates(summary)
    assert gates == {"G1": True, "G2": True, "G3": True, "G4": True}
    assert outcome == "PASS"
    # Combined G2 rule: combined gap >= .10 and each family >= -.02.
    summary["models"]["rolejepa_final"]["families"]["arith"][
        "exact"]["mean"] = 0.70
    summary["models"]["rolejepa_final"]["families"]["date"][
        "exact"]["mean"] = 0.60
    summary["models"]["rolece_final"]["families"]["arith"][
        "exact"]["mean"] = 0.50
    summary["models"]["rolece_final"]["families"]["date"][
        "exact"]["mean"] = 0.55
    summary["models"]["rolejepa_final"]["combined"]["exact"]["mean"] = 0.65
    summary["models"]["rolece_final"]["combined"]["exact"]["mean"] = 0.525
    for family in r16.FAMILIES:
        summary["models"]["rolejepa_final"]["families"][family][
            "extraction_rate"]["mean"] = 1.0
    gates, outcome, details = r16agg.compute_gates(summary)
    assert details["G2"]["each_family_rule"] is False
    assert details["G2"]["combined_rule"] is True
    assert gates["G2"] is True
    assert outcome == "PASS"
    summary["models"]["rolece_final"]["families"]["arith"]["exact"][
        "mean"] = 0.90
    summary["models"]["rolece_final"]["combined"]["exact"]["mean"] = 0.70
    gates, outcome, details = r16agg.compute_gates(summary)
    assert gates["G2"] is False
    assert outcome == "NO-GO"
    assert details["ceiling_rule"]["triggered"] is True

    path = artifacts / "run_rolejepa_final_s0.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    good = json.dumps(data)
    data["steps"] = 500
    path.write_text(json.dumps(data), encoding="utf-8")
    _, problems = r16agg.load_runs(artifacts)
    assert any("config steps" in problem for problem in problems)
    path.write_text(good, encoding="utf-8")

    data = json.loads(good)
    data["eval_sha256"] = "3" * 64
    path.write_text(json.dumps(data), encoding="utf-8")
    _, problems = r16agg.load_runs(artifacts)
    assert any("eval sha mismatch" in problem for problem in problems)
    path.write_text(good, encoding="utf-8")

    data = json.loads(good)
    data["input_shas"] = dict(data["input_shas"])
    data["input_shas"]["generated_source_arith"] = "4" * 64
    path.write_text(json.dumps(data), encoding="utf-8")
    _, problems = r16agg.load_runs(artifacts)
    assert any(
        "input sha generated_source_arith" in problem
        for problem in problems)
    data = json.loads(good)
    data["diagnostic"] = True
    path.write_text(json.dumps(data), encoding="utf-8")
    _, problems = r16agg.load_runs(artifacts)
    assert any("non-final" in problem for problem in problems)
    path.write_text(good, encoding="utf-8")

    data = json.loads(good)
    data["split_version"] = "wrong"
    path.write_text(json.dumps(data), encoding="utf-8")
    _, problems = r16agg.load_runs(artifacts)
    assert any("split_version" in problem for problem in problems)
    path.write_text(good, encoding="utf-8")

    data = json.loads(good)
    data["teacher_latents_sha256"] = "b" * 64
    path.write_text(json.dumps(data), encoding="utf-8")
    _, problems = r16agg.load_runs(artifacts)
    assert any(
        "teacher latents sha mismatch" in problem for problem in problems)
    path.write_text(good, encoding="utf-8")

    path.unlink()
    _, problems = r16agg.load_runs(artifacts)
    assert any("missing" in problem for problem in problems)
