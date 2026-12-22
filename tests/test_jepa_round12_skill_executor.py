"""Unit checks for JEPA Round12 real-token skill-trace executor (CPU, tiny)."""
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

import jepa_round12_skill_executor as r12  # noqa: E402
import jepa_round12_aggregate as r12agg  # noqa: E402

DATA = ROOT / "data"
MANIFEST = ROOT / "research" / "jepa_round12_eval_manifest.json"


@pytest.fixture(scope="module")
def tokenizer():
    return r12.load_tokenizer(DATA)


def _arith_row(answer: str, final: str, template: str = "h1") -> dict:
    return {
        "id": "test-arith",
        "skill": "arith",
        "prompt": ("A field has 22 rows of 8 plants; 15 are harvested. "
                   "How many remain? End with 'Answer: <integer>'."),
        "answer": answer,
        "final": final,
        "template": template,
        "check": {"kind": "integer", "value": int(final)},
        "split": "holdout",
    }


def _date_row(answer: str, final: str) -> dict:
    return {
        "id": "test-date",
        "skill": "date",
        "prompt": ("What date is 113 days later than 2029-09-07? "
                   "End with 'Answer: YYYY-MM-DD'."),
        "answer": answer,
        "final": final,
        "template": "h1",
        "check": {"kind": "iso_date", "value": final},
        "split": "holdout",
    }


def _tiny_examples(tokenizer):
    rows = [
        _arith_row("23 x 3 = 69; 69 - 9 = 60. Answer: 60", "60"),
        _arith_row("8 x 7 = 56; 10 + 56 = 66. Answer: 66", "66", "a3"),
        _date_row("Start 2029-09-07; add 113 days = 2029-12-29. "
                  "Answer: 2029-12-29", "2029-12-29"),
    ]
    return r12.prepare_rows(rows, tokenizer)


def _tiny_config() -> dict:
    return {
        "dim": 16, "heads": 2, "layers": 1, "ff": 32, "hidden": 32,
        "dec_hidden": 16, "max_seq": 64,
    }


def _fake_run(model: str, seed: int) -> dict:
    by_template = {"h1": {"exact": 70, "total": 100, "exact_rate": 0.70,
                          "extracted": 100, "extraction_rate": 1.0,
                          "by_template": {}}}
    families = {}
    for family in r12.FAMILIES:
        families[family] = {
            "exact": 70, "total": 100, "exact_rate": 0.70,
            "extracted": 100, "extraction_rate": 1.0,
            "by_template": {"h1": {"exact": 70, "total": 100,
                                   "exact_rate": 0.70, "extracted": 100,
                                   "extraction_rate": 1.0}},
            "rows": [{} for _ in range(100)],
        }
    return {
        "model": model,
        "seed": seed,
        **r12agg.EXPECTED_CONFIG,
        "diagnostic": False,
        "frozen_eval": True,
        "eval_sha256": r12agg.EXPECTED_EVAL_SHA,
        "eval_manifest": r12agg.EXPECTED_MANIFEST_REL,
        "eval_manifest_sha256": "0" * 64,
        "input_shas": dict(r12agg.EXPECTED_INPUT_SHAS),
        "tokenizer_sha256": r12agg.EXPECTED_INPUT_SHAS["tokenizer"],
        "params": 100,
        "trainable": 100,
        "device": "cpu",
        "seconds": 1.0,
        "last_loss_parts": {"ce": 1.0},
        "families": families,
        "collapse": (
            None if model == "tokenlm" else
            {"effective_rank": 12.0, "energy_fraction": 0.5,
             "mean_cosine": 0.1}),
    }


def test_frozen_eval_manifest_and_split_audit(tmp_path):
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    assert manifest["eval_sha256"] == r12agg.EXPECTED_EVAL_SHA
    data, problems = r12agg.verify_manifest(MANIFEST)
    assert data is not None and problems == []
    recomputed = r12.build_eval_manifest(DATA)
    assert recomputed["eval_sha256"] == manifest["eval_sha256"]
    assert recomputed["input_shas"] == manifest["input_shas"]
    assert recomputed["counts"] == manifest["counts"]
    assert recomputed["templates"] == manifest["templates"]
    assert recomputed["split_audit"]["normalized_prompt_overlap"] == 0
    for key, want in r12agg.EXPECTED_INPUT_SHAS.items():
        assert recomputed["input_shas"][key] == want

    with pytest.raises(ValueError):
        r12.verify_file_sha(MANIFEST, "0" * 64)

    tampered = tmp_path / "manifest.json"
    bad = dict(manifest)
    bad["eval_sha256"] = "1" * 64
    tampered.write_text(json.dumps(bad), encoding="utf-8")
    _, problems = r12agg.verify_manifest(tampered)
    assert any("eval sha" in problem for problem in problems)
    bad = dict(manifest)
    bad["input_shas"] = dict(manifest["input_shas"])
    bad["input_shas"]["arith_train"] = "2" * 64
    tampered.write_text(json.dumps(bad), encoding="utf-8")
    _, problems = r12agg.verify_manifest(tampered)
    assert any("input sha arith_train" in problem for problem in problems)


