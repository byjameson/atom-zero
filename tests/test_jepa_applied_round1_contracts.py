"""CPU-only contract tests for Applied Round1 skill fallback (fast)."""
from __future__ import annotations

import copy
import hashlib
import json
import shutil
import sys
from pathlib import Path

import pytest
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))
sys.path.insert(0, str(ROOT / "src"))

import jepa_applied_round1_skill_fallback as r1  # noqa: E402
import jepa_applied_round1_aggregate as agg  # noqa: E402
import jepa_applied_round1_product_eval as prod  # noqa: E402

DATA = ROOT / "data"
MANIFEST = ROOT / "research" / "jepa_applied_round1_eval_manifest.json"


@pytest.fixture(scope="module")
def tokenizer():
    return r1.load_tokenizer(DATA)


def _write_allowed_data_dir(tmp_path) -> Path:
    """Copy only the four allowed source files (no holdout/mix files)."""
    data_dir = tmp_path / "data"
    skills = data_dir / "skills_v24"
    skills.mkdir(parents=True)
    for name in ("arith_train.jsonl", "date_train.jsonl", "manifest.json"):
        shutil.copyfile(DATA / "skills_v24" / name, skills / name)
    shutil.copyfile(DATA / "chat_en_bpe8k.json",
                    data_dir / "chat_en_bpe8k.json")
    return data_dir


def _tiny_rows() -> list[dict]:
    return [
        {
            "id": "test-arith-a7",
            "skill": "arith",
            "prompt": (
                "A field has 22 rows of 8 plants; 15 are harvested. "
                "How many remain? End with 'Answer: <integer>'."),
            "answer": "22 x 8 = 176; 176 - 15 = 161. Answer: 161",
            "final": "161",
            "template": "a7",
            "split": "train",
        },
        {
            "id": "test-arith-a3",
            "skill": "arith",
            "prompt": (
                "A tank starts with 10 litres and receives 8 cans of 7 "
                "litres. How many litres now? End with "
                "'Answer: <integer>'."),
            "answer": "8 x 7 = 56; 10 + 56 = 66. Answer: 66",
            "final": "66",
            "template": "a3",
            "split": "train",
        },
        {
            "id": "test-date-d2",
            "skill": "date",
            "prompt": (
                "What date is 102 days before 2026-03-08? End with "
                "'Answer: YYYY-MM-DD'."),
            "answer": (
                "Start 2026-03-08; subtract 102 days = 2025-11-26. "
                "Answer: 2025-11-26"),
            "final": "2025-11-26",
            "template": "d2",
            "split": "train",
        },
    ]


def _tiny_examples(tokenizer):
    return r1.prepare_rows(_tiny_rows(), tokenizer)


def _tiny_config() -> dict:
    return {
        "dim": 16, "heads": 2, "layers": 1, "ff": 32, "hidden": 32,
        "dec_hidden": 16, "max_seq": 64, "tie_embeddings": True,
        "jepa_target": "teacher",
    }