def test_parse_trace_masking_and_no_gold_leakage(tokenizer):
    examples = _tiny_examples(tokenizer)
    first, add_template, date_ex = examples
    assert first["masked_steps"] == [
        "23 x 3 = <mask>", "<mask> - 9 = <mask>"]
    assert first["gold_steps"] == ["23 x 3 = 69", "69 - 9 = 60"]
    assert first["step_masked_ids"][0].count(r12.MASK_ID) == 1
    assert first["step_masked_ids"][1].count(r12.MASK_ID) == 2
    for result in first["step_results"]:
        assert result not in " ".join(first["masked_steps"])
    assert first["step_result_ids"][-1] == first["final_ids"]
    assert first["final_ids"][-1] == r12.EOS_ID

    assert add_template["masked_steps"] == [
        "8 x 7 = <mask>", "10 + <mask> = <mask>"]
    odd = r12.parse_trace(
        _arith_row("5 x 6 = 30; 30 + 30 = 60. Answer: 60", "60"),
        tokenizer)
    assert odd["masked_steps"] == [
        "5 x 6 = <mask>", "<mask> + <mask> = <mask>"]
    single = r12.parse_trace(
        _arith_row("22 - 3 = 19. Answer: 19", "19"), tokenizer)
    assert single["masked_steps"] == ["22 - 3 = <mask>"]
    assert len(single["step_masked_ids"]) == 1

    assert date_ex["masked_steps"] == [
        "Start 2029-09-07; add 113 days = <mask>"]
    assert date_ex["gold_steps"] == [
        "Start 2029-09-07; add 113 days = 2029-12-29"]
    assert len(date_ex["step_masked_ids"]) == 1
    assert date_ex["step_result_ids"][-1] == date_ex["final_ids"]


def test_shapes_padding_causality_and_target_encoder(tokenizer):
    examples = _tiny_examples(tokenizer)
    cfg = _tiny_config()
    torch.manual_seed(0)
    jepa = r12.build_model("rolejepa_final", cfg)
    batch = r12.collate_executor(examples)
    h_seq = jepa.rollout(batch["prompt_ids"], batch["prompt_mask"],
                         batch["step_ids"], batch["step_mask"])
    assert h_seq.shape == (3, 2, cfg["dim"])
    assert torch.isfinite(h_seq).all()
    rows = torch.arange(3)
    last = batch["lengths"] - 1
    h_final = h_seq[rows, last]
    logits = jepa.decode_logits(
        h_final, batch["result_ids"][rows, last])
    assert logits.shape == (3, batch["result_ids"].shape[2], r12.VOCAB_SIZE)
    assert torch.isfinite(logits).all()

    # Batch/padding independence: single-example outputs match batch outputs.
    single = r12.collate_executor(examples[:1])
    h_single = jepa.rollout(
        single["prompt_ids"], single["prompt_mask"],
        single["step_ids"], single["step_mask"])
    assert torch.allclose(h_single[0], h_seq[0], atol=1e-5)
    # Date example has one valid step; its state must not depend on the
    # padded second step or other batch items.
    date_single = r12.collate_executor(examples[2:])
    h_date = jepa.rollout(
        date_single["prompt_ids"], date_single["prompt_mask"],
        date_single["step_ids"], date_single["step_mask"])
    assert torch.allclose(h_date[0, 0], h_seq[2, 0], atol=1e-5)

    # Masked inputs are the only online inputs: changing gold target tokens
    # cannot change rollout/logits; target encoder is frozen and detached.
    assert hasattr(jepa, "target_encoder")
    assert all(not p.requires_grad for p in jepa.target_encoder.parameters())
    assert sum(p.numel() for p in jepa.parameters() if p.requires_grad) < \
        sum(p.numel() for p in jepa.parameters())
    gold_a = jepa.target_latents(
        batch["gold_ids"], batch["gold_mask"])
    changed = batch["gold_ids"].clone()
    changed[changed != 0] = torch.randint(
        3, 500, (int((changed != 0).sum()),), dtype=torch.long)
    gold_b = jepa.target_latents(changed, batch["gold_mask"])
    assert gold_a.shape == (3, 2, cfg["dim"])
    assert not torch.allclose(gold_a[0, 0], gold_b[0, 0])

    ce_final = r12.build_model("rolece_final", cfg)
    assert not hasattr(ce_final, "target_encoder")
    assert sum(p.numel() for p in ce_final.parameters()) == \
        sum(p.numel() for p in ce_final.parameters() if p.requires_grad)

    lm = r12.build_model("tokenlm", cfg)
    sep_ids = r12.stream_sep_ids(tokenizer)
    lm_batch = r12.collate_tokenlm(examples, sep_ids)
    lm_logits = lm(lm_batch["ids"])
    assert lm_logits.shape == (
        3, lm_batch["ids"].shape[1], r12.VOCAB_SIZE)
    assert torch.isfinite(lm_logits).all()
    single_lm = r12.collate_tokenlm(examples[:1], sep_ids)
    lm_single = lm(single_lm["ids"])
    prefix_single = r12.tokenlm_prefix(examples[0], sep_ids)
    prefix_batch = r12.tokenlm_prefix(examples[0], sep_ids)
    assert len(prefix_single) == len(prefix_batch)
    assert torch.allclose(
        lm_single[0, len(prefix_single) - 1],
        lm_logits[0, len(prefix_single) - 1], atol=1e-5)


def test_loss_parts_final_dense_jepa_tokenlm(tokenizer):
    examples = _tiny_examples(tokenizer)
    cfg = _tiny_config()
    batch = r12.collate_executor(examples)
    device = torch.device("cpu")

    jepa = r12.build_model("rolejepa_final", cfg)
    loss, parts = r12.compute_loss(
        jepa, batch, device, use_latent=True, dense_ce=False)
    assert torch.isfinite(loss)
    assert set(parts) == {"ce", "jepa", "sigreg"}
    assert all(torch.isfinite(torch.tensor(v)) for v in parts.values())

    ce_final = r12.build_model("rolece_final", cfg)
    loss, parts = r12.compute_loss(
        ce_final, batch, device, use_latent=False, dense_ce=False)
    assert torch.isfinite(loss)
    assert set(parts) == {"ce"}

    dense = r12.build_model("rolece_dense", cfg)
    loss, parts = r12.compute_loss(
        dense, batch, device, use_latent=False, dense_ce=True)
    assert torch.isfinite(loss)
    assert set(parts) == {"ce"}

    lm = r12.build_model("tokenlm", cfg)
    lm_batch = r12.collate_tokenlm(examples, r12.stream_sep_ids(tokenizer))
    loss, parts = r12.compute_tokenlm_loss(lm, lm_batch, device)
    assert torch.isfinite(loss)
    assert set(parts) == {"ce"}


def test_train_path_never_reads_holdout_and_diagnostic_cpu(
        tmp_path, tokenizer):
    data_dir = tmp_path / "data"
    skills = data_dir / "skills_v24"
    skills.mkdir(parents=True)
    shutil.copyfile(DATA / "chat_en_bpe8k.json", data_dir / "chat_en_bpe8k.json")
    train_rows = {
        "arith_train": [_arith_row(
            "23 x 3 = 69; 69 - 9 = 60. Answer: 60", "60")],
        "date_train": [_date_row(
            "Start 2029-09-07; add 113 days = 2029-12-29. "
            "Answer: 2029-12-29", "2029-12-29")],
    }
    manifest = {}
    for key, rows in train_rows.items():
        path = skills / f"{key}.jsonl"
        text = "".join(json.dumps(row) + "\n" for row in rows)
        path.write_bytes(text.encode("utf-8"))
        manifest[key] = {
            "path": f"data/skills_v24/{key}.jsonl",
            "rows": len(rows),
            "sha256": r12.sha256_bytes(path.read_bytes()),
        }
    for key in ("arith_holdout", "date_holdout"):
        manifest[key] = {
            "path": f"data/skills_v24/{key}.jsonl",
            "rows": 100,
            "sha256": "f" * 64,
        }
    (skills / "manifest.json").write_bytes(
        (json.dumps(manifest) + "\n").encode("utf-8"))

    # Holdout files do not exist: train loading must succeed without them.
    assert not (skills / "arith_holdout.jsonl").exists()
    examples, input_shas = r12.load_train_rows(data_dir, tokenizer)
    assert len(examples) == 2
    assert input_shas["arith_train"] == manifest["arith_train"]["sha256"]
    assert input_shas["date_train"] == manifest["date_train"]["sha256"]

    out_path = tmp_path / "diagnostic.json"
    rc = r12.main([
        "--model", "rolejepa_final", "--seed", "0", "--steps", "1",
        "--batch", "2", "--dim", "16", "--heads", "2", "--layers", "1",
        "--ff", "32", "--hidden", "32", "--dec-hidden", "16",
        "--max-seq", "64", "--max-answer-tokens", "4",
        "--data-dir", str(data_dir), "--device", "cpu",
        "--diagnostic", "--out", str(out_path),
    ])
    assert rc == 0
    report = json.loads(out_path.read_text(encoding="utf-8"))
    assert report["diagnostic"] is True
    assert report["frozen_eval"] is False
    assert "eval_sha256" not in report
    assert set(report["last_loss_parts"]) == {"ce", "jepa", "sigreg"}
    assert set(report["families"]) == set(r12.FAMILIES)
    assert report["families"]["arith"]["total"] == 1
    assert report["families"]["date"]["total"] == 1
    assert report["collapse"] is not None
    assert not (skills / "arith_holdout.jsonl").exists()
    assert not (skills / "date_holdout.jsonl").exists()