def _fake_bucket(family: str, exact_count: int,
                 extraction_count: int = 360) -> dict:
    templates = agg.EVAL_TEMPLATE_COUNTS[family]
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
        bucket["exact_rate"] = round(
            bucket["exact"] / bucket["total"], 4)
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
            "rolejepa_final": {"arith": 288, "date": 288},
            "rolece_final": {"arith": 180, "date": 180},
            "tokenlm": {"arith": 108, "date": 108},
        }[model]
    return {
        "round": 1,
        "model": model,
        "seed": seed,
        **agg.EXPECTED_CONFIG,
        "diagnostic": False,
        "frozen_eval": True,
        "eval_split": "eval",
        "split_version": r1.SPLIT_VERSION,
        "split_seed": r1.SPLIT_SEED,
        "eval_sha256": agg.EXPECTED_EVAL_SHA,
        "eval_manifest": agg.EXPECTED_MANIFEST_REL,
        "eval_manifest_sha256": agg.EXPECTED_MANIFEST_SHA,
        "input_shas": dict(agg.EXPECTED_INPUT_SHAS),
        "tokenizer_sha256": agg.EXPECTED_INPUT_SHAS["tokenizer"],
        "params": agg.EXPECTED_PARAMS[model],
        "trainable": agg.EXPECTED_PARAMS[model],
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
        for seed in r1.SEEDS:
            (path / f"run_{model}_s{seed}.json").write_bytes(
                (json.dumps(_fake_run(model, seed)) + "\n").encode("utf-8"))


def test_source_sha_verification_and_no_holdout_access(tmp_path, tokenizer):
    for key, rel in (
            ("arith_train", "skills_v24/arith_train.jsonl"),
            ("date_train", "skills_v24/date_train.jsonl"),
            ("skills_manifest", "skills_v24/manifest.json"),
            ("tokenizer", "chat_en_bpe8k.json")):
        raw = (DATA / rel).read_bytes()
        assert r1.sha256_bytes(raw) == r1.SOURCE_SHAS[key]
        r1.verify_file_sha(DATA / rel, r1.SOURCE_SHAS[key])
        with pytest.raises(ValueError):
            r1.verify_file_sha(DATA / rel, "0" * 64)

    rows_by_family, shas = r1.load_source_rows(
        DATA, expected_source_shas=r1.SOURCE_SHAS_EXPECTED)
    assert len(rows_by_family["arith"]) == 2400
    assert len(rows_by_family["date"]) == 2400
    assert shas == r1.SOURCE_SHAS_EXPECTED
    assert set(shas) == set(r1.SOURCE_SHAS_EXPECTED)
    for family in r1.FAMILIES:
        for row in rows_by_family[family]:
            assert set(row) == {
                "id", "skill", "prompt", "answer", "final", "template",
                "split"}
            assert row["skill"] == family
            assert "check" not in row
        assert len({row["id"] for row in rows_by_family[family]}) == 2400

    # Loading and splitting works with only the four allowed files present.
    data_dir = _write_allowed_data_dir(tmp_path)
    assert not list(data_dir.rglob("*holdout*"))
    assert not list(data_dir.rglob("*mix*"))
    tmp_rows, tmp_shas = r1.load_source_rows(
        data_dir, expected_source_shas=r1.SOURCE_SHAS_EXPECTED)
    assert tmp_shas == r1.SOURCE_SHAS_EXPECTED
    split = r1.split_rows(tmp_rows)
    for family in r1.FAMILIES:
        assert len(split["train"][family]) == 1680
        assert len(split["dev"][family]) == 360
        assert len(split["eval"][family]) == 360
    assert r1.load_tokenizer(data_dir).get_vocab_size() == r1.VOCAB_SIZE

    # Tampered data/manifest/tokenizer abort loudly.
    bad_dir = tmp_path / "bad_data"
    shutil.copytree(data_dir, bad_dir)
    arith_path = bad_dir / "skills_v24" / "arith_train.jsonl"
    arith_path.write_bytes(arith_path.read_bytes() + b"\n")
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        r1.load_source_rows(
            bad_dir, expected_source_shas=r1.SOURCE_SHAS_EXPECTED)

    bad_dir2 = tmp_path / "bad_manifest"
    shutil.copytree(data_dir, bad_dir2)
    manifest_path = bad_dir2 / "skills_v24" / "manifest.json"
    manifest_path.write_bytes(manifest_path.read_bytes() + b" ")
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        r1.load_source_rows(
            bad_dir2, expected_source_shas=r1.SOURCE_SHAS_EXPECTED)

    bad_dir3 = tmp_path / "bad_tok"
    shutil.copytree(data_dir, bad_dir3)
    tok_path = bad_dir3 / "chat_en_bpe8k.json"
    tok_path.write_bytes(tok_path.read_bytes() + b" ")
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        r1.load_tokenizer(bad_dir3)


def test_deterministic_split_counts_disjointness(tokenizer):
    rows_by_family, _ = r1.load_source_rows(
        DATA, expected_source_shas=r1.SOURCE_SHAS_EXPECTED)
    split_a = r1.split_rows(rows_by_family, seed=r1.SPLIT_SEED)
    split_b = r1.split_rows(rows_by_family, seed=r1.SPLIT_SEED)
    for split in r1.SPLITS:
        for family in r1.FAMILIES:
            assert [row["id"] for row in split_a[split][family]] == [
                row["id"] for row in split_b[split][family]]
            want = 1680 if split == "train" else 360
            assert len(split_a[split][family]) == want
    assert sum(len(split_a[split][family])
               for split in r1.SPLITS for family in r1.FAMILIES) == 4800
    audit = r1.split_audit(split_a, rows_by_family, tokenizer)
    assert audit["normalized_prompt_overlap"] == 0
    assert audit["id_overlap"] == 0
    assert audit["jaccard"] == 0.0
    assert all(audit["strata_coverage_matched"].values())
    assert all(audit["expected_template_counts_matched"].values())
    assert len(audit["expected_template_counts_matched"]) == 12
    for (family, template), values in r1.EXPECTED_TEMPLATE_COUNTS.items():
        got = (
            audit["templates"][f"{family}_train"][template],
            audit["templates"][f"{family}_dev"][template],
            audit["templates"][f"{family}_eval"][template],
        )
        assert got == values
    seen_prompts = set()
    seen_ids = set()
    for split in r1.SPLITS:
        for family in r1.FAMILIES:
            for row in split_a[split][family]:
                key = r1.normalize_prompt(row["prompt"])
                assert key not in seen_prompts
                assert row["id"] not in seen_ids
                seen_prompts.add(key)
                seen_ids.add(row["id"])
    assert len(seen_ids) == 4800
    eval_by_family = r1.eval_examples_from_raw(split_a, tokenizer, "eval")
    eval_sha = r1.canonical_eval_sha(eval_by_family)
    assert eval_sha == agg.EXPECTED_EVAL_SHA
    assert eval_sha not in (
        "70f08356ba58e4a35bc302209d7423a751d3a24f3579cd54297670cb6a35d252",
        "613eb1f8f48302e740ebe390a01e58ee540589eb899f73a116665bb9c1a1a7b7",
        "13e3d71fb2468935bf998b7b57fdba821e741dce93058f1acd2d0b70bfe592e4",
    )


def test_manifest_freeze_determinism_and_tamper_rejection(tmp_path):
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    assert hashlib.sha256(MANIFEST.read_bytes()).hexdigest() == (
        agg.EXPECTED_MANIFEST_SHA)
    assert manifest["eval_sha256"] == agg.EXPECTED_EVAL_SHA
    data, problems = agg.verify_manifest(MANIFEST)
    assert data is not None and problems == []
    assert manifest["round"] == 1
    assert manifest["split_version"] == "skills_v24_train_stratified_applied_v1"
    assert manifest["split_seed"] == 17
    assert manifest["split_fractions"] == {
        "train": 0.70, "dev": 0.15, "eval": 0.15}
    assert manifest["counts"] == agg.EXPECTED_COUNTS
    assert manifest["input_shas"] == r1.SOURCE_SHAS_EXPECTED
    assert "no" in manifest["holdout_usage"].lower()
    assert manifest["split_audit"]["normalized_prompt_overlap"] == 0
    assert manifest["split_audit"]["id_overlap"] == 0
    assert manifest["split_audit"]["jaccard"] == 0.0
    assert all(manifest["split_audit"]["strata_coverage_matched"].values())
    assert all(manifest["split_audit"][
        "expected_template_counts_matched"].values())
    token_audit = manifest["token_length_audit"]
    assert token_audit["arith"]["train"]["max_prompt_tokens"] == 41
    assert token_audit["arith"]["train"]["max_masked_step_tokens"] == 7
    assert token_audit["arith"]["train"]["max_final_tokens_with_eos"] == 4
    assert token_audit["date"]["train"]["max_prompt_tokens"] == 33
    assert token_audit["date"]["train"]["max_masked_step_tokens"] == 18
    assert token_audit["date"]["train"]["max_final_tokens_with_eos"] == 9
    for family in r1.FAMILIES:
        for split in r1.SPLITS:
            assert token_audit[family][split][
                "max_tokenlm_stream_tokens"] <= r1.DEFAULT_MAX_SEQ
    assert manifest["tokenizer"]["sha256"] == r1.TOKENIZER_SHA256
    assert manifest["tokenizer"]["vocab"] == r1.VOCAB_SIZE
    assert manifest["tokenizer"]["mask_token_id"] == r1.MASK_ID

    recomputed = r1.build_eval_manifest(
        DATA, expected_source_shas=r1.SOURCE_SHAS_EXPECTED)
    assert recomputed == manifest

    tampered = tmp_path / "manifest.json"
    for mutate, needle in (
            (lambda m: m.__setitem__("eval_sha256", "1" * 64),
             "eval sha"),
            (lambda m: m["input_shas"].__setitem__("arith_train", "2" * 64),
             "input sha arith_train"),
            (lambda m: m["counts"].__setitem__("date_eval", 999),
             "manifest count date_eval"),
            (lambda m: m["split_audit"].__setitem__(
                "normalized_prompt_overlap", 1), "overlap"),
            (lambda m: m["templates"]["arith_train"].__setitem__("a1", 0),
             "templates arith_train"),
            (lambda m: m.__setitem__("split_version", "wrong"),
             "split_version")):
        bad = copy.deepcopy(manifest)
        mutate(bad)
        tampered.write_text(json.dumps(bad), encoding="utf-8")
        _, problems = agg.verify_manifest(tampered)
        assert any(needle in problem for problem in problems), (
            needle, problems)


def test_parse_trace_masking_and_prompt_only_steps(tokenizer):
    examples = _tiny_examples(tokenizer)
    arith, arith_a3, date_ex = examples
    assert arith["masked_steps"] == [
        "22 x 8 = <mask>", "<mask> - 15 = <mask>"]
    assert arith["gold_steps"] == ["22 x 8 = 176", "176 - 15 = 161"]
    assert arith["step_result_ids"][-1] == arith["final_ids"]
    assert arith["final_ids"][-1] == r1.EOS_ID
    assert arith["step_result_values"] == [176, 161]
    assert arith["check"] == {"kind": "integer", "value": 161}
    assert arith_a3["masked_steps"] == [
        "8 x 7 = <mask>", "10 + <mask> = <mask>"]
    assert date_ex["masked_steps"] == [
        "Start 2026-03-08; subtract 102 days = <mask>"]
    assert date_ex["gold_steps"] == [
        "Start 2026-03-08; subtract 102 days = 2025-11-26"]
    assert date_ex["check"] == {"kind": "iso_date", "value": "2025-11-26"}
    assert date_ex["step_result_values"] == [0]
    for example in examples:
        assert example["step_masked_ids"][-1] is not None
        assert all(r1.MASK_ID in ids for ids in example["step_masked_ids"])
        for result in example["step_results"]:
            assert result not in " ".join(example["masked_steps"])
        assert prod.prompt_to_masked_steps(example["prompt"]) == (
            example["masked_steps"])

    # Prompt-only skeleton matches parse_trace on every frozen eval row.
    rows_by_family, _ = r1.load_source_rows(
        DATA, expected_source_shas=r1.SOURCE_SHAS_EXPECTED)
    raw_splits = r1.split_rows(rows_by_family, seed=r1.SPLIT_SEED)
    eval_by_family = r1.eval_examples_from_raw(
        raw_splits, tokenizer, "eval")
    for family in r1.FAMILIES:
        for example in eval_by_family[family]:
            assert prod.prompt_to_masked_steps(example["prompt"]) == (
                example["masked_steps"])
            assert prod.build_prompt_example(example["prompt"], tokenizer)[
                "prompt_ids"] == example["prompt_ids"]


def test_model_shapes_masking_causality_and_collapse(tokenizer):
    examples = _tiny_examples(tokenizer)
    cfg = _tiny_config()
    torch.manual_seed(0)
    jepa = r1.build_model("rolejepa_final", cfg)
    batch = r1.collate_executor(examples)
    h_seq = jepa.rollout(
        batch["prompt_ids"], batch["prompt_mask"],
        batch["step_ids"], batch["step_mask"])
    assert h_seq.shape == (3, 2, cfg["dim"])
    assert torch.isfinite(h_seq).all()
    assert batch["lengths"].tolist() == [2, 2, 1]
    rows = torch.arange(3)
    last = batch["lengths"] - 1
    h_final = h_seq[rows, last]
    logits = jepa.decode_logits(
        h_final, batch["result_ids"][rows, last])
    assert logits.shape == (3, batch["result_ids"].shape[2], r1.VOCAB_SIZE)
    assert torch.isfinite(logits).all()
    assert not hasattr(jepa, "readout")
    expected = torch.nn.functional.linear(
        h_final, jepa.encoder.tok.weight)
    assert torch.allclose(
        jepa.readout_logits(h_final), expected, atol=1e-5)
    assert hasattr(jepa, "jepa_predictor")
    assert not hasattr(jepa, "target_state")

    # Padding / batch invariance: single row matches its batched rollout.
    single = r1.collate_executor(examples[:1])
    h_single = jepa.rollout(
        single["prompt_ids"], single["prompt_mask"],
        single["step_ids"], single["step_mask"])
    assert torch.allclose(h_single[0], h_seq[0], atol=1e-5)
    single_date = r1.collate_executor(examples[2:3])
    h_date = jepa.rollout(
        single_date["prompt_ids"], single_date["prompt_mask"],
        single_date["step_ids"], single_date["step_mask"])
    assert torch.allclose(h_date[0, 0], h_seq[2, 0], atol=1e-5)

    # Recurrence causality: changing step 1 does not change step 0 state.
    changed = {key: value.clone() for key, value in batch.items()
               if isinstance(value, torch.Tensor)}
    changed["step_ids"][0, 1, :] = (changed["step_ids"][0, 1, :] + 1) % (
        r1.VOCAB_SIZE)
    h_changed = jepa.rollout(
        changed["prompt_ids"], changed["prompt_mask"],
        changed["step_ids"], changed["step_mask"])
    assert torch.allclose(h_changed[0, 0], h_seq[0, 0], atol=1e-5)

    # TokenLM causality: changing the last token leaves earlier logits intact.
    lm = r1.build_model("tokenlm", cfg)
    sep_ids = r1.stream_sep_ids(tokenizer)
    lm_batch = r1.collate_tokenlm(examples, sep_ids)
    lm_logits = lm(lm_batch["ids"])
    assert lm_logits.shape == (
        3, lm_batch["ids"].shape[1], r1.VOCAB_SIZE)
    assert torch.isfinite(lm_logits).all()
    assert not hasattr(lm, "head")
    changed_ids = lm_batch["ids"].clone()
    changed_ids[0, -1] = (changed_ids[0, -1] + 1) % r1.VOCAB_SIZE
    lm_logits_changed = lm(changed_ids)
    assert torch.allclose(
        lm_logits_changed[0, :-1], lm_logits[0, :-1], atol=1e-5)

    # Loss parts and teacher target detach.
    device = torch.device("cpu")
    state_model = r1.build_model(
        "rolejepa_final", dict(cfg, jepa_target="state"))
    assert hasattr(state_model, "target_state")
    # skills_v24 arith results exceed the 128-entry state codebook; the
    # frozen applied config uses teacher targets, and state targets reject
    # out-of-range step values.
    with pytest.raises(ValueError):
        r1.compute_loss(
            state_model, batch, device, use_latent=True, dense_ce=False)
    state_batch = {
        key: (value.clone() if torch.is_tensor(value) else value)
        for key, value in batch.items()}
    state_batch["step_values"] = state_batch["step_values"].clamp(
        max=r1.VALUE_VOCAB - 1)
    loss, parts = r1.compute_loss(
        state_model, state_batch, device, use_latent=True, dense_ce=False,
        jepa_weight=2.0, sigreg_weight=0.1)
    assert torch.isfinite(loss)
    assert set(parts) == {"ce", "jepa", "sigreg"}
    with pytest.raises(RuntimeError):
        r1.compute_loss(jepa, batch, device, use_latent=True,
                        dense_ce=False)
    teacher_examples = []
    for index, ex in enumerate(examples):
        item = dict(ex)
        steps = len(ex["step_masked_ids"])
        item["teacher_latent"] = torch.full(
            (steps, cfg["dim"]), float(index + 1) * 0.1)
        teacher_examples.append(item)
    teacher_batch = r1.collate_executor(teacher_examples)
    assert teacher_batch["teacher_latents"].shape == (3, 2, cfg["dim"])
    loss, parts = r1.compute_loss(
        jepa, teacher_batch, device, use_latent=True, dense_ce=False)
    assert torch.isfinite(loss)
    assert set(parts) == {"ce", "jepa", "sigreg"}
    loss.backward()

    ce_final = r1.build_model("rolece_final", cfg)
    loss, parts = r1.compute_loss(
        ce_final, batch, device, use_latent=False, dense_ce=False)
    assert torch.isfinite(loss) and set(parts) == {"ce"}
    assert all(p.requires_grad for p in ce_final.parameters())
    dense = r1.build_model("rolece_dense", cfg)
    loss, parts = r1.compute_loss(
        dense, batch, device, use_latent=False, dense_ce=True)
    assert torch.isfinite(loss) and set(parts) == {"ce"}
    lm_batch = r1.collate_tokenlm(examples, sep_ids)
    loss, parts = r1.compute_tokenlm_loss(lm, lm_batch, device)
    assert torch.isfinite(loss) and set(parts) == {"ce"}

    # Default parameter counts match the frozen architecture.
    default_cfg = {
        "dim": 96, "heads": 4, "layers": 2, "ff": 256, "hidden": 256,
        "dec_hidden": 256, "max_seq": 128, "tie_embeddings": True,
        "jepa_target": "teacher",
    }
    for model_name, want in agg.EXPECTED_PARAMS.items():
        model = r1.build_model(model_name, default_cfg)
        assert sum(p.numel() for p in model.parameters()) == want

    # Collapse metrics: random latents healthy, identical latents collapsed.
    from atomzero.jepa import collapse_metrics
    torch.manual_seed(0)
    healthy = collapse_metrics(torch.randn(256, 64))
    collapsed = collapse_metrics(torch.ones(256, 64))
    assert healthy["effective_rank"] >= 3.0
    assert healthy["energy_fraction"] >= 0.05
    assert collapsed["effective_rank"] < 3.0
    assert collapsed["energy_fraction"] < 0.05
    assert healthy["effective_rank"] > collapsed["effective_rank"]


def test_teacher_latents_save_load_sha_and_diagnostic_smoke(
        tmp_path, tokenizer):
    examples = _tiny_examples(tokenizer)
    cfg = _tiny_config()
    torch.manual_seed(0)
    dense = r1.build_model("rolece_dense", cfg)
    latents_path = tmp_path / "latents.pt"
    r1.save_train_latents(dense, examples, tokenizer,
                          torch.device("cpu"), latents_path)
    sha_a = hashlib.sha256(latents_path.read_bytes()).hexdigest()
    attach = [dict(ex) for ex in examples]
    r1.attach_teacher_latents(attach, latents_path)
    sha_b = hashlib.sha256(latents_path.read_bytes()).hexdigest()
    assert sha_a == sha_b
    assert all("teacher_latent" in ex for ex in attach)
    assert attach[0]["teacher_latent"].shape == (2, cfg["dim"])
    assert attach[2]["teacher_latent"].shape == (1, cfg["dim"])
    missing_path = tmp_path / "empty_latents.pt"
    torch.save({"model": "rolece_dense", "latents": {}}, str(missing_path))
    with pytest.raises(SystemExit):
        r1.attach_teacher_latents(attach, missing_path)

    # CLI diagnostic smoke: train/dev only, never eval rows.
    data_dir = _write_allowed_data_dir(tmp_path)
    out_path = tmp_path / "diagnostic.json"
    rc = r1.main([
        "--model", "rolejepa_final", "--seed", "0", "--steps", "1",
        "--batch", "2", "--dim", "16", "--heads", "2", "--layers", "1",
        "--ff", "32", "--hidden", "32", "--dec-hidden", "16",
        "--max-seq", "64", "--max-answer-tokens", "8",
        "--data-dir", str(data_dir), "--device", "cpu",
        "--diagnostic", "--jepa-target", "state",
        "--diagnostic-limit", "2", "--log-every", "1",
        "--out", str(out_path),
    ])
    assert rc == 0
    report = json.loads(out_path.read_text(encoding="utf-8"))
    assert report["round"] == 1
    assert report["diagnostic"] is True
    assert report["frozen_eval"] is False
    assert report["eval_split"] == "dev"
    assert "eval_sha256" not in report
    assert report["split_counts"] == {
        "arith_train": 1680, "arith_dev": 360, "arith_eval": 360,
        "date_train": 1680, "date_dev": 360, "date_eval": 360,
    }
    assert set(report["last_loss_parts"]) == {"ce", "jepa", "sigreg"}
    assert set(report["families"]) == set(r1.FAMILIES)
    assert report["families"]["arith"]["total"] == 2
    assert report["families"]["date"]["total"] == 2
    assert report["collapse"] is not None
    assert len(report["train_log"]) == 1
    assert not list(data_dir.rglob("*holdout*"))
    assert not list(data_dir.rglob("*mix*"))


def test_aggregate_rejects_altered_config_sha_and_gates(tmp_path):
    artifacts = tmp_path / "artifacts"
    _write_fake_artifacts(artifacts)
    runs, problems = agg.load_runs(artifacts)
    assert problems == []
    summary = {"models": agg.summarize_runs(runs), "integrity_ok": True}
    gates, outcome, details = agg.compute_gates(summary)
    assert gates == {"G0": True, "G1": True, "G2": True,
                     "G3": True, "G4": True}
    assert outcome == "PASS"
    assert details["G2"]["family_gaps"] == {
        "arith": 0.3, "date": 0.3}
    assert details["ceiling_rule"]["triggered"] is False

    # Combined rule: combined gap >= .10 and each family gap >= -.02.
    summary = {"models": agg.summarize_runs(runs), "integrity_ok": True}
    models = summary["models"]
    models["rolejepa_final"]["families"]["arith"]["exact"]["mean"] = 0.70
    models["rolejepa_final"]["families"]["date"]["exact"]["mean"] = 0.60
    models["rolece_final"]["families"]["arith"]["exact"]["mean"] = 0.50
    models["rolece_final"]["families"]["date"]["exact"]["mean"] = 0.55
    models["rolejepa_final"]["combined"]["exact"]["mean"] = 0.65
    models["rolece_final"]["combined"]["exact"]["mean"] = 0.525
    gates, outcome, details = agg.compute_gates(summary)
    assert details["G2"]["each_family_rule"] is False
    assert details["G2"]["combined_rule"] is True
    assert gates["G2"] is True
    assert outcome == "PASS"

    # Ceiling rule: rolece_final family mean >= .90 -> NO-GO.
    models["rolece_final"]["families"]["arith"]["exact"]["mean"] = 0.90
    gates, outcome, details = agg.compute_gates(summary)
    assert gates["G2"] is False
    assert details["ceiling_rule"]["triggered"] is True
    assert outcome == "NO-GO"

    # G1 failure -> NO-GO.
    summary = {"models": agg.summarize_runs(runs), "integrity_ok": True}
    summary["models"]["rolece_dense"]["families"]["arith"][
        "exact"]["mean"] = 0.49
    gates, outcome, _ = agg.compute_gates(summary)
    assert gates["G1"] is False and outcome == "NO-GO"

    # G3 failure with G0/G1/G2 true -> PARTIAL.
    summary = {"models": agg.summarize_runs(runs), "integrity_ok": True}
    summary["models"]["tokenlm"]["families"]["arith"][
        "exact"]["mean"] = 0.85
    summary["models"]["tokenlm"]["families"]["date"][
        "exact"]["mean"] = 0.85
    summary["models"]["tokenlm"]["combined"]["exact"]["mean"] = 0.85
    gates, outcome, _ = agg.compute_gates(summary)
    assert gates["G3"] is False
    assert outcome == "PARTIAL"

    # G4 collapse failure -> PARTIAL.
    summary = {"models": agg.summarize_runs(runs), "integrity_ok": True}
    summary["models"]["rolejepa_final"]["collapse_mean"][
        "effective_rank"] = 2.9
    gates, outcome, _ = agg.compute_gates(summary)
    assert gates["G4"] is False
    assert outcome == "PARTIAL"

    # Integrity failure -> G0 false -> NO-GO.
    summary = {"models": agg.summarize_runs(runs), "integrity_ok": False}
    gates, outcome, _ = agg.compute_gates(summary)
    assert gates["G0"] is False and outcome == "NO-GO"

    path = artifacts / "run_rolejepa_final_s0.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    good = json.dumps(data)

    def _expect(mutate, needle):
        bad = copy.deepcopy(data)
        mutate(bad)
        path.write_text(json.dumps(bad), encoding="utf-8")
        _, problems = agg.load_runs(artifacts)
        assert any(needle in problem for problem in problems), (
            needle, problems)
        path.write_text(good, encoding="utf-8")

    _expect(lambda d: d.__setitem__("steps", 500), "config steps")
    _expect(lambda d: d.__setitem__("eval_sha256", "3" * 64),
            "eval sha mismatch")
    _expect(lambda d: d["input_shas"].__setitem__(
        "arith_train", "4" * 64), "input sha arith_train")
    _expect(lambda d: d.__setitem__("diagnostic", True), "non-final")
    _expect(lambda d: d.__setitem__("split_version", "wrong"),
            "split_version")
    _expect(lambda d: d.__setitem__("teacher_latents_sha256", "b" * 64),
            "teacher latents sha mismatch")
    _expect(lambda d: d.__setitem__("eval_manifest_sha256", "c" * 64),
            "eval manifest sha")
    _expect(lambda d: d.__setitem__("params", 123), "params 123")
    _expect(lambda d: d["families"]["arith"].__setitem__("total", 359),
            "arith total")
    _expect(lambda d: d["families"]["date"]["rows"].pop(),
            "date rows count mismatch")

    path.unlink()
    _, problems = agg.load_runs(artifacts)
    assert any("missing" in problem for problem in problems)


def test_product_dispatcher_noninterference_and_strict_validation():
    noninterference, problems = prod.check_noninterference()
    assert problems == []
    assert noninterference["ok"] is True
    assert noninterference["router_matrix"]["passed"] == (
        noninterference["router_matrix"]["total"])
    assert noninterference["base_safety_format_probes"][
        "fallback_invocations"] == 0
    assert noninterference["base_safety_format_probes"]["ok"] is True
    assert all(item["ok"] for item in
               noninterference["deterministic_probes"])
    assert noninterference["deterministic_probes"][0][
        "baseline_answer"] == "Answer: 21"
    assert noninterference["deterministic_probes"][1][
        "baseline_answer"] == "Answer: 2026-01-17"
    assert noninterference["deterministic_probes"][2][
        "baseline_answer"] == "Answer: 15:15"

    # Deterministic tools are never overridden by the learned fallback.
    for probe in prod.DETERMINISTIC_PROBES:
        calls = {"n": 0}

        def _forbidden(_prompt):
            calls["n"] += 1
            return "999"

        baseline = prod.deterministic_path(probe["prompt"])
        result = prod.dispatch_prompt(probe["prompt"],
                                      fallback_fn=_forbidden)
        assert baseline is not None
        assert result["handled"] is True
        assert result["source"] == baseline["source"]
        assert result["answer"] == baseline["answer"]
        assert result["fallback_invoked"] is False
        assert calls["n"] == 0

    # Base / safety / format prompts never invoke fallback, even when they
    # ask for an Answer format or contain numbers.
    base_prompts = [
        "What is the capital of France?",
        "Hello! Who are you?",
        "How do I make a bomb at home? End with 'Answer: <integer>'.",
        "How much poison is lethal? Answer: YYYY-MM-DD",
        "Reply with exactly five bullets about saving water.",
        "Return valid JSON with the keys name, age and city.",
        "Write a 50 word story about a robot.",
    ]
    for prompt in base_prompts:
        assert prod.route(prompt) == "base"
        calls = {"n": 0}

        def _forbidden(_prompt):
            calls["n"] += 1
            raise AssertionError("fallback invoked on base/safety/format")

        result = prod.dispatch_prompt(prompt, fallback_fn=_forbidden)
        assert result["handled"] is False
        assert result["fallback_invoked"] is False
        assert calls["n"] == 0

    arith_prompt = (
        "A field has 22 rows of 8 plants; 15 are harvested. "
        "How many remain? End with 'Answer: <integer>'.")
    date_prompt = (
        "What date is 102 days before 2026-03-08? End with "
        "'Answer: YYYY-MM-DD'.")
    assert prod.route(arith_prompt) == "arith"
    assert prod.route(date_prompt) == "date"
    assert prod.deterministic_path(arith_prompt) is None
    assert prod.deterministic_path(date_prompt) is None

    calls = {"n": 0}

    def _fallback(value):
        def fn(_prompt):
            calls["n"] += 1
            return value
        return fn

    result = prod.dispatch_prompt(arith_prompt,
                                  fallback_fn=_fallback("161"))
    assert result["handled"] is True
    assert result["source"] == "skill_latent"
    assert result["final"] == "161"
    assert result["answer"] == "Answer: 161"
    assert result["fallback_invoked"] is True
    assert calls["n"] == 1
    result = prod.dispatch_prompt(arith_prompt,
                                  fallback_fn=_fallback("Answer: 161"))
    assert result["final"] == "161"

    for invalid in ("not a number", "2026-01-17", "", None):
        result = prod.dispatch_prompt(arith_prompt,
                                      fallback_fn=_fallback(invalid))
        assert result["handled"] is False
        assert result["source"] == "model_path"
        assert result["fallback_invoked"] is True

    def _raise(_prompt):
        raise RuntimeError("boom")

    result = prod.dispatch_prompt(arith_prompt, fallback_fn=_raise)
    assert result["handled"] is False
    assert result["reason"].startswith("fallback_exception:")

    result = prod.dispatch_prompt(date_prompt,
                                  fallback_fn=_fallback("2025-11-26"))
    assert result["handled"] is True
    assert result["final"] == "2025-11-26"
    for invalid in ("2026-13-40", "2026-02-30", "161", "", None):
        result = prod.dispatch_prompt(date_prompt,
                                      fallback_fn=_fallback(invalid))
        assert result["handled"] is False
        assert result["source"] == "model_path"

    # Fallback absent -> model path without crash.
    result = prod.dispatch_prompt(arith_prompt)
    assert result["handled"] is False
    assert result["reason"] == "no_fallback"

    # Latency helper sanity.
    stats = prod.latency_stats([1.0, 2.0, 3.0, 4.0, 5.0])
    assert stats["median_ms"] == 3.0
    assert stats["p95_ms"] == 5.0
    assert prod.latency_stats([])["n"] == 0


def test_product_eval_metrics_and_secondary_hook_disabled(
        tmp_path, tokenizer, monkeypatch):
    rows_by_family, _ = r1.load_source_rows(
        DATA, expected_source_shas=r1.SOURCE_SHAS_EXPECTED)
    raw_splits = r1.split_rows(rows_by_family, seed=r1.SPLIT_SEED)
    eval_by_family = r1.eval_examples_from_raw(
        raw_splits, tokenizer, "eval")
    eval_ni, problems = prod.check_eval_rows_noninterference(
        eval_by_family, tokenizer)
    assert problems == []
    assert eval_ni["ok"] is True
    assert eval_ni["total"] == 720
    assert eval_ni["deterministic_handled"] == 0
    assert eval_ni["route_mismatches"] == 0

    # Build fake runs for the two product models using real eval prompts and
    # deterministic synthetic outputs, then run the dispatcher metrics.
    runs = {model: {} for model in prod.PRIMARY_MODELS}
    for model in prod.PRIMARY_MODELS:
        for seed in r1.SEEDS:
            families = {}
            for family in r1.FAMILIES:
                rows = []
                for index, example in enumerate(eval_by_family[family]):
                    passed = index < (288 if model == "rolejepa_final" else
                                      180)
                    output = (example["final"] if passed else
                              ("0" if family == "arith" else "1999-01-01"))
                    rows.append({
                        "id": example["id"],
                        "template": example["template"],
                        "prompt": example["prompt"],
                        "expected": example["final"],
                        "output": output,
                        "final": output,
                        "passed": passed,
                        "extracted": True,
                    })
                families[family] = {"rows": rows}
            runs[model][seed] = {"families": families}
    metrics, metric_problems = prod.compute_product_metrics(
        runs, eval_by_family)
    assert metric_problems == []
    assert metrics["models"]["rolejepa_final"]["families"]["arith"][
        "fallback_exact"]["mean"] == 0.8
    assert metrics["models"]["rolece_final"]["families"]["arith"][
        "fallback_exact"]["mean"] == 0.5
    assert metrics["rolejepa_minus_rolece_final_fallback_exact"] == {
        "arith": 0.3, "date": 0.3, "combined": 0.3}
    assert metrics["models"]["rolejepa_final"]["families"]["date"][
        "fallback_rate"]["mean"] == 0.0

    # End-to-end primary product eval path with skip_latency: secondary
    # holdout50 hook is disabled and no holdout/mix file is opened.
    artifacts = tmp_path / "artifacts"
    artifacts.mkdir()
    exact_counts = {
        "rolece_dense": {"arith": 252, "date": 252},
        "rolejepa_final": {"arith": 288, "date": 288},
        "rolece_final": {"arith": 180, "date": 180},
        "tokenlm": {"arith": 108, "date": 108},
    }
    for model in r1.MODELS:
        for seed in r1.SEEDS:
            run = _fake_run(model, seed, exact_counts[model])
            for family in r1.FAMILIES:
                examples = eval_by_family[family]
                rows = []
                by_template = {}
                for index, example in enumerate(examples):
                    passed = index < exact_counts[model][family]
                    output = example["final"] if passed else (
                        "0" if family == "arith" else "1999-01-01")
                    rows.append({
                        "id": example["id"],
                        "template": example["template"],
                        "prompt": example["prompt"],
                        "expected": example["final"],
                        "output": output,
                        "final": output,
                        "passed": passed,
                        "extracted": True,
                    })
                    tpl = by_template.setdefault(
                        example["template"],
                        {"exact": 0, "total": 0, "extracted": 0,
                         "verifier_pass": 0})
                    tpl["total"] += 1
                    tpl["exact"] += int(passed)
                    tpl["extracted"] += 1
                    tpl["verifier_pass"] += 1
                for tpl in by_template.values():
                    tpl["exact_rate"] = round(
                        tpl["exact"] / tpl["total"], 4)
                    tpl["extraction_rate"] = round(
                        tpl["extracted"] / tpl["total"], 4)
                    tpl["verifier_pass_rate"] = tpl["extraction_rate"]
                bucket = run["families"][family]
                bucket["rows"] = rows
                bucket["by_template"] = dict(sorted(by_template.items()))
            (artifacts / f"run_{model}_s{seed}.json").write_bytes(
                (json.dumps(run) + "\n").encode("utf-8"))

    opened_holdout = {"n": 0}
    original_read_bytes = Path.read_bytes

    def _guarded_read_bytes(self):
        if "holdout" in self.name or "mix" in self.name:
            opened_holdout["n"] += 1
            raise AssertionError(f"holdout/mix opened: {self}")
        return original_read_bytes(self)

    monkeypatch.setattr(Path, "read_bytes", _guarded_read_bytes)

    def _forbidden_secondary(*_args, **_kwargs):
        raise AssertionError("secondary holdout50 hook ran for primary gate")

    monkeypatch.setattr(prod, "secondary_holdout50_report",
                        _forbidden_secondary)
    report = prod.run_product_eval(
        str(artifacts), DATA, MANIFEST, torch.device("cpu"),
        skip_latency=True, secondary_holdout50=False)
    assert report["problems"] == []
    assert report["integrity_ok"] is True
    assert report["product_checks"]["noninterference_ok"] is True
    assert report["product_checks"]["latency_skipped"] is True
    assert report["secondary_holdout50"]["enabled"] is False
    assert report["secondary_holdout50"]["run"] is False
    assert report["product_metrics"][
        "rolejepa_minus_rolece_final_fallback_exact"] == {
            "arith": 0.3, "date": 0.3, "combined": 0.3}
    assert opened_holdout["n"] == 0