def test_aggregate_rejects_altered_config_sha_and_ceiling(tmp_path):
    artifacts = tmp_path / "artifacts"
    artifacts.mkdir()
    for model in r12.MODELS:
        for seed in r12.SEEDS:
            path = artifacts / f"run_{model}_s{seed}.json"
            path.write_bytes(
                (json.dumps(_fake_run(model, seed)) + "\n").encode("utf-8"))
    runs, problems = r12agg.load_runs(artifacts)
    assert problems == []
    summary = {"models": r12agg.summarize_runs(runs)}
    gates, outcome, details = r12agg.compute_gates(summary)
    assert gates["G1"] is True
    assert gates["G2"] is False  # .70 - .70 = 0
    assert outcome == "NO-GO"
    assert details["ceiling_rule"]["triggered"] is False

    # Synthetic PASS then ceiling rule -> NO-GO / G2 false.
    summary = {"models": r12agg.summarize_runs(runs)}
    for model in ("rolejepa_final", "rolece_dense"):
        for family in r12.FAMILIES:
            summary["models"][model]["families"][family]["exact"]["mean"] = 0.80
            summary["models"][model]["families"][family][
                "extraction_rate"]["mean"] = 1.0
    summary["models"]["rolejepa_final"]["combined"]["exact"]["mean"] = 0.80
    summary["models"]["rolejepa_final"]["combined"]["extraction_rate"][
        "mean"] = 1.0
    for model in ("rolece_final", "tokenlm"):
        for family in r12.FAMILIES:
            summary["models"][model]["families"][family]["exact"]["mean"] = 0.50
        summary["models"][model]["combined"]["exact"]["mean"] = 0.50
    summary["models"]["rolejepa_final"]["collapse_mean"] = {
        "effective_rank": 12.0, "energy_fraction": 0.5, "mean_cosine": 0.1}
    gates, outcome, details = r12agg.compute_gates(summary)
    assert gates == {"G1": True, "G2": True, "G3": True, "G4": True}
    assert outcome == "PASS"
    summary["models"]["rolece_final"]["families"]["arith"]["exact"][
        "mean"] = 0.90
    summary["models"]["rolece_final"]["combined"]["exact"]["mean"] = 0.70
    gates, outcome, details = r12agg.compute_gates(summary)
    assert gates["G2"] is False
    assert outcome == "NO-GO"
    assert details["ceiling_rule"]["triggered"] is True

    # Altered run config is rejected.
    path = artifacts / "run_rolejepa_final_s0.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    good = json.dumps(data)
    data["steps"] = 500
    path.write_text(json.dumps(data), encoding="utf-8")
    _, problems = r12agg.load_runs(artifacts)
    assert any("config steps" in problem for problem in problems)
    path.write_text(good, encoding="utf-8")

    # Altered eval SHA is rejected.
    data = json.loads(good)
    data["eval_sha256"] = "3" * 64
    path.write_text(json.dumps(data), encoding="utf-8")
    _, problems = r12agg.load_runs(artifacts)
    assert any("eval sha mismatch" in problem for problem in problems)
    path.write_text(good, encoding="utf-8")

    # Altered input SHA and diagnostic flag are rejected.
    data = json.loads(good)
    data["input_shas"] = dict(data["input_shas"])
    data["input_shas"]["date_train"] = "4" * 64
    path.write_text(json.dumps(data), encoding="utf-8")
    _, problems = r12agg.load_runs(artifacts)
    assert any("input sha date_train" in problem for problem in problems)
    data = json.loads(good)
    data["diagnostic"] = True
    path.write_text(json.dumps(data), encoding="utf-8")
    _, problems = r12agg.load_runs(artifacts)
    assert any("non-final" in problem for problem in problems)
    path.write_text(good, encoding="utf-8")

    # Missing run file is rejected.
    path.unlink()
    _, problems = r12agg.load_runs(artifacts)
    assert any("missing" in problem for problem in problems)
