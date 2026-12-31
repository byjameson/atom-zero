"""CPU-only tests for the frozen S0 scale-protocol-126m package.

No GPU work, no pods, no 12GB corpus download.  Covers exact parameter counts,
step/token/cosine math, eval manifest/slice pins, exclusion sampler
coverage/boundaries/determinism, CPU tiny eval paths, gate boundaries, S1
decision rules, frozen configs/CLI flags, result validation, aggregate
PASS/NO-GO/NO-DATA semantics, deterministic bundle/pins/check_env/preflight
and fail-closed seed-scan receipt checks.
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
import torch

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT), str(ROOT / "src"), str(ROOT / "research")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import scale_protocol_schema as schema  # noqa: E402
import scale_protocol_sampler as sampler_mod  # noqa: E402
import scale_protocol_eval as eval_mod  # noqa: E402
import scale_protocol_aggregate as aggregate  # noqa: E402
from atomzero.transformer import TransformerLM, transformer_from_config  # noqa: E402
from atomzero import muon as muon_mod  # noqa: E402


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def excluded_union_equal(covered: set, excl: set) -> bool:
    return covered == excl


def _sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _tiny_checkpoint(tmp_path: Path, *, vocab: int = 8192, dim: int = 16,
                     layers: int = 2, heads: int = 2, ff: int = 32):
    torch.manual_seed(20270317)
    model = TransformerLM(vocab, dim, layers, heads, ff, max_seq=512,
                          causal_sdpa=True, modern_block=True)
    ckpt = {
        "config": model.config_dict(),
        "state": model.state_dict(),
        "step": 3,
        "total_steps": 3,
        "seen": 3 * 131072,
        "base_lr": 0.0006,
        "warmup": 16,
        "optimizer_name": "muon",
        "optimizer_config": {
            "muon_lr": 0.02, "muon_momentum": 0.95, "muon_ns_steps": 5,
            "muon_nesterov": True, "muon_wd": 0.1, "muon_scale": "standard",
            "betas": [0.9, 0.95], "eps": 1e-8, "weight_decay": 0.1,
        },
    }
    p = tmp_path / "model.pt"
    torch.save(ckpt, p)
    return p


def _write_synthetic_corpus(path: Path, n_tokens: int = 33_000):
    data = np.arange(n_tokens, dtype=np.uint16) % 8192
    path.write_bytes(data.astype("<u2").tobytes())


def _optimizer_cfg(muon_lr: float = 0.02) -> dict:
    return {
        "muon_lr": muon_lr, "muon_momentum": 0.95, "muon_ns_steps": 5,
        "muon_nesterov": True, "muon_wd": 0.1, "muon_scale": "standard",
        "betas": [0.9, 0.95], "eps": 1e-8, "weight_decay": 0.1,
    }


def _write_s2_handoff(base: Path, *, phase: str = "s2_126m",
                      step: int = 19317, total_steps: int | None = None,
                      seen: int | None = None, muon_lr: float = 0.02,
                      with_live_optimizer: bool = True) -> dict:
    """Write a small valid-structure S2 step-19317 checkpoint + meta pair."""
    base.mkdir(parents=True, exist_ok=True)
    model_p = base / "model.pt"
    meta_p = base / "checkpoint_meta.json"
    seen = seen if seen is not None else step * schema.TOKENS_PER_STEP
    total_steps = total_steps if total_steps is not None else step
    opt_cfg = _optimizer_cfg(muon_lr)
    optim = {}
    if with_live_optimizer:
        optim = {"param_groups": [
            {"use_muon": True, "muon_momentum": 0.95, "muon_ns_steps": 5,
             "muon_nesterov": True, "muon_scale": "standard", "weight_decay": 0.1},
            {"use_muon": False, "betas": [0.9, 0.95], "eps": 1e-8,
             "weight_decay": 0.1},
        ]}
    ckpt = {
        "config": schema.MODEL_SPECS["126m"]["expected_config_subset"],
        "state": {"dummy": torch.zeros(2)},
        "step": step, "total_steps": total_steps, "seen": seen,
        "base_lr": 0.0006, "warmup": 16,
        "optimizer_name": "muon", "optimizer_config": opt_cfg,
        "optimizer": optim,
        "scaler": {"scale": 1024.0},
        "sampler": {"epoch": 0, "index": 0},
        "torch_rng": torch.zeros(16, dtype=torch.uint8),
    }
    torch.save(ckpt, model_p)
    sha = _sha256(model_p)
    meta = {
        "schema": schema.CHECKPOINT_META_SCHEMA,
        "phase_key": phase,
        "checkpoint_path": str(model_p),
        "bytes": model_p.stat().st_size,
        "sha256": sha,
        "step": step, "seen": seen,
        "params": schema.MODEL_SPECS["126m"]["expected_params"],
        "config": schema.MODEL_SPECS["126m"]["expected_config_subset"],
        "optimizer_name": "muon", "optimizer_config": opt_cfg,
        "base_lr": 0.0006, "warmup": 16,
        "resume_from_phase": None, "resume_start_step": None,
        "resume_start_sha256": None, "resume_origin_sha256": None,
        "resume_origin_meta_sha256": None, "resume_source": None,
        "batch_path_used": "batch32xaccum8_nocheckpoint",
        "fallback_trigger": None,
    }
    meta_p.write_text(json.dumps(meta, indent=2, sort_keys=True) + "\n",
                      encoding="utf-8")
    return {"model": model_p, "meta_path": meta_p, "meta": meta,
            "sha256": sha, "bytes": model_p.stat().st_size}


def _make_run(cfg: dict, *, finite: bool = True, status: str = "VALID",
              resume_validation: dict | None = None,
              override: dict | None = None) -> dict:
    pk = cfg["phase_key"]
    variant = schema.EXPECTED_PHASE_VARIANT[pk]
    spec = schema.MODEL_SPECS[variant]
    opt = schema.expected_optimizer_metadata(cfg)
    info = {
        "schema": "atomzero.scale_protocol.run.v1",
        "harness": "atomzero.scale_protocol", "phase_key": pk,
        "name": cfg["name"], "status": status, "seed": cfg["seed"],
        "model_variant": variant,
        "expected_params": spec["expected_params"],
        "params": spec["expected_params"],
        "model_config": spec["expected_config_subset"],
        "muon_lr": schema.EXPECTED_PHASE_MUON_LR[pk],
        "steps_completed": schema.EXPECTED_PHASE_STEPS[pk],
        "tokens_seen": schema.EXPECTED_PHASE_TOKENS[pk],
        "checkpoint_every_steps": 500,
        "corpus_sha256": schema.EXPECTED_CORPUS_SHA256,
        "eval_manifest_sha256": schema.EXPECTED_EVAL_MANIFEST_SHA256,
        "finite": finite,
        "checkpoint": {
            "config": spec["expected_config_subset"],
            "optimizer_name": opt["optimizer_name"],
            "optimizer_config": opt["optimizer_config"],
            "base_lr": opt["base_lr"], "warmup": opt["warmup"],
            "step": schema.EXPECTED_PHASE_STEPS[pk],
            "seen": schema.EXPECTED_PHASE_TOKENS[pk],
            "sha256": "a" * 64,
        },
        "checkpoint_meta": {
            "schema": schema.CHECKPOINT_META_SCHEMA,
            "phase_key": pk,
            "checkpoint_path": f"checkpoints/{pk}/model.pt",
            "bytes": 1_600_000_000,
            "sha256": "a" * 64,
            "step": schema.EXPECTED_PHASE_STEPS[pk],
            "seen": schema.EXPECTED_PHASE_TOKENS[pk],
            "params": spec["expected_params"],
            "config": spec["expected_config_subset"],
            "optimizer_name": opt["optimizer_name"],
            "optimizer_config": opt["optimizer_config"],
            "base_lr": opt["base_lr"], "warmup": opt["warmup"],
            "batch_path_used": "batch32xaccum8_nocheckpoint",
            "fallback_trigger": None,
        },
        "resume_validation": resume_validation or {"enabled": False},
    }
    # harness in validate_run_result expects literal EXPECTED_HARNESS
    info["harness"] = schema.EXPECTED_HARNESS
    if override:
        info.update(override)
    return info


def _make_eval(cfg: dict, loss: float, *, e0_loss: float | None = None,
               phase_key: str | None = None) -> dict:
    pk = phase_key or cfg["phase_key"]
    if pk.startswith("s1_"):
        return {
            "schema": "atomzero.scale_protocol.eval.v1",
            "harness": schema.EXPECTED_HARNESS,
            "mode": "dev_tail64_only_non_gate",
            "phase_key": pk,
            "eval_manifest_sha256": schema.EXPECTED_EVAL_MANIFEST_SHA256,
            "corpus_sha256": schema.EXPECTED_CORPUS_SHA256,
            "frozen_eval_slices_scored": False,
            "dev_tail64": {"metric": "dev_tail64_nll", "loss": loss,
                           "ppl": 1.0, "bpb": 1.0, "tokens": 32768,
                           "windows": 64, "seq": 512},
            "all_finite": schema.is_finite_number(loss),
        }
    slices = {}
    for name in schema.ALL_EVAL_SLICES:
        is_fresh = name in schema.FRESH_SLICES
        is_e0 = name == schema.E0_SLICE
        val = e0_loss if (is_e0 and e0_loss is not None) else (
            loss if is_fresh else loss + 0.1)
        slices[name] = {
            "name": name, "sha256": schema.EXPECTED_SLICE_SHA256[name],
            "verified_sha256": schema.EXPECTED_SLICE_SHA256[name],
            "verified": True, "bytes": schema.SLICE_BYTES,
            "windows": schema.SLICE_WINDOWS, "seq": schema.SLICE_SEQ,
            "loss": val, "ppl": 1.0, "bpb": 1.0, "tokens": 32768,
            "domain": schema.EXPECTED_SLICE_DOMAINS[name],
            "role": ("stage0_local_pilot_only" if name == "dev_fineweb"
                     else "co_primary_e0" if name == schema.E0_SLICE
                     else "stage1_fresh_domain_suite"),
        }
    fresh_losses = [slices[n]["loss"] for n in schema.FRESH_SLICES]
    primary = (math.fsum(float(x) for x in fresh_losses) / len(fresh_losses)
               if all(schema.is_finite_number(x) for x in fresh_losses) else None)
    return {
        "schema": "atomzero.scale_protocol.eval.v1",
        "harness": schema.EXPECTED_HARNESS,
        "mode": "frozen_scale_slices",
        "phase_key": pk,
        "eval_manifest_sha256": schema.EXPECTED_EVAL_MANIFEST_SHA256,
        "corpus_sha256": schema.EXPECTED_CORPUS_SHA256,
        "slice_results": slices,
        "primary_metric": {"name": "fresh_macro_nll", "loss": primary,
                           "bpb": 1.0, "slices": list(schema.FRESH_SLICES),
                           "n_domains": 6, "weighting": "equal-weight macro mean"},
        "co_primary_metric": {"name": "e0_nll", "slice": schema.E0_SLICE,
                              "loss": slices[schema.E0_SLICE]["loss"],
                              "ppl": 1.0, "bpb": 1.0},
        "fresh_domain_losses": {slices[n]["domain"]: {"slice": n, "loss": slices[n]["loss"]}
                                for n in schema.FRESH_SLICES},
        "diagnostic_slices": ["dev_fineweb"],
        "frozen_eval_slices_scored": True,
        "no_tuning_on_frozen_eval": True,
        "all_finite": bool(all(schema.is_finite_number(s["loss"])
                               for s in slices.values())),
    }


def _write_artifacts(root: Path, pk: str, run: dict, ev: dict):
    d = root / pk
    d.mkdir(parents=True, exist_ok=True)
    (d / "run.json").write_text(json.dumps(run, indent=2, sort_keys=True) + "\n",
                                encoding="utf-8")
    (d / "eval.json").write_text(json.dumps(ev, indent=2, sort_keys=True) + "\n",
                                 encoding="utf-8")
    (d / "summary.json").write_text(json.dumps({"phase_key": pk}) + "\n",
                                   encoding="utf-8")
    if isinstance(run.get("checkpoint_meta"), dict):
        (d / "checkpoint_meta.json").write_text(
            json.dumps(run["checkpoint_meta"], indent=2, sort_keys=True) + "\n",
            encoding="utf-8")


@pytest.fixture(scope="module")
def configs():
    return aggregate.load_all_configs(ROOT)


# ---------------------------------------------------------------------------
# 1. exact parameters + model config
# ---------------------------------------------------------------------------
def test_frozen_parameter_counts_and_model_config():
    assert schema.param_formula(8192, 896, 12, 14, 2496) == 126_603_827
    assert schema.param_formula(8192, 768, 8, 12, 2048) == 63_027_047
    assert 126_603_827 - 63_027_047 == 63_576_780
    assert abs(126_603_827 / 63_027_047 - 2.008722) < 1e-6
    assert 896 // 14 == 64 and (896 // 14) % 2 == 0
    assert 2496 % 64 == 0
    for variant, spec in schema.MODEL_SPECS.items():
        m = spec["expected_config_subset"]
        model = TransformerLM(
            8192, m["dim"], m["layers"], m["heads"], m["ff"], max_seq=512,
            causal_sdpa=True, modern_block=True)
        params = sum(p.numel() for p in model.parameters())
        assert params == spec["expected_params"]
        assert model.config_dict() == m
        assert model.ttt_config == {"enabled": False}
        assert model.layer_types == ["full"] * m["layers"]
        assert model.uses_modern_block and not model.uses_hybrid
        assert not model.uses_speedrun_tricks
        assert model.rope and model.rmsnorm and model.swiglu and model.qk_norm \
            and model.value_residual and model.gated_attn and model.causal_sdpa
        assert model.bigram_embed is None and model.skip_weights is None \
            and model.smear_gate is None
        rebuilt = transformer_from_config(model.config_dict())
        assert sum(p.numel() for p in rebuilt.parameters()) == spec["expected_params"]
        del model, rebuilt


# ---------------------------------------------------------------------------
# 2. step/token math + cosine schedule extension/resume arithmetic
# ---------------------------------------------------------------------------
def test_step_token_chunk_and_cosine_math():
    assert 32 * 8 * 512 == 131_072
    assert 16 * 16 * 512 == 131_072
    assert 763 * 131_072 == 100_007_936
    assert 19_317 * 131_072 == 2_531_917_824
    assert 45_777 * 131_072 == 6_000_082_944
    assert (45_777 - 19_317) == 26_460
    assert 26_460 * 131_072 == 3_468_165_120
    assert 2_531_917_824 + 3_468_165_120 == 6_000_082_944
    assert sampler_mod.count_chunks(6_000_003_750, 512) == 11_695_913
    assert schema.TOTAL_CHUNKS == 11_695_913
    assert schema.BASE_TRAIN_CHUNKS == 11_695_849
    assert schema.EXCLUDED_CHUNKS == 519
    assert schema.TRAIN_CHUNKS_AFTER_EXCLUSION == 11_695_330
    assert sum(schema.PER_RANGE_CHUNKS.values()) == 519
    assert schema.TRAILING_REMAINDER_TOKENS == 381
    assert 11_695_913 * 513 + 381 == 6_000_003_750
    assert schema.FULL_EPOCH_CHUNK_DRAWS == 11_718_912
    assert schema.EPOCH2_CHUNKS_FOR_6B == 23_582
    assert schema.TRAIN_CHUNKS_AFTER_EXCLUSION + schema.EPOCH2_CHUNKS_FOR_6B == schema.FULL_EPOCH_CHUNK_DRAWS
    assert schema.DEV_TAIL64_TOKEN_START == schema.DEV_TAIL64_CHUNK_START * 513
    assert schema.DEV_TAIL64_TOKEN_END_EXCLUSIVE == (schema.DEV_TAIL64_CHUNK_END + 1) * 513
    # cosine schedule (pinned trainer lr_at) and extended 6B schedule
    from research.train_dense_lm import lr_at, optimizer_config_mismatch
    base = 0.0006
    assert lr_at(0, 19_317, base, 16) == base / 16
    assert abs(lr_at(19_316, 19_317, base, 16) - 0.1 * base) < 1e-9
    assert abs(lr_at(45_776, 45_777, base, 16) - 0.1 * base) < 1e-9
    lr_ext_mid = lr_at(19_317, 45_777, base, 16)
    assert 0.1 * base < lr_ext_mid < base
    assert lr_ext_mid > lr_at(19_316, 19_317, base, 16)
    # monotone cosine from warmup to end under extended total
    vals = [lr_at(s, 45_777, base, 16) for s in range(16, 45_777, 1000)]
    assert all(a >= b for a, b in zip(vals, vals[1:]))
    # muon lr uses same extended schedule from same base lr
    assert abs(lr_at(19_317, 45_777, 0.02, 16) - lr_ext_mid / base * 0.02) < 1e-12
    # resume metadata mismatch arithmetic via pinned trainer
    cfg = aggregate.load_all_configs(ROOT)["s4_126m"]
    import research.train_dense_lm as tdl
    cli = schema.build_trainer_cli(
        cfg, corpus_path="/workspace/scale126m/data/corpus_v6_tokens.bin",
        out_dir="/workspace/scale126m/checkpoints/s4_126m",
        batch=32, grad_accum=8)
    args = tdl.build_parser().parse_args(cli)
    opt = schema.expected_optimizer_metadata(cfg)
    ckpt = {"base_lr": opt["base_lr"], "warmup": opt["warmup"],
            "optimizer_name": "muon", "optimizer_config": opt["optimizer_config"]}
    assert tdl.optimizer_config_mismatch(ckpt, args) == []
    bad = copy.deepcopy(ckpt)
    bad["optimizer_config"]["muon_lr"] = 0.01
    assert "optimizer_config.muon_lr" in tdl.optimizer_config_mismatch(bad, args)


# ---------------------------------------------------------------------------
# 3. eval manifest hashes/ranges/sizes/fail-closed
# ---------------------------------------------------------------------------
def test_eval_manifest_and_slice_pins():
    assert _sha256(ROOT / "research" / schema.SLICES_MANIFEST_FILE) == schema.EXPECTED_SLICES_MANIFEST_SHA256
    assert _sha256(ROOT / "research" / schema.EVAL_MANIFEST_FILE) == schema.EXPECTED_EVAL_MANIFEST_SHA256
    assert _sha256(ROOT / "data" / "chat_en_bpe8k.json") == schema.EXPECTED_TOKENIZER_SHA256
    probs, info = schema.validate_eval_manifest_files(ROOT)
    assert probs == []
    assert len(info["slice_info"]) == 8
    manifest = info["manifest"]
    assert manifest["primary_metric"]["name"] == "fresh_macro_nll"
    assert manifest["primary_metric"]["slices"] == list(schema.FRESH_SLICES)
    assert manifest["co_primary_metric"]["name"] == "e0_nll"
    assert manifest["primary_metric"]["s2_s3_gate"]["max_delta_nats"] == -0.05
    assert manifest["primary_metric"]["s4_gate"]["max_delta_nats"] == -0.08
    ranges = []
    for name in schema.ALL_EVAL_SLICES:
        e = manifest["slices"][name]
        ts, te = e["token_start"], e["token_end_exclusive"]
        bs, be = e["byte_start"], e["byte_end_inclusive"]
        assert te - ts == schema.SLICE_TOKENS == 32_832
        assert e["bytes"] == schema.SLICE_BYTES == 65_664
        assert bs == 2 * ts and be == 2 * te - 1 and be - bs + 1 == e["bytes"]
        assert e["sha256"] == schema.EXPECTED_SLICE_SHA256[name]
        assert e["sha256"] == _sha256(ROOT / e["file"])
        raw = (ROOT / e["file"]).read_bytes()
        ids = np.frombuffer(raw, dtype="<u2")
        assert len(ids) == 32_832 and int(ids.min()) >= 0 and int(ids.max()) < 8192
        ranges.append((ts, te))
    assert manifest["slices"][schema.E0_SLICE]["sha256"] == (
        "a255986459bcd273d390eff78bfec4a846423127ef751f1bcf66c1f0d590c11b")
    assert (manifest["slices"][schema.E0_SLICE]["token_start"],
            manifest["slices"][schema.E0_SLICE]["token_end_exclusive"]) == (499_966_722, 499_999_554)
    for i in range(len(ranges)):
        for j in range(i + 1, len(ranges)):
            assert not (ranges[i][0] < ranges[j][1] and ranges[j][0] < ranges[i][1])
    # E0 is exactly last-64 windows of 1GB shard (500,000,000 tokens)
    starts = np.arange(0, 500_000_000 - 512 - 1, 513)[-64:]
    assert int(starts[0]) == 499_966_722
    assert int(starts[-1]) + 513 == 499_999_554
    # mutation fail-closed checks
    for mutate in (
        lambda m: m["slices"]["fresh_math"].__setitem__("byte_start", 10),
        lambda m: m["slices"]["fresh_math"].__setitem__("bytes", 123),
        lambda m: m["slices"]["fresh_math"].__setitem__("sha256", "0" * 64),
        lambda m: m["slices"]["fresh_math"].__setitem__("token_end_exclusive", 5_185_437_000),
        lambda m: m["slices"].pop("fresh_code"),
        lambda m: m["slices"]["fresh_code"].__setitem__(
            "token_start", m["slices"]["fresh_fineweb_far"]["token_start"]),
        lambda m: m["primary_metric"].__setitem__("name", "e0_nll"),
        lambda m: m["slices"][schema.E0_SLICE].__setitem__("token_start", 499_966_723),
        lambda m: m["corpus"].__setitem__("full_sha256", "0" * 64),
    ):
        bad = copy.deepcopy(manifest)
        mutate(bad)
        assert schema.validate_eval_manifest(bad), "tampered manifest not rejected"
    # tampered manifest bytes -> sha mismatch in eval loader
    badp = ROOT / "research" / "_tmp_manifest_test.json"
    try:
        bad_raw = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()
        badp.write_bytes(bad_raw)
        with pytest.raises(eval_mod.EvalError):
            eval_mod.validate_manifest_for_eval(ROOT, badp)
    finally:
        badp.unlink(missing_ok=True)
    # tampered slice file fails validator
    tmp_slice = ROOT / "research" / "scale_protocol_eval_slices" / "fresh_code.bin"
    orig = tmp_slice.read_bytes()
    try:
        tmp_slice.write_bytes(orig[:-2] + b"\x00\x00")
        p2, _ = schema.validate_eval_slice_files(ROOT, manifest)
        assert any("fresh_code" in x for x in p2)
    finally:
        tmp_slice.write_bytes(orig)
    # load_slice_bytes rejects wrong offset/size/hash
    entry = dict(manifest["slices"]["fresh_code"])
    raw, sha = eval_mod.load_slice_bytes("fresh_code", entry, ROOT)
    assert sha == entry["sha256"] and len(raw) == schema.SLICE_BYTES
    for bad_entry in ({**entry, "sha256": "0" * 64}, {**entry, "bytes": 65536}):
        with pytest.raises(eval_mod.EvalError):
            eval_mod.load_slice_bytes("fresh_code", bad_entry, ROOT)
    # missing dir raises
    with pytest.raises(eval_mod.EvalError):
        eval_mod.load_slice_bytes("fresh_code", entry, ROOT, slice_dir=ROOT / "nope")


# ---------------------------------------------------------------------------
# 4. exclusion sampler coverage/boundaries/parity/determinism
# ---------------------------------------------------------------------------
def test_sampler_exclusions_real_and_synthetic_boundaries():
    manifest, _ = eval_mod.validate_manifest_for_eval(ROOT)
    rep = sampler_mod.compute_exclusions(schema.EXPECTED_CORPUS_TOKENS, 512, manifest)
    assert rep["total_chunks"] == schema.TOTAL_CHUNKS
    assert rep["excluded_chunks"] == schema.EXCLUDED_CHUNKS == 519
    assert rep["per_range_chunks"] == schema.PER_RANGE_CHUNKS
    assert rep["trailing_remainder_tokens"] == 381
    assert not rep["ranges_pairwise_overlap"]
    excl = set(rep["excluded_chunk_indices"])
    assert len(excl) == 519
    # independent verification: every chunk overlapping any eval range is excluded
    covered_excl = set()
    for name in schema.ALL_EVAL_SLICES:
        ts, te = schema.EXPECTED_SLICE_RANGES[name][:2]
        k0, k1 = ts // 513, (te - 1) // 513
        want = set(range(k0, k1 + 1))
        assert len(want) == schema.PER_RANGE_CHUNKS[name]
        assert want <= excl
        covered_excl |= want
        for k in want:
            assert k * 513 < te and (k + 1) * 513 > ts
        # chunks immediately outside the overlap window do not intersect
        for k in (k0 - 1, k1 + 1):
            assert not (k * 513 < te and (k + 1) * 513 > ts)
    assert excluded_union_equal(covered_excl, excl)
    # no excluded chunk overlaps held-out val tail (last 64 chunks)
    val_idx = set(range(schema.TOTAL_CHUNKS - 64, schema.TOTAL_CHUNKS))
    assert not (excl & val_idx)
    # sampled non-excluded train chunks never overlap any eval range
    rng = np.random.default_rng(20270317)
    non_excl = np.array([k for k in range(schema.TOTAL_CHUNKS - 64)
                         if k not in excl], dtype=np.int64)
    assert len(non_excl) == schema.TRAIN_CHUNKS_AFTER_EXCLUSION
    sample = non_excl[rng.choice(len(non_excl), size=5000, replace=False)]
    s0 = sample * 513
    s1 = s0 + 513
    for name in schema.ALL_EVAL_SLICES:
        ts, te = schema.EXPECTED_SLICE_RANGES[name][:2]
        assert not np.any((s0 < te) & (ts < s1))
    # synthetic boundary tests (seq=4 -> chunk size 5)
    assert sampler_mod.count_chunks(500, 4) == 99
    assert sampler_mod.range_overlap_chunks(5, 6, 500, 4) == [1]
    assert sampler_mod.range_overlap_chunks(0, 5, 500, 4) == [0]
    assert sampler_mod.range_overlap_chunks(4, 6, 500, 4) == [0, 1]
    assert sampler_mod.range_overlap_chunks(5, 10, 500, 4) == [1]
    assert sampler_mod.range_overlap_chunks(9, 11, 500, 4) == [1, 2]
    assert sampler_mod.range_overlap_chunks(10, 11, 500, 4) == [2]
    assert sampler_mod.range_overlap_chunks(495, 500, 500, 4) == []
    with pytest.raises(ValueError):
        sampler_mod.range_overlap_chunks(-1, 5, 500, 4)
    with pytest.raises(ValueError):
        sampler_mod.range_overlap_chunks(5, 5, 500, 4)
    with pytest.raises(ValueError):
        sampler_mod.range_overlap_chunks(0, 501, 500, 4)
    # synthetic sampler: exclusion, wrap, no self-overlap, restart determinism
    synth_manifest = {"slices": {
        "s0": {"token_start": 0, "token_end_exclusive": 5},
        "s1": {"token_start": 4, "token_end_exclusive": 6},
        "s2": {"token_start": 103, "token_end_exclusive": 120},
        "e0": {"token_start": 495, "token_end_exclusive": 500},
    }}
    # data_len=500, seq=4 -> chunks 0..98 cover [0,495); s0/s1 overlap chunks 0,1;
    # s2 tokens 103..120 -> chunks 20..23; e0 in trailing remainder no chunks.
    syn_rep = sampler_mod.compute_exclusions(500, 4, synth_manifest)
    assert syn_rep["excluded_chunk_indices"] == [0, 1, 20, 21, 22, 23]
    assert syn_rep["trailing_remainder_tokens"] == 5
    s = sampler_mod.ScaleChunkSampler(
        500, 4, 777, val_chunks=8, eval_manifest=synth_manifest)
    assert set(s.excl["excluded_chunk_indices"]) == {0, 1, 20, 21, 22, 23}
    train = [int(x) for x in s.train]
    assert len(train) == 99 - 8 - 6
    train_chunk_indices = {x // 5 for x in train}
    assert not (train_chunk_indices & {0, 1, 20, 21, 22, 23})
    assert not (train_chunk_indices & {91, 92, 98})  # val tail held out
    # draw across epoch wrap; all sampled chunks avoid eval ranges, no self-overlap
    drawn = [s.next_start() for _ in range(3 * len(train) + 5)]
    assert s.epoch >= 2
    for start in drawn:
        assert start % 5 == 0
        for entry in synth_manifest["slices"].values():
            ts, te = entry["token_start"], entry["token_end_exclusive"]
            assert not (start < te and ts < start + 5)
    first_epoch = drawn[:len(train)]
    assert len(set(first_epoch)) == len(first_epoch)
    assert all(b - a >= 5 or a > b for a, b in zip(first_epoch, first_epoch[1:]))
    # restart determinism / state-load parity
    a = sampler_mod.ScaleChunkSampler(500, 4, 777, val_chunks=8, eval_manifest=synth_manifest)
    seq_a = [a.next_start() for _ in range(17)]
    st = copy.deepcopy(a.state())
    tail_a = [a.next_start() for _ in range(40)]
    b = sampler_mod.ScaleChunkSampler(500, 4, 777, val_chunks=8, eval_manifest=synth_manifest)
    b.load(st)
    tail_b = [b.next_start() for _ in range(40)]
    assert tail_a == tail_b
    c = sampler_mod.ScaleChunkSampler(500, 4, 777, val_chunks=8, eval_manifest=synth_manifest)
    seq_c = [c.next_start() for _ in range(17)]
    assert seq_a == seq_c
    assert set(st) == {"epoch", "index", "rng", "order", "train_chunks"}
    # default-off parity with pinned baseline ChunkSampler
    from research.train_dense_lm import ChunkSampler
    base = ChunkSampler(500, 4, 123, 8)
    ours_none = sampler_mod.ScaleChunkSampler(500, 4, 123, 8, eval_manifest=None)
    ours_empty = sampler_mod.ScaleChunkSampler(500, 4, 123, 8,
                                               eval_manifest={"slices": {}})
    for ours in (ours_none, ours_empty):
        assert np.array_equal(base.starts, ours.starts)
        assert np.array_equal(base.val, ours.val)
        assert np.array_equal(base.train, ours.train)
        assert base.state() == ours.state()
        base2 = ChunkSampler(500, 4, 123, 8)
        assert [base2.next_start() for _ in range(80)] == [ours.next_start() for _ in range(80)]
        assert base2.state() == ours.state()
    # 6B wrap arithmetic
    wrap = sampler_mod.expected_extra_epoch_chunks(45_777, schema.TRAIN_CHUNKS_AFTER_EXCLUSION)
    assert wrap["chunk_draws"] == schema.FULL_EPOCH_CHUNK_DRAWS
    assert wrap["extra_chunks_beyond_epoch1"] == schema.EPOCH2_CHUNKS_FOR_6B
    wrap_mid = sampler_mod.expected_extra_epoch_chunks(19_317, schema.TRAIN_CHUNKS_AFTER_EXCLUSION)
    assert wrap_mid["extra_chunks_beyond_epoch1"] == -6_750_178
    assert wrap_mid["epochs_touched"] == 1


# ---------------------------------------------------------------------------
# 5. CPU tiny eval paths + fail-closed behavior
# ---------------------------------------------------------------------------
def test_cpu_eval_runner_paths_and_fail_closed(tmp_path):
    ckpt = _tiny_checkpoint(tmp_path)
    tok = ROOT / "data" / "chat_en_bpe8k.json"
    manifest, _ = eval_mod.validate_manifest_for_eval(ROOT)
    # frozen slices full CPU tiny-model scoring
    res = eval_mod.evaluate_frozen_slices(
        checkpoint=ckpt, tokenizer=tok, root=ROOT, device="cpu",
        phase_key="s2_126m", cfg=None, strict_checkpoint_meta=False)
    assert res["mode"] == "frozen_scale_slices"
    assert set(res["slice_results"]) == set(schema.ALL_EVAL_SLICES)
    for name in schema.ALL_EVAL_SLICES:
        row = res["slice_results"][name]
        assert row["verified"] is True
        assert schema.is_finite_number(row["loss"]) and row["loss"] > 0
        assert schema.is_finite_number(row["bpb"])
        assert row["tokens"] == 32768 and row["windows"] == 64 and row["seq"] == 512
    mean_loss = math.fsum(res["slice_results"][n]["loss"]
                          for n in schema.FRESH_SLICES) / 6
    assert abs(res["primary_metric"]["loss"] - mean_loss) < 1e-12
    assert res["co_primary_metric"]["loss"] == res["slice_results"][schema.E0_SLICE]["loss"]
    assert res["no_tuning_on_frozen_eval"] is True and res["all_finite"] is True
    schema_probs = schema.validate_eval_result(res, aggregate.load_all_configs(ROOT)["s2_126m"])
    # tiny model params differ from 126M -> run/eval result validation checks
    # slice/primary structure only if we pass a synthetic phase config; direct
    # structure validated above; ensure fail-closed on wrong model pin with cfg.
    cfg126 = aggregate.load_all_configs(ROOT)["s2_126m"]
    with pytest.raises(eval_mod.EvalError):
        eval_mod.evaluate_frozen_slices(
            checkpoint=ckpt, tokenizer=tok, root=ROOT, device="cpu",
            phase_key="s2_126m", cfg=cfg126)
    # missing checkpoint
    with pytest.raises(eval_mod.EvalError):
        eval_mod.evaluate_frozen_slices(
            checkpoint=tmp_path / "missing.pt", tokenizer=tok, root=ROOT,
            device="cpu", cfg=None)
    # wrong tokenizer path/hash
    bad_tok = tmp_path / "bad_tokenizer.json"
    bad_tok.write_text("{}", encoding="utf-8")
    with pytest.raises(eval_mod.EvalError):
        eval_mod.evaluate_frozen_slices(
            checkpoint=ckpt, tokenizer=bad_tok, root=ROOT, device="cpu", cfg=None)
    # non-gate dev tail-64 CPU path on synthetic small corpus
    corpus = tmp_path / "synthetic_corpus.bin"
    _write_synthetic_corpus(corpus, 34_000)
    dev = eval_mod.evaluate_dev_tail64(
        checkpoint=ckpt, corpus=corpus, tokenizer=tok, root=ROOT, device="cpu",
        phase_key="s1_lr002")
    assert dev["mode"] == "dev_tail64_only_non_gate"
    assert dev["frozen_eval_slices_scored"] is False
    assert dev["dev_tail64"]["windows"] == 64 and dev["dev_tail64"]["tokens"] == 32768
    assert schema.is_finite_number(dev["dev_tail64"]["loss"])
    assert dev["primary_metric"]["name"] == "dev_tail64_nll"
    # real S1 validation expects tokens 32768/windows64/metric; check schema helper
    assert dev["eval_manifest_sha256"] == schema.EXPECTED_EVAL_MANIFEST_SHA256
    # tiny CPU optimizer/smoke check (muon step finite)
    torch.manual_seed(20270317)
    m = TransformerLM(8192, 32, 2, 4, 64, max_seq=512, causal_sdpa=True,
                      modern_block=True)
    opt = muon_mod.build_optimizer(
        m, "muon", lr=0.0006, betas=(0.9, 0.95), eps=1e-8,
        weight_decay=0.1, muon_lr=0.02, muon_momentum=0.95,
        muon_ns_steps=5, muon_nesterov=True, muon_weight_decay=0.1,
        muon_scale="standard")
    x = torch.randint(0, 8192, (2, 16))
    y = torch.randint(0, 8192, (2, 16))
    logits = m(x)
    loss = torch.nn.functional.cross_entropy(logits.reshape(-1, 8192), y.reshape(-1))
    assert torch.isfinite(loss)
    loss.backward()
    opt.step()
    assert all(torch.isfinite(p).all().item() for p in m.parameters())


# ---------------------------------------------------------------------------
# 6. gate boundary / S1 decision / NO-DATA semantics
# ---------------------------------------------------------------------------
def test_gate_boundaries_and_s1_decision_rules():
    # S2/S3 threshold -0.05 with +1e-12 pass tolerance
    assert schema.gate_delta_pass(-0.05, -0.05)
    assert schema.gate_delta_pass(-0.05 - 1e-12, -0.05)
    assert schema.gate_delta_pass(-0.05 + 1e-12, -0.05)
    assert not schema.gate_delta_pass(-0.05 + 2e-12, -0.05)
    assert not schema.gate_delta_pass(-0.049999, -0.05)
    assert schema.gate_delta_pass(-0.06, -0.05)
    assert not schema.gate_delta_pass(float("nan"), -0.05)
    assert not schema.gate_delta_pass(float("inf"), -0.05)
    base = dict(control_valid=True, control_finite=True, control_loss=0.05,
                candidate_valid=True, candidate_finite=True)
    g = schema.classify_paired_gate(**base, candidate_loss=0.0)
    assert g["status"] == "PASS" and g["delta"] == pytest.approx(-0.05)
    g = schema.classify_paired_gate(**base, candidate_loss=1e-12)
    assert g["status"] == "PASS"
    g = schema.classify_paired_gate(**base, candidate_loss=2e-12)
    assert g["status"] == "NO-GO"
    g = schema.classify_paired_gate(**base, candidate_loss=0.01)
    assert g["status"] == "NO-GO"
    g = schema.classify_paired_gate(**base, candidate_loss=float("nan"))
    assert g["status"] == "NO-DATA" and g["delta"] is None
    g = schema.classify_paired_gate(**{**base, "candidate_valid": False}, candidate_loss=0.0)
    assert g["status"] == "NO-DATA"
    g = schema.classify_paired_gate(**{**base, "control_finite": False}, candidate_loss=0.0)
    assert g["status"] == "NO-DATA"
    # S4 threshold -0.08 and invalid slices/resume => NO-DATA
    g4 = dict(mid_valid=True, mid_finite=True, mid_loss=0.08,
              final_valid=True, final_finite=True, slices_valid=True,
              resume_valid=True)
    assert schema.classify_continuation_gate(**g4, final_loss=0.0)["status"] == "PASS"
    assert schema.classify_continuation_gate(**g4, final_loss=1e-12)["status"] == "PASS"
    assert schema.classify_continuation_gate(**g4, final_loss=2e-12)["status"] == "NO-GO"
    assert schema.classify_continuation_gate(**g4, final_loss=0.01)["status"] == "NO-GO"
    assert schema.classify_continuation_gate(
        **{**g4, "slices_valid": False}, final_loss=0.0)["status"] == "NO-DATA"
    assert schema.classify_continuation_gate(
        **{**g4, "resume_valid": False}, final_loss=0.0)["status"] == "NO-DATA"
    assert schema.classify_continuation_gate(
        **g4, final_loss=float("inf"))["status"] == "NO-DATA"
    # S1 deterministic dev rule threshold 0.01 (non-gate dev tail64 only)
    d = schema.s1_select_lr(lr002_valid=True, lr002_finite=True, lr002_loss=5.0,
                            lr001_valid=True, lr001_finite=True, lr001_loss=4.99)
    assert d["status"] == "SELECT_LR001" and d["selected_muon_lr"] == 0.01
    d = schema.s1_select_lr(lr002_valid=True, lr002_finite=True, lr002_loss=5.0,
                            lr001_valid=True, lr001_finite=True,
                            lr001_loss=5.0 - 0.01 + 2e-12)
    assert d["status"] == "SELECT_LR002" and d["selected_muon_lr"] == 0.02
    d = schema.s1_select_lr(lr002_valid=True, lr002_finite=True, lr002_loss=5.0,
                            lr001_valid=True, lr001_finite=True,
                            lr001_loss=5.0 - 0.02)
    assert d["status"] == "SELECT_LR001" and d["selected_muon_lr"] == 0.01
    d = schema.s1_select_lr(lr002_valid=True, lr002_finite=True, lr002_loss=5.0,
                            lr001_valid=False, lr001_finite=False, lr001_loss=None)
    assert d["status"] == "SELECT_LR002" and d["selected_muon_lr"] == 0.02
    d = schema.s1_select_lr(lr002_valid=True, lr002_finite=True, lr002_loss=5.0,
                            lr001_valid=True, lr001_finite=False,
                            lr001_loss=float("nan"))
    assert d["status"] == "SELECT_LR002"
    d = schema.s1_select_lr(lr002_valid=False, lr002_finite=False, lr002_loss=None,
                            lr001_valid=True, lr001_finite=True, lr001_loss=4.0)
    assert d["status"] == "NO-DATA" and d["selected_muon_lr"] is None


# ---------------------------------------------------------------------------
# 7. frozen configs / schema / CLI flags / result validation
# ---------------------------------------------------------------------------
def test_frozen_configs_schema_and_cli_flags(configs):
    probs, all_cfgs = schema.validate_all_frozen_configs(ROOT)
    assert probs == []
    assert set(all_cfgs) == set(schema.PHASE_KEYS)
    for pk, cfg in configs.items():
        assert schema.validate_config(cfg, pk) == []
        # budgets / TTL / pod names
        assert cfg["budget"]["cap_usd"] == schema.BUDGET_CAPS[pk]
        assert cfg["budget"]["ttl_hours"] == schema.BUDGET_TTLS_HOURS[pk]
        assert cfg["budget"]["pod_name"] == schema.POD_NAMES[pk]
        assert cfg["seed"] == schema.EXPECTED_PHASE_SEED[pk]
        assert cfg["model"]["expected_params"] == (
            schema.EXPECTED_PARAMS_126M if cfg["variant"] == "126m"
            else schema.EXPECTED_PARAMS_63M)
        assert cfg["recipe"]["muon_lr"] == schema.EXPECTED_PHASE_MUON_LR[pk]
        assert cfg["recipe"]["save_every"] == 500
        assert cfg["recipe"]["warmup_steps"] == 16
        assert cfg["recipe"]["adamw_betas"] == [0.9, 0.95]
        assert cfg["recipe"]["adamw_wd"] == 0.1
        assert cfg["recipe"]["adamw_lr"] == 0.0006
        for flag in cfg["recipe"]["forbidden_flags"]:
            assert flag not in cfg["recipe"]["cli_args"]
        # build exact CLI and parse with pinned trainer parser
        cli = schema.build_trainer_cli(
            cfg, corpus_path="/workspace/scale126m/data/corpus_v6_tokens.bin",
            out_dir=f"/workspace/scale126m/checkpoints/{pk}",
            batch=cfg["batch_paths"]["primary"]["batch"],
            grad_accum=cfg["batch_paths"]["primary"]["grad_accum"])
        for req in ("--modern-block", "--causal-sdpa", "--optimizer", "muon",
                    "--muon-lr", str(cfg["recipe"]["muon_lr"]),
                    "--muon-momentum", "0.95", "--muon-ns-steps", "5",
                    "--muon-wd", "0.1", "--muon-scale", "standard",
                    "--no-checkpoint", "--save-every", "500", "--warmup", "16",
                    "--lr", "0.0006", "--seq", "512"):
            assert req in cli
        assert ("--resume" in cli) == pk.startswith("s4_")
        for bad in ("--ttt-layers", "--speedrun-tricks", "--hybrid-layers",
                    "--linear-attn-ratio", "--memory-module", "--bigram-hash"):
            assert bad not in cli
        import research.train_dense_lm as tdl
        args = tdl.build_parser().parse_args(cli)
        assert args.optimizer == "muon"
        assert args.muon_lr == cfg["recipe"]["muon_lr"]
        assert args.muon_momentum == 0.95 and args.muon_ns_steps == 5
        assert args.muon_wd == 0.1 and args.muon_scale == "standard"
        assert not args.muon_no_nesterov
        assert args.modern_block and args.causal_sdpa and args.no_checkpoint
        assert args.memory_module == "none" and not args.ttt_layers and args.ttt_every == 0
        assert not args.speedrun_tricks and not args.bigram_hash
        assert args.linear_attn_ratio == 0.0 and not args.hybrid_layers
        assert args.batch * args.grad_accum * args.seq == 131072
        assert args.steps == schema.EXPECTED_PHASE_STEPS[pk]
        assert args.total_steps == schema.EXPECTED_PHASE_STEPS[pk]
        # fallback CLI also same tokens/step
        fbcli = schema.build_trainer_cli(
            cfg, corpus_path="/workspace/scale126m/data/corpus_v6_tokens.bin",
            out_dir=f"/workspace/scale126m/checkpoints/{pk}",
            batch=cfg["batch_paths"]["fallback"]["batch"],
            grad_accum=cfg["batch_paths"]["fallback"]["grad_accum"])
        fbargs = tdl.build_parser().parse_args(fbcli)
        assert fbargs.batch == 16 and fbargs.grad_accum == 16
        assert fbargs.batch * fbargs.grad_accum * fbargs.seq == 131072
    # S4 resume arithmetic fields
    for pk in ("s4_126m", "s4_126m_lr001"):
        cfg = configs[pk]
        res = cfg["resume"]
        assert res["expected_start_step"] == 19317
        assert res["expected_start_tokens"] == 2531917824
        assert res["extended_total_steps"] == 45777
        assert res["extended_total_tokens"] == 6000082944
        assert res["continuation_steps"] == 26460
        assert res["continuation_tokens"] == 3468165120
    # S1 configs explicitly no frozen eval; S2/S3/S4 all slices
    assert configs["s1_lr002"]["eval"]["frozen_eval_slices_scored"] is False
    assert configs["s1_lr001"]["eval"]["frozen_eval_slices_scored"] is False
    assert configs["s2_126m"]["eval"]["score_all_slices"] is True
    assert configs["s2_126m"]["eval"]["no_tuning"] is True
    # worst case caps total
    caps = schema.BUDGET_CAPS
    assert schema.WORST_CASE_CAPS_TOTAL_USD == 22.0
    assert (caps["s1_lr002"] + caps["s2_63m"] + caps["s2_126m"]
            + caps["s3_63m"] + caps["s3_126m"] + caps["s4_126m"]) == 22.0
    # tampered config fails validation (hash + canonical)
    bad = copy.deepcopy(configs["s2_126m"])
    bad["recipe"]["muon_lr"] = 0.01
    assert schema.validate_config(bad, "s2_126m")
    assert schema.validate_config(bad, "s2_126m", raw=json.dumps(bad).encode())
    # umbrella validates and includes all config hashes
    umb, raw = schema.load_config_file(ROOT / "research" / schema.UMBRELLA_CONFIG_FILE)
    assert schema.validate_umbrella(umb, raw=raw) == []


# ---------------------------------------------------------------------------
# 8. aggregate PASS / NO-GO / NO-DATA semantics
# ---------------------------------------------------------------------------
def test_result_validation_and_aggregate_gates(tmp_path, configs):
    # single run/eval shape
    cfg = configs["s2_126m"]
    run = _make_run(cfg)
    ev = _make_eval(cfg, 4.95)
    assert schema.validate_run_result(run, cfg) == []
    assert schema.validate_eval_result(ev, cfg) == []
    bad_run = copy.deepcopy(run)
    bad_run["params"] += 1
    assert schema.validate_run_result(bad_run, cfg)
    bad_ev = copy.deepcopy(ev)
    bad_ev["slice_results"]["fresh_math"]["sha256"] = "0" * 64
    assert schema.validate_eval_result(bad_ev, cfg)
    bad_ev2 = copy.deepcopy(ev)
    bad_ev2["primary_metric"]["loss"] += 0.01
    assert schema.validate_eval_result(bad_ev2, cfg)
    bad_ev3 = copy.deepcopy(ev)
    bad_ev3["slice_results"]["fresh_math"]["loss"] = float("nan")
    assert schema.validate_eval_result(bad_ev3, cfg)
    # S2 paired: PASS at boundary, NO-GO, NO-DATA
    root = tmp_path / "s2"
    cfg63, cfg126 = configs["s2_63m"], configs["s2_126m"]
    _write_artifacts(root, "s2_63m", _make_run(cfg63), _make_eval(cfg63, 5.0, e0_loss=5.4))
    _write_artifacts(root, "s2_126m", _make_run(cfg126), _make_eval(cfg126, 4.95, e0_loss=5.3))
    agg = aggregate.aggregate_paired(root, configs, phase="s2", variant_126m="s2_126m")
    assert agg["result"] == "PASS" and agg["gate"]["delta"] == pytest.approx(-0.05)
    assert agg["control_63m"]["primary_metric"]["loss"] == pytest.approx(5.0)
    assert agg["candidate_126m"]["primary_metric"]["loss"] == pytest.approx(4.95)
    assert agg["e0_co_primary_delta_candidate_minus_control"] == pytest.approx(-0.1)
    # slightly worse than threshold -> NO-GO; nonfinite -> NO-DATA
    _write_artifacts(root, "s2_126m", _make_run(cfg126),
                     _make_eval(cfg126, 4.95000001))
    assert aggregate.aggregate_paired(root, configs, phase="s2")["result"] == "NO-GO"
    # nonfinite -> NO-DATA
    _write_artifacts(root, "s2_126m", _make_run(cfg126),
                     _make_eval(cfg126, float("nan")))
    assert aggregate.aggregate_paired(root, configs, phase="s2")["result"] == "NO-DATA"
    # invalid candidate run -> NO-DATA, never PASS
    _write_artifacts(root, "s2_126m", _make_run(cfg126, status="INVALID"),
                     _make_eval(cfg126, 4.0))
    assert aggregate.aggregate_paired(root, configs, phase="s2")["result"] == "NO-DATA"
    # seed/config mismatch -> NO-DATA
    _write_artifacts(root, "s2_126m", _make_run(cfg126, override={"seed": 20270318}),
                     _make_eval(cfg126, 4.0))
    assert aggregate.aggregate_paired(root, configs, phase="s2")["result"] == "NO-DATA"
    # missing candidate artifacts -> NO-DATA
    (root / "s2_126m" / "eval.json").unlink()
    assert aggregate.aggregate_paired(root, configs, phase="s2")["result"] == "NO-DATA"
    # S3 alternate lr001 variant supported
    root3 = tmp_path / "s3"
    cfg63_3, cfg126_3 = configs["s3_63m"], configs["s3_126m_lr001"]
    _write_artifacts(root3, "s3_63m", _make_run(cfg63_3), _make_eval(cfg63_3, 5.0))
    _write_artifacts(root3, "s3_126m_lr001", _make_run(cfg126_3), _make_eval(cfg126_3, 4.94))
    agg3 = aggregate.aggregate_paired(root3, configs, phase="s3",
                                      variant_126m="s3_126m_lr001")
    assert agg3["result"] == "PASS"
    assert agg3["candidate_126m"]["throughput"]["muon_lr"] == 0.01
    # S1 aggregate rule
    r1 = tmp_path / "s1"
    cfg2, cfg1 = configs["s1_lr002"], configs["s1_lr001"]
    _write_artifacts(r1, "s1_lr002", _make_run(cfg2), _make_eval(cfg2, 5.0))
    _write_artifacts(r1, "s1_lr001", _make_run(cfg1), _make_eval(cfg1, 4.99))
    a1 = aggregate.aggregate_s1(r1, configs)
    assert a1["status"] == "SELECT_LR001" and a1["selected_muon_lr"] == 0.01
    assert a1["selected_s2_126m_phase_key"] == "s2_126m_lr001"
    _write_artifacts(r1, "s1_lr001", _make_run(cfg1), _make_eval(cfg1, 4.995))
    a1 = aggregate.aggregate_s1(r1, configs)
    assert a1["status"] == "SELECT_LR002" and a1["selected_muon_lr"] == 0.02
    assert a1["selected_s2_126m_phase_key"] == "s2_126m"
    _write_artifacts(r1, "s1_lr001", _make_run(cfg1), _make_eval(cfg1, float("nan")))
    a1 = aggregate.aggregate_s1(r1, configs)
    assert a1["status"] == "SELECT_LR002"
    (r1 / "s1_lr001" / "eval.json").unlink()
    a1 = aggregate.aggregate_s1(r1, configs)
    assert a1["status"] == "SELECT_LR002"
    _write_artifacts(r1, "s1_lr002", _make_run(cfg2, status="INVALID"),
                     _make_eval(cfg2, 5.0))
    assert aggregate.aggregate_s1(r1, configs)["status"] == "NO-DATA"
    # S4 continuation gate
    r4 = tmp_path / "s4"
    base_s2 = tmp_path / "base_s2"
    cfg_base = configs["s2_126m"]
    cfg_s4 = configs["s4_126m"]
    _write_artifacts(base_s2, "s2_126m", _make_run(cfg_base), _make_eval(cfg_base, 5.0))
    good_resume = {"enabled": True, "from_phase": "s2_126m",
                   "start_step": 19317, "start_seen": 2531917824,
                   "start_sha256": "a" * 64,
                   "final_step": 45777, "final_seen": 6000082944,
                   "final_sha256": "a" * 64}
    _write_artifacts(r4, "s4_126m",
                     _make_run(cfg_s4, resume_validation=good_resume),
                     _make_eval(cfg_s4, 4.92))
    a4 = aggregate.aggregate_s4(r4, configs, variant="s4_126m",
                                baseline_phase="s2_126m",
                                baseline_artifacts_root=base_s2)
    assert a4["result"] == "PASS" and a4["resume_valid"] is True
    assert a4["gate"]["delta"] == pytest.approx(-0.08)
    assert a4["resume_binding"]["sha_binds_baseline_checkpoint"] is True
    assert a4["resume_binding"]["baseline_checkpoint_sha256"] == "a" * 64
    assert a4["resume_binding"]["resume_start_sha256"] == "a" * 64
    assert a4["problems"] == []
    _write_artifacts(r4, "s4_126m",
                     _make_run(cfg_s4, resume_validation=good_resume),
                     _make_eval(cfg_s4, 4.92000001))
    assert aggregate.aggregate_s4(r4, configs, baseline_artifacts_root=base_s2)["result"] == "NO-GO"
    _write_artifacts(r4, "s4_126m",
                     _make_run(cfg_s4, resume_validation={**good_resume, "start_step": 19318}),
                     _make_eval(cfg_s4, 4.5))
    assert aggregate.aggregate_s4(r4, configs, baseline_artifacts_root=base_s2)["result"] == "NO-DATA"
    # S4 must start exactly at S2 step 19317, not a later checkpoint step.
    _write_artifacts(r4, "s4_126m",
                     _make_run(cfg_s4, resume_validation={**good_resume, "start_step": 19817}),
                     _make_eval(cfg_s4, 4.5))
    a_late = aggregate.aggregate_s4(r4, configs, baseline_artifacts_root=base_s2)
    assert a_late["result"] == "NO-DATA" and a_late["resume_valid"] is False
    assert any("start_step" in p for p in a_late["problems"])
    # Resume start sha must bind to the S2 step-19317 checkpoint sha256.
    _write_artifacts(r4, "s4_126m",
                     _make_run(cfg_s4, resume_validation={**good_resume, "start_sha256": "b" * 64}),
                     _make_eval(cfg_s4, 4.5))
    a_sha = aggregate.aggregate_s4(r4, configs, baseline_artifacts_root=base_s2)
    assert a_sha["result"] == "NO-DATA" and a_sha["resume_valid"] is False
    assert any("start_sha256" in p and "baseline" in p for p in a_sha["problems"])
    _write_artifacts(r4, "s4_126m",
                     _make_run(cfg_s4, resume_validation=good_resume),
                     _make_eval(cfg_s4, float("nan")))
    assert aggregate.aggregate_s4(r4, configs, baseline_artifacts_root=base_s2)["result"] == "NO-DATA"
    # baseline lr mismatch -> NO-DATA
    _write_artifacts(r4, "s4_126m",
                     _make_run(cfg_s4, resume_validation=good_resume),
                     _make_eval(cfg_s4, 4.5))
    bad_base = tmp_path / "bad_base"
    _write_artifacts(bad_base, "s2_126m_lr001",
                     _make_run(configs["s2_126m_lr001"]),
                     _make_eval(configs["s2_126m_lr001"], 5.0))
    a_bad = aggregate.aggregate_s4(r4, configs, baseline_phase="s2_126m_lr001",
                                   baseline_artifacts_root=bad_base)
    assert a_bad["result"] == "NO-DATA"
    # S3 is not the S4 resume origin (must bind to S2 step-19317 baseline).
    s3_base = tmp_path / "s3_base"
    _write_artifacts(s3_base, "s3_126m",
                     _make_run(configs["s3_126m"]),
                     _make_eval(configs["s3_126m"], 5.0))
    a_s3 = aggregate.aggregate_s4(r4, configs, baseline_phase="s3_126m",
                                  baseline_artifacts_root=s3_base)
    assert a_s3["result"] == "NO-DATA" and a_s3["problems"]
    # Missing prior S2 artifacts -> clear NO-DATA (never silently continue).
    a_missing = aggregate.aggregate_s4(r4, configs, variant="s4_126m",
                                       baseline_phase="s2_126m",
                                       baseline_artifacts_root=tmp_path / "no_such_base")
    assert a_missing["result"] == "NO-DATA" and a_missing["resume_valid"] is False
    assert any("baseline" in p for p in a_missing["problems"])
    assert a_missing["gate"]["reason"].startswith("required prior S2 artifacts")
    # Missing baseline checkpoint_meta.json artifact -> clear NO-DATA.
    base_nometa = tmp_path / "base_nometa"
    shutil.copytree(base_s2, base_nometa)
    (base_nometa / "s2_126m" / "checkpoint_meta.json").unlink()
    a_nm = aggregate.aggregate_s4(r4, configs, variant="s4_126m",
                                  baseline_phase="s2_126m",
                                  baseline_artifacts_root=base_nometa)
    assert a_nm["result"] == "NO-DATA" and a_nm["resume_valid"] is False
    assert any("checkpoint_meta.json" in p for p in a_nm["problems"])
    # Tampered baseline checkpoint_meta optimizer metadata -> NO-DATA.
    base_badmeta = tmp_path / "base_badmeta"
    shutil.copytree(base_s2, base_badmeta)
    bm_path = base_badmeta / "s2_126m" / "checkpoint_meta.json"
    bm = json.loads(bm_path.read_text(encoding="utf-8"))
    bm["optimizer_config"]["muon_lr"] = 0.01
    bm_path.write_text(json.dumps(bm, indent=2, sort_keys=True) + "\n",
                       encoding="utf-8")
    a_bm = aggregate.aggregate_s4(r4, configs, variant="s4_126m",
                                  baseline_phase="s2_126m",
                                  baseline_artifacts_root=base_badmeta)
    assert a_bm["result"] == "NO-DATA"
    assert any("baseline checkpoint_meta" in p for p in a_bm["problems"])
    # S4 run missing bound resume_validation fails run validation too.
    bad_run = _make_run(cfg_s4, resume_validation=good_resume)
    bad_run["resume_validation"].pop("start_sha256")
    assert schema.validate_run_result(bad_run, cfg_s4)


# ---------------------------------------------------------------------------
# 9. seed scan receipt fail-closed
# ---------------------------------------------------------------------------
def test_seed_scan_receipt_and_fail_closed(tmp_path):
    receipt_path = ROOT / "research" / schema.SEED_SCAN_RECEIPT_FILE
    assert receipt_path.is_file()
    raw = receipt_path.read_bytes()
    if schema.EXPECTED_SEED_SCAN_RECEIPT_SHA256 != "PENDING_RECEIPT_SHA256":
        assert schema.sha256_bytes(raw) == schema.EXPECTED_SEED_SCAN_RECEIPT_SHA256
    receipt = schema.strict_json_loads(raw, "seed_receipt")
    assert schema.validate_seed_scan_receipt(receipt, raw=raw) == []
    assert receipt["zero_external_hits"] is True
    assert receipt["collisions_found"] == []
    assert receipt["jepa_overlap"] == []
    assert set(schema.SEED_SCAN["requested_seeds"]).isdisjoint({20261251, 20261252, 20261253})
    for mutate in (
        lambda r: r.__setitem__("zero_external_hits", False),
        lambda r: r.__setitem__("collisions_found", ["20270317"]),
        lambda r: r.__setitem__("external_hits", ["fake.py:1:20270317"]),
        lambda r: r.__setitem__("jepa_overlap", [20261251]),
        lambda r: r.__setitem__("requested_seeds", [20270317]),
    ):
        bad = copy.deepcopy(receipt)
        mutate(bad)
        assert schema.validate_seed_scan_receipt(bad, expected_sha=None)
    # tampered receipt bytes fail hash check
    assert schema.validate_seed_scan_receipt(receipt, raw=raw + b"\n",
                                             expected_sha=schema.sha256_bytes(raw))
    # configs never use JEPA pilot seeds / other allocation ranges
    for pk, seed in schema.EXPECTED_PHASE_SEED.items():
        assert seed in schema.SEED_SCAN["fresh_seeds"]
        assert seed not in (20261251, 20261252, 20261253)


# ---------------------------------------------------------------------------
# 10. deterministic bundle / pins / check_env / launcher-compatible wrappers
# ---------------------------------------------------------------------------
def test_bundle_deterministic_pins_check_env_and_preflight(tmp_path):
    import build_scale_protocol_bundle as builder
    bt = tmp_path / "b"
    out1, out2 = bt / "bundle_a", bt / "bundle_b"
    tar1, tar2 = bt / "a.tar", bt / "b.tar"
    r1 = builder.build_bundle(ROOT, out1, tar1)
    r2 = builder.build_bundle(ROOT, out2, tar2)
    assert r1["tar_sha256"] == r2["tar_sha256"]
    assert r1["tar_bytes"] == r2["tar_bytes"]
    assert tar1.read_bytes() == tar2.read_bytes()
    assert r1["pins_count"] == r1["file_count_in_tar"] - 1
    ver = builder.verify_tar(tar1)
    assert ver["ok"] and ver["pins_count"] == r1["pins_count"]
    # no corpus in bundle; slices/tokenizer/source/checks present
    with __import__("tarfile").open(tar1, "r:gz") as tf:
        names = tf.getnames()
    assert "data/corpus_v6_tokens.bin" not in names
    assert not any(n.endswith("tokens.bin") for n in names)
    assert "research/scale_protocol_eval_manifest.json" in names
    assert "research/jepa_newdirection_slices_manifest.json" in names
    assert "research/scale_protocol_seed_scan.json" in names
    assert "data/chat_en_bpe8k.json" in names
    assert "pins.json" in names
    assert all(schema.SLICE_FILES[n] in names for n in schema.ALL_EVAL_SLICES)
    assert "check_env.py" in names
    assert "start_scale_protocol_s1.sh" in names
    assert "start_scale_protocol_s2_126m.sh" in names
    assert "start_scale_protocol_s4_126m.sh" in names
    assert "status_scale_protocol_s1.py" in names
    assert "status_scale_protocol_s2_126m.py" in names
    # generated wrapper contents: absolute remote paths + embedded phase args
    for pk in ("s1", "s2_63m", "s2_126m", "s2_126m_lr001", "s3_63m",
               "s3_126m", "s4_126m", "s4_126m_lr001"):
        s = (out1 / f"start_scale_protocol_{pk}.sh").read_text(encoding="utf-8")
        assert "WS=/workspace/scale126m" in s
        assert f"--phase {pk}" in s
        assert "--workspace \"$WS\"" in s
        assert "python check_env.py" in s
        assert "research/scale_protocol_runner.py" in s
        assert "nohup" in s and "STARTED_PID" in s
        st = (out1 / f"status_scale_protocol_{pk}.py").read_text(encoding="utf-8")
        assert "DEFAULT_WORKSPACE = '/workspace/scale126m'" in st
        assert f"DEFAULT_PHASE_KEY = '{pk}'" in st
        assert "--workspace" in st
    # check_env local CPU preflight pass on extracted bundle
    res = subprocess.run(
        [sys.executable, str(out1 / "check_env.py"), "--bundle", str(out1),
         "--pins", str(out1 / "pins.json"), "--skip-cuda", "--skip-torch",
         "--phase", "s1"],
        cwd=str(out1), capture_output=True, text=True, encoding="utf-8",
        timeout=120)
    assert res.returncode == 0, res.stdout + res.stderr
    rep = json.loads(res.stdout)
    assert rep["ok"] is True and rep["pins"]["checked"] == r1["pins_count"]
    assert rep["corpus"]["remote_check_required_at_pod_launch"] is True
    assert rep["corpus"]["download_included_in_bundle"] is False
    # tamper pinned file -> check_env fails closed
    tam = bt / "tamper_bundle"
    shutil.copytree(out1, tam)
    f = tam / "research" / "scale_protocol_eval_manifest.json"
    f.write_bytes(f.read_bytes() + b" ")
    res_bad = subprocess.run(
        [sys.executable, str(tam / "check_env.py"), "--bundle", str(tam),
         "--pins", str(tam / "pins.json"), "--skip-cuda", "--skip-torch"],
        cwd=str(tam), capture_output=True, text=True, encoding="utf-8",
        timeout=120)
    assert res_bad.returncode == 2 and not json.loads(res_bad.stdout)["ok"]
    # tamper seed scan receipt -> check_env fails closed
    tam2 = bt / "tamper_seed"
    shutil.copytree(out1, tam2)
    sr = tam2 / "research" / schema.SEED_SCAN_RECEIPT_FILE
    sr.write_bytes(sr.read_bytes() + b"\n")
    res_seed = subprocess.run(
        [sys.executable, str(tam2 / "check_env.py"), "--bundle", str(tam2),
         "--pins", str(tam2 / "pins.json"), "--skip-cuda", "--skip-torch"],
        cwd=str(tam2), capture_output=True, text=True, encoding="utf-8",
        timeout=120)
    assert res_seed.returncode == 2
    # unpinned extra file -> check_env fails closed
    tam3 = bt / "tamper_extra"
    shutil.copytree(out1, tam3)
    (tam3 / "extra.txt").write_text("x", encoding="utf-8")
    res_extra = subprocess.run(
        [sys.executable, str(tam3 / "check_env.py"), "--bundle", str(tam3),
         "--pins", str(tam3 / "pins.json"), "--skip-cuda", "--skip-torch"],
        cwd=str(tam3), capture_output=True, text=True, encoding="utf-8",
        timeout=120)
    assert res_extra.returncode == 2
    # status wrapper executable against fake workspace
    st_res = subprocess.run(
        [sys.executable, str(out1 / "status_scale_protocol_s2_126m.py"),
         "--workspace", str(bt)],
        cwd=str(out1), capture_output=True, text=True, encoding="utf-8",
        timeout=60)
    assert st_res.returncode == 0
    stdoc = json.loads(st_res.stdout)
    assert stdoc["phase_key"] == "s2_126m" and stdoc["workspace"] == str(bt)
    # runner preflight-only outside worktree (extracted bundle), CPU only
    for phase in ("s2_63m", "s4_126m"):
        pr = subprocess.run(
            [sys.executable, str(out1 / "research" / "scale_protocol_runner.py"),
             "--phase", phase, "--workspace", str(out1), "--preflight-only",
             "--require-pins"],
            cwd=str(out1), capture_output=True, text=True, encoding="utf-8",
            timeout=240)
        assert pr.returncode == 0, pr.stdout[-3000:] + pr.stderr[-2000:]
        pdoc = json.loads(pr.stdout)
        assert pdoc["ok"] and pdoc["cpu_only"] is True
        assert pdoc["corpus"]["local_present"] is False
        assert pdoc["corpus"]["remote_check_required"] is True
        assert pdoc["cpu_smoke"]["ok"] is True
        seed_keys = ("s1_lr002", "s1_lr001") if phase == "s1" else (phase,)
        for sk in seed_keys:
            assert pdoc["seed_scan"][sk]["sha256"] == (
                schema.EXPECTED_SEED_SCAN_RECEIPT_SHA256)
        expected_variant = "63m" if phase == "s2_63m" else "126m"
        audit = pdoc["model_audit"][expected_variant]
        assert audit["ok"] and audit["params"] == (
            schema.EXPECTED_PARAMS_63M if expected_variant == "63m"
            else schema.EXPECTED_PARAMS_126M)
    # tampered pins -> runner preflight fails closed
    tam4 = bt / "tamper_preflight"
    shutil.copytree(out1, tam4)
    cf = tam4 / "research" / "scale_protocol_s2_63m_config.json"
    cf.write_bytes(cf.read_bytes().replace(b'"cap_usd": 3.5', b'"cap_usd": 3.6'))
    pr_bad = subprocess.run(
        [sys.executable, str(tam4 / "research" / "scale_protocol_runner.py"),
         "--phase", "s2_63m", "--workspace", str(tam4), "--preflight-only",
         "--require-pins"],
        cwd=str(tam4), capture_output=True, text=True, encoding="utf-8",
        timeout=240)
    assert pr_bad.returncode == 2 and not json.loads(pr_bad.stdout)["ok"]
    # seed scan receipt tamper fails preflight (fail-closed)
    tam5 = bt / "tamper_preflight_seed"
    shutil.copytree(out1, tam5)
    sr5 = tam5 / "research" / schema.SEED_SCAN_RECEIPT_FILE
    obj = json.loads(sr5.read_text(encoding="utf-8"))
    obj["zero_external_hits"] = False
    sr5.write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    pr5 = subprocess.run(
        [sys.executable, str(tam5 / "research" / "scale_protocol_runner.py"),
         "--phase", "s2_63m", "--workspace", str(tam5), "--preflight-only",
         "--require-pins"],
        cwd=str(tam5), capture_output=True, text=True, encoding="utf-8",
        timeout=240)
    assert pr5.returncode == 2 and not json.loads(pr5.stdout)["ok"]


# ---------------------------------------------------------------------------
# 11. watcher helper fail-closed unit checks (no pod/no network)
# ---------------------------------------------------------------------------
def test_watcher_helpers_fail_closed(tmp_path):
    import scale_protocol_watch as watch
    # lium ps absence identity semantics
    pods = [{"id": "p1", "huid": "h1", "name": "other"}, {"id": "p2", "huid": "h2", "name": "atomzero-scale126m-s2-63m"}]
    assert not watch.pod_absent_from_ps(pods, "atomzero-scale126m-s2-63m", "p2", "h2")
    assert watch.pod_absent_from_ps(pods, "atomzero-scale126m-s2-126m", "p9", "h9")
    assert not watch.pod_absent_from_ps(None, "n", "i", "h")
    # health rules
    assert watch.check_rows_health([{"step": 1, "loss": float("nan")}], True) == "non_finite_train_loss"
    assert watch.check_rows_health([{"step": 1, "loss": 31.0}], True) == "loss_divergence_abs"
    assert watch.check_rows_health(
        [{"step": 12, "loss": 5.0, "tok_s": 39999.0},
         {"step": 22, "loss": 5.0, "tok_s": 39999.0}], True) == "tok_s_below_40000"
    # Long S2 runs tolerate thermal slowdown; only a true near-stall aborts.
    rows = [{"step": 30 + i * 10, "loss": 4.0, "tok_s": 39000.0} for i in range(5)]
    assert watch.check_rows_health(rows, False) is None
    rows_bad = [{"step": 30 + i * 10, "loss": 4.0, "tok_s": 19000.0} for i in range(5)]
    assert watch.check_rows_health(rows_bad, False) == "tok_s_collapse_5_interval_mean"
    assert watch.check_rows_health([{"step": 10, "loss": 5.0, "tok_s": 50000.0}], True) is None
    # diverging loss after step 50 for 3 rows
    div = [{"step": 60, "loss": 5.0}, {"step": 70, "loss": 5.0},
           {"step": 80, "loss": 20.0}, {"step": 90, "loss": 20.0},
           {"step": 100, "loss": 20.0}]
    assert watch.check_rows_health(div, False) == "loss_divergence"
    # probe parsing
    probe = ("===STATUS===\n{\"schema\":\"atomzero.scale_protocol.status.v1\",\"state\":\"complete\"}\n"
             "===END_STATUS===\n===LOG===\nline1\nline2\n===TRAIN===\n"
             "{\"step\": 10, \"loss\": 4.2, \"tok_s\": 75000.0}\n===PROBE_END===\n")
    p = watch.parse_probe_output(probe)
    assert p["status"]["state"] == "complete"
    assert p["train_rows"][0]["tok_s"] == 75000.0
    # safe tar extraction rejects traversal
    import tarfile
    bad_tar = tmp_path / "bad.tar.gz"
    with tarfile.open(bad_tar, "w:gz") as tf:
        ti = tarfile.TarInfo("../evil.txt")
        ti.size = 1
        tf.addfile(ti, __import__("io").BytesIO(b"x"))
    with pytest.raises(ValueError):
        watch._safe_extract(bad_tar, tmp_path / "extract")
    # safe tar extraction allows directory members (S1 tar regression)
    good_tar = tmp_path / "good.tar.gz"
    dir_ti = tarfile.TarInfo("artifacts")
    dir_ti.type = tarfile.DIRTYPE
    file_ti = tarfile.TarInfo("artifacts/ok.txt")
    payload = b"hello"
    file_ti.size = len(payload)
    with tarfile.open(good_tar, "w:gz") as tf:
        tf.addfile(dir_ti)
        tf.addfile(file_ti, __import__("io").BytesIO(payload))
    out_dir = tmp_path / "extract_good"
    files = watch._safe_extract(good_tar, out_dir)
    assert [p.name for p in files] == ["ok.txt"]
    assert (out_dir / "artifacts" / "ok.txt").read_bytes() == payload
    # relative scp paths must resolve under remote_root
    assert watch._resolve_remote_path(
        "/workspace/scale126m", "checkpoints/s2_126m/model.pt"
    ) == "/workspace/scale126m/checkpoints/s2_126m/model.pt"
    assert watch._resolve_remote_path(
        "/workspace/scale126m/", "/workspace/scale126m/artifacts/x.tar"
    ) == "/workspace/scale126m/artifacts/x.tar"
    assert watch._resolve_remote_path(
        "/workspace/scale126m", "artifacts/s2_126m/run.json"
    ) == "/workspace/scale126m/artifacts/s2_126m/run.json"
    # backslash members stay rejected
    bad_backslash = tmp_path / "bad_backslash.tar.gz"
    with tarfile.open(bad_backslash, "w:gz") as tf:
        ti = tarfile.TarInfo("..\\evil.txt")
        ti.size = 1
        tf.addfile(ti, __import__("io").BytesIO(b"x"))
    with pytest.raises(ValueError):
        watch._safe_extract(bad_backslash, tmp_path / "extract_bs")
    # legacy console encoding cannot crash logging
    safe = watch._console_safe("[t] ok \u2713 \u2265 \u03bb", "cp1254")
    assert "ok" in safe
    assert "\u2713" not in safe
    assert watch._console_safe("[t] \u00e7\u011f\u0131\u00f6\u015f\u00fc", "cp1254") == "[t] \u00e7\u011f\u0131\u00f6\u015f\u00fc"


# ---------------------------------------------------------------------------
# 12. launch flow: READY marker allowlist + extracted start-script check_env
# ---------------------------------------------------------------------------
def _extract_tar_safe(tar_path: Path, dest: Path) -> None:
    import tarfile
    dest.mkdir(parents=True, exist_ok=True)
    with tarfile.open(tar_path, "r:*") as tf:
        for member in tf.getmembers():
            if not member.isreg():
                continue
            parts = [p for p in member.name.split("/") if p not in ("", ".")]
            if not parts or member.name.startswith(("/", "\\")) \
                    or any(p == ".." or ":" in p for p in parts):
                raise ValueError(f"unsafe tar member {member.name!r}")
            target = dest.joinpath(*parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            fh = tf.extractfile(member)
            target.write_bytes(fh.read())


def _run_check_env(bundle: Path, phase: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(bundle / "check_env.py"), "--bundle", str(bundle),
         "--pins", str(bundle / "pins.json"), "--skip-cuda", "--skip-torch",
         "--phase", phase],
        cwd=str(bundle), capture_output=True, text=True, encoding="utf-8",
        timeout=180)


def test_launch_flow_ready_marker_and_start_script_check_env(tmp_path):
    import build_scale_protocol_bundle as builder
    out = tmp_path / "bundle"
    tar = tmp_path / "bundle.tar"
    builder.build_bundle(ROOT, out, tar)
    ex = tmp_path / "extracted"
    _extract_tar_safe(tar, ex)
    # Every generated start script removes the launcher READY marker before
    # running check_env, and targets its frozen phase.
    for key in ("s1", "s1_lr002", "s1_lr001", "s2_63m", "s2_126m",
                "s2_126m_lr001", "s3_63m", "s3_126m", "s3_126m_lr001",
                "s4_126m", "s4_126m_lr001"):
        text = (ex / f"start_scale_protocol_{key}.sh").read_text(encoding="utf-8")
        assert 'rm -f "$WS/READY"' in text
        assert text.index('rm -f "$WS/READY"') < text.index("python check_env.py")
        assert f"--phase {key}" in text
        assert "nohup python research/scale_protocol_runner.py" in text
    # Simulate launcher extraction: READY exists in extracted workspace.
    (ex / "READY").write_text("", encoding="utf-8")
    res = _run_check_env(ex, "s1")
    assert res.returncode == 0, res.stdout[-3000:] + res.stderr[-2000:]
    rep = json.loads(res.stdout)
    assert rep["ok"] is True
    assert "READY" in rep["runtime_allowlist"]
    # Start-script check_env step: remove READY then check_env (phase s1).
    (ex / "READY").unlink()
    res_step = _run_check_env(ex, "s1")
    assert res_step.returncode == 0, res_step.stdout[-3000:]
    # Unknown extra file is still rejected fail-closed (allowlist is exact).
    (ex / "extra.txt").write_text("x", encoding="utf-8")
    bad = _run_check_env(ex, "s1")
    assert bad.returncode == 2
    bad_rep = json.loads(bad.stdout)
    assert bad_rep["ok"] is False
    assert any("unpinned extra files present" in e and "extra.txt" in e
               for e in bad_rep["errors"])


# ---------------------------------------------------------------------------
# 13. status callback lifecycle + watcher completion detection (S2 and S1)
# ---------------------------------------------------------------------------
def test_status_lifecycle_authoritative_state_and_watcher_completion(tmp_path):
    import build_scale_protocol_bundle as builder
    import scale_protocol_runner as runner
    import scale_protocol_watch as watch
    configs = aggregate.load_all_configs(ROOT)
    cfg_s2 = configs["s2_126m"]
    cfg_s1 = configs["s1_lr002"]
    status_s2 = tmp_path / "status_s2_126m.json"
    base_s2 = {
        "phase_key": "s2_126m", "phase_keys": ["s2_126m"],
        "name": cfg_s2["name"], "seed": cfg_s2["seed"],
        "pod_launched_by_runner": False,
    }
    cb = runner._default_status_cb(status_s2, base_s2)
    cb("preflight", {"stage": "preflight"})
    assert json.loads(status_s2.read_text(encoding="utf-8"))["state"] == "preflight"
    cb("preflight", {
        "stage": "corpus_verified", "corpus_verified": True,
        "corpus_sha256": schema.EXPECTED_CORPUS_SHA256,
        "corpus_bytes": schema.EXPECTED_CORPUS_BYTES,
        "corpus_tokens": schema.EXPECTED_CORPUS_TOKENS,
        "corpus_token_min_id": 0, "corpus_token_max_id": 8191,
        "free_disk_gb": 50.0,
    })
    assert json.loads(status_s2.read_text())["state"] == "preflight"
    # Runner call sites pass legacy explicit state in extra; must not win.
    cb("training", {"state": "training",
                    "current_batch_path": "batch32xaccum8_nocheckpoint",
                    "step": 100})
    doc = json.loads(status_s2.read_text(encoding="utf-8"))
    assert doc["state"] == "training" and doc["stage"] == "corpus_verified"
    cb("evaluating", {"state": "evaluating"})
    doc = json.loads(status_s2.read_text(encoding="utf-8"))
    assert doc["state"] == "evaluating"
    cb("complete", {"stage": "complete",
                    "summary_path": "artifacts/s2_126m/summary.json",
                    "completed_runs": 1})
    doc = json.loads(status_s2.read_text(encoding="utf-8"))
    assert doc["state"] == "complete" and doc["stage"] == "complete"
    probs, state = watch.validate_status_doc(doc, "s2_126m", cfg_s2)
    assert probs == [] and state == "complete"
    assert watch.status_is_complete(doc) is True
    # Status wrapper detects the completed state (done_marker=true).
    wrapper = tmp_path / "status_scale_protocol_s2_126m.py"
    wrapper.write_text(builder.STATUS_TEMPLATE.format(
        name="status_scale_protocol_s2_126m.py", phase_arg="s2_126m",
        workspace="/workspace/scale126m"), encoding="utf-8")
    ws = tmp_path / "fake_ws"
    ws.mkdir()
    (ws / "status_s2_126m.json").write_text(
        json.dumps(doc), encoding="utf-8")
    st = subprocess.run(
        [sys.executable, str(wrapper), "--workspace", str(ws)],
        capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert st.returncode == 0
    stdoc = json.loads(st.stdout)
    assert stdoc["done_marker"] is True and stdoc["failed_marker"] is False
    # Failed transition is authoritative over stale evaluating/training extra.
    cb("failed", {"stage": "run", "error": "boom"})
    docf = json.loads(status_s2.read_text(encoding="utf-8"))
    assert docf["state"] == "failed"
    assert watch.status_is_complete(docf) is False
    probs_f, state_f = watch.validate_status_doc(docf, "s2_126m", cfg_s2)
    assert probs_f == [] and state_f == "failed"

    # S1 grouped lifecycle (lr002 then lr001 -> x -> complete).
    status_s1 = tmp_path / "status_s1.json"
    base_s1 = {
        "phase_key": "s1", "phase_keys": ["s1_lr002", "s1_lr001"],
        "name": cfg_s1["name"], "seed": cfg_s1["seed"],
        "pod_launched_by_runner": False,
    }
    cb1 = runner._default_status_cb(status_s1, base_s1)
    cb1("preflight", {"stage": "preflight"})
    cb1("preflight", {"stage": "corpus_verified", "corpus_verified": True,
                      "free_disk_gb": 50.0})
    for arm in ("s1_lr002", "s1_lr001"):
        cb1("training", {"state": "training", "current_arm": arm,
                         "arms_completed": ["s1_lr002"] if arm == "s1_lr001" else []})
        assert json.loads(status_s1.read_text())["state"] == "training"
        cb1("evaluating", {"state": "evaluating"})
        assert json.loads(status_s1.read_text())["state"] == "evaluating"
    cb1("complete", {"stage": "complete", "completed_runs": 2,
                     "summary_path": "artifacts/s1/summary.json",
                     "decision": {"status": "SELECT_LR002", "selected_muon_lr": 0.02}})
    doc1 = json.loads(status_s1.read_text(encoding="utf-8"))
    assert doc1["state"] == "complete" and doc1["stage"] == "complete"
    probs1, state1 = watch.validate_status_doc(doc1, "s1", cfg_s1)
    assert probs1 == [] and state1 == "complete"
    assert watch.status_is_complete(doc1) is True


# ---------------------------------------------------------------------------
# 14. watcher pod-info BOM/direct/list, pod_info_error cleanup fail-closed
# ---------------------------------------------------------------------------
def test_pod_info_bom_shapes_and_pod_info_error_cleanup(tmp_path, monkeypatch):
    import scale_protocol_watch as watch
    pod = {"name": "atomzero-scale126m-s1", "id": 123, "huid": "h123",
           "ip": "1.2.3.4", "ports": {"22": {"host": 2222}},
           "price_per_hour": 0.3}
    payloads = {
        "bom_wrapper": b"\xef\xbb\xbf" + json.dumps({"pod": pod}).encode("utf-8"),
        "bom_direct": b"\xef\xbb\xbf" + json.dumps(pod).encode("utf-8"),
        "plain_wrapper": json.dumps({"pod": pod}).encode("utf-8"),
        "plain_direct": json.dumps(pod).encode("utf-8"),
        "single_list": json.dumps([pod]).encode("utf-8"),
    }
    for label, raw in payloads.items():
        p = tmp_path / f"{label}.json"
        p.write_bytes(raw)
        info = watch.load_pod_info(p)
        assert info["name"] == pod["name"]
        assert info["pod_id"] == "123" and info["huid"] == "h123"
        assert info["ip"] == "1.2.3.4" and info["port"] == 2222
        assert info["price_per_hour"] == 0.3
    # Fail closed on malformed/ambiguous shapes.
    for label, raw in {
        "bad_json": b"{not json",
        "wrapper_non_dict": json.dumps({"pod": [1, 2]}).encode(),
        "multi_list": json.dumps([pod, pod]).encode(),
        "no_ssh": json.dumps({"name": "x", "id": 1, "ip": "1.2.3.4",
                              "ports": {}}).encode(),
    }.items():
        p = tmp_path / f"bad_{label}.json"
        p.write_bytes(raw)
        with pytest.raises(ValueError):
            watch.load_pod_info(p)
    with pytest.raises(ValueError):
        watch.load_pod_info(tmp_path / "missing.json")

    # pod_info_error cleanup: unique frozen-name pod is removed + verified.
    calls = {"rm": []}
    state = {"pods": [{"id": "p1", "huid": "h1", "name": "atomzero-scale126m-s2-63m"}]}

    class _R:
        def __init__(self, rc=0, out="removed"):
            self.returncode = rc
            self.stdout = out
            self.stderr = ""

    def fake_ps(lium_bin, timeout=40):
        return list(state["pods"]), "fake_ps"

    def fake_run(cmd, timeout=120):
        calls["rm"].append(cmd)
        if "rm" in cmd:
            state["pods"] = []
            return _R(0, "removed")
        return _R(0, "")

    monkeypatch.setattr(watch, "pod_status", fake_ps)
    monkeypatch.setattr(watch, "run_cmd", fake_run)
    res = watch.best_effort_pod_info_cleanup("lium", "atomzero-scale126m-s2-63m")
    assert res["matched_unique_pod"] is True
    assert res["attempted"] is True and res["removed_verified"] is True
    assert any(c[0] == "lium" and "rm" in c and "h1" in c for c in calls["rm"])
    # Absent pod: no rm, warning.
    state["pods"] = []
    calls["rm"].clear()
    res_abs = watch.best_effort_pod_info_cleanup("lium", "atomzero-scale126m-s2-63m")
    assert res_abs["attempted"] is False and calls["rm"] == []
    assert "no unique pod" in res_abs["warning"]
    assert res_abs["pod_state"]["lium_ps_absent"] is True
    # Ambiguous duplicate name: do not touch any pod.
    state["pods"] = [
        {"id": "p1", "huid": "h1", "name": "atomzero-scale126m-s2-126m"},
        {"id": "p2", "huid": "h2", "name": "atomzero-scale126m-s2-126m"},
    ]
    calls["rm"].clear()
    res_amb = watch.best_effort_pod_info_cleanup("lium", "atomzero-scale126m-s2-126m")
    assert res_amb["attempted"] is False and calls["rm"] == []
    assert "ambiguous" in res_amb["warning"]

    # Watcher main on unreadable pod-info: writes failed receipt and cleans
    # up the unique frozen-name orphan pod fail-closed.
    state["pods"] = [{"id": "p9", "huid": "h9", "name": "atomzero-scale126m-s2-63m"}]
    calls["rm"].clear()
    out_dir = tmp_path / "watch_pod_info_error"
    rc = watch.main(["--phase", "s2_63m",
                     "--pod-info", str(tmp_path / "does_not_exist.json"),
                     "--out-dir", str(out_dir), "--lium-bin", "lium"])
    assert rc == 1
    receipt = json.loads((out_dir / "receipts" / "s2_63m_receipt.json").read_text())
    assert receipt["status"] == "failed"
    assert receipt["reason"] == "pod_info_error"
    assert receipt["pod_info_cleanup"]["matched_unique_pod"] is True
    assert receipt["pod_info_cleanup"]["removed_verified"] is True
    assert receipt["pod_removed_verified"] is True
    assert any("h9" in c for c in calls["rm"])


# ---------------------------------------------------------------------------
# 15. S4 checkpoint handoff tar + runner staging + fail-closed binding
# ---------------------------------------------------------------------------
def test_s4_handoff_tar_launch_flow_and_resume_binding(tmp_path):
    import build_scale_protocol_bundle as builder
    import scale_protocol_runner as runner
    configs = aggregate.load_all_configs(ROOT)
    cfg_s4 = configs["s4_126m"]
    out = tmp_path / "bundle"
    base_tar = tmp_path / "bundle.tar"
    bundle_res = builder.build_bundle(ROOT, out, base_tar)
    s2 = _write_s2_handoff(tmp_path / "s2_artifacts", phase="s2_126m", muon_lr=0.02)
    handoff_tar = tmp_path / "s4_handoff.tar"
    handoff = builder.build_s4_handoff_tar(
        bundle_tar=base_tar, checkpoint=s2["model"],
        checkpoint_meta=s2["meta_path"], out_tar=handoff_tar,
        expected_from_phase="s2_126m",
        expected_bundle_sha256=bundle_res["tar_sha256"])
    assert handoff["from_phase"] == "s2_126m"
    assert handoff["checkpoint_step"] == 19317
    assert handoff["checkpoint_sha256"] == s2["sha256"]
    assert handoff["base_bundle_sha256"] == bundle_res["tar_sha256"]
    assert _sha256(handoff_tar) == handoff["handoff_tar_sha256"]
    assert handoff_tar.stat().st_size == handoff["handoff_tar_bytes"]
    # Deterministic rebuild of the handoff tar.
    handoff2 = tmp_path / "s4_handoff2.tar"
    h2 = builder.build_s4_handoff_tar(
        bundle_tar=base_tar, checkpoint=s2["model"],
        checkpoint_meta=s2["meta_path"], out_tar=handoff2,
        expected_from_phase="s2_126m",
        expected_bundle_sha256=bundle_res["tar_sha256"])
    assert h2["handoff_tar_sha256"] == handoff["handoff_tar_sha256"]
    assert handoff_tar.read_bytes() == handoff2.read_bytes()
    # CLI handoff builder executable (same command as PREREG §7 step 5).
    cli_tar = tmp_path / "s4_handoff_cli.tar"
    cli_meta = tmp_path / "s4_handoff_cli_meta.json"
    cli = subprocess.run(
        [sys.executable, str(ROOT / "research" / "build_scale_protocol_bundle.py"),
         "--s4-handoff-tar", str(cli_tar), "--bundle-tar", str(base_tar),
         "--expected-bundle-sha256", bundle_res["tar_sha256"],
         "--checkpoint", str(s2["model"]),
         "--checkpoint-meta", str(s2["meta_path"]),
         "--s4-from-phase", "s2_126m", "--handoff-meta-out", str(cli_meta)],
        cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8",
        timeout=120)
    assert cli.returncode == 0, cli.stdout + cli.stderr
    cli_res = json.loads(cli_meta.read_text(encoding="utf-8"))
    assert cli_tar.is_file() and cli_res["from_phase"] == "s2_126m"
    assert cli_res["checkpoint_sha256"] == s2["sha256"]
    cli_bad = subprocess.run(
        [sys.executable, str(ROOT / "research" / "build_scale_protocol_bundle.py"),
         "--s4-handoff-tar", str(tmp_path / "bad_cli.tar"),
         "--bundle-tar", str(base_tar), "--checkpoint", str(s2["model"]),
         "--checkpoint-meta", str(s2["meta_path"]),
         "--s4-from-phase", "s2_126m_lr001"],
        cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8",
        timeout=120)
    assert cli_bad.returncode == 2
    assert json.loads(cli_bad.stdout)["ok"] is False
    # Extract handoff tar; launch extraction leaves READY; check_env passes.
    ex = tmp_path / "s4_extracted"
    _extract_tar_safe(handoff_tar, ex)
    assert (ex / "checkpoints" / "resume" / "model.pt").is_file()
    assert (ex / "checkpoints" / "resume" / "checkpoint_meta.json").is_file()
    (ex / "READY").write_text("", encoding="utf-8")
    res = _run_check_env(ex, "s4_126m")
    assert res.returncode == 0, res.stdout[-4000:] + res.stderr[-2000:]
    rep = json.loads(res.stdout)
    assert rep["ok"] is True
    assert rep["resume_checkpoint"]["present"] is True
    assert rep["resume_checkpoint"]["ok"] is True
    assert rep["resume_checkpoint"]["checkpoint_step"] == 19317
    # Non-S4 phase does not allow the resume pair as extras.
    res_s1 = _run_check_env(ex, "s1")
    assert res_s1.returncode == 2
    # Tampered preplaced checkpoint fails check_env fast (sha mismatch).
    ex_bad = tmp_path / "s4_extracted_bad"
    _extract_tar_safe(handoff_tar, ex_bad)
    p = ex_bad / "checkpoints" / "resume" / "model.pt"
    p.write_bytes(p.read_bytes() + b"\x00")
    bad_res = _run_check_env(ex_bad, "s4_126m")
    assert bad_res.returncode == 2
    assert any("resume checkpoint" in e for e in json.loads(bad_res.stdout)["errors"])
    # Unknown extra remains rejected in S4 launch.
    ex_extra = tmp_path / "s4_extra"
    _extract_tar_safe(handoff_tar, ex_extra)
    (ex_extra / "extra.txt").write_text("x", encoding="utf-8")
    extra_res = _run_check_env(ex_extra, "s4_126m")
    assert extra_res.returncode == 2
    # Handoff builder fail-closed cases.
    bad_cases = []
    # wrong source phase
    s3 = _write_s2_handoff(tmp_path / "s3_meta", phase="s3_126m", muon_lr=0.02)
    bad_cases.append(dict(checkpoint=s3["model"],
                          checkpoint_meta=s3["meta_path"], out_tar=tmp_path / "x1.tar"))
    # wrong meta step
    s2_badstep = _write_s2_handoff(tmp_path / "s2_badstep", phase="s2_126m",
                                   step=19817, total_steps=19317, muon_lr=0.02)
    bad_cases.append(dict(checkpoint=s2_badstep["model"],
                          checkpoint_meta=s2_badstep["meta_path"],
                          out_tar=tmp_path / "x2.tar"))
    # missing meta path
    bad_cases.append(dict(checkpoint=s2["model"],
                          checkpoint_meta=tmp_path / "missing_meta.json",
                          out_tar=tmp_path / "x3.tar"))
    # expected_from_phase mismatch
    bad_cases.append(dict(checkpoint=s2["model"], checkpoint_meta=s2["meta_path"],
                          out_tar=tmp_path / "x4.tar",
                          expected_from_phase="s2_126m_lr001"))
    # expected bundle sha mismatch
    bad_cases.append(dict(checkpoint=s2["model"], checkpoint_meta=s2["meta_path"],
                          out_tar=tmp_path / "x5.tar",
                          expected_bundle_sha256="0" * 64))
    # tampered checkpoint bytes vs meta sha
    bad_ckpt = tmp_path / "s2_tampered_model.pt"
    bad_ckpt.write_bytes(s2["model"].read_bytes() + b"\x00")
    bad_cases.append(dict(checkpoint=bad_ckpt, checkpoint_meta=s2["meta_path"],
                          out_tar=tmp_path / "x6.tar"))
    for kwargs in bad_cases:
        with pytest.raises(RuntimeError):
            builder.build_s4_handoff_tar(bundle_tar=base_tar, **kwargs)
    # S4 lr001 handoff path validates against s2_126m_lr001 meta/recipe.
    s2_lr001 = _write_s2_handoff(tmp_path / "s2_lr001", phase="s2_126m_lr001",
                                 muon_lr=0.01)
    h_lr001 = builder.build_s4_handoff_tar(
        bundle_tar=base_tar, checkpoint=s2_lr001["model"],
        checkpoint_meta=s2_lr001["meta_path"],
        out_tar=tmp_path / "s4_lr001_handoff.tar",
        expected_from_phase="s2_126m_lr001")
    assert h_lr001["from_phase"] == "s2_126m_lr001"
    with pytest.raises(RuntimeError):
        builder.build_s4_handoff_tar(
            bundle_tar=base_tar, checkpoint=s2_lr001["model"],
            checkpoint_meta=s2_lr001["meta_path"],
            out_tar=tmp_path / "x7.tar", expected_from_phase="s2_126m")

    # Runner staging: valid origin + meta copied and provenance recorded.
    ws = tmp_path / "s4_ws"
    origin_dir = ws / "checkpoints" / "resume"
    origin_dir.mkdir(parents=True)
    (origin_dir / "model.pt").write_bytes(s2["model"].read_bytes())
    (origin_dir / "checkpoint_meta.json").write_bytes(s2["meta_path"].read_bytes())
    out_dir = ws / "checkpoints" / "s4_126m"
    info = runner._stage_resume_checkpoint(cfg_s4, ws, out_dir, None)
    assert info["resume_source"] == "s2_origin"
    assert info["origin_sha256"] == s2["sha256"] == info["sha256"]
    assert (out_dir / "model.pt").is_file()
    assert (out_dir / "resume_origin.json").is_file()
    # Idempotent re-validation of the staged copy.
    info2 = runner._stage_resume_checkpoint(cfg_s4, ws, out_dir, None)
    assert info2["resume_source"] == "s2_origin"
    assert info2["origin_sha256"] == s2["sha256"]
    # _inspect_preplaced_resume_checkpoint mirrors strict validation.
    insp = runner._inspect_preplaced_resume_checkpoint(cfg_s4, ws)
    assert insp["present"] is True and insp["ok"] is True
    empty_ws = tmp_path / "s4_ws_empty"
    assert runner._inspect_preplaced_resume_checkpoint(cfg_s4, empty_ws)["ok"] is None
    # Missing meta -> fail closed.
    ws_nometa = tmp_path / "s4_nometa"
    (ws_nometa / "checkpoints" / "resume").mkdir(parents=True)
    (ws_nometa / "checkpoints" / "resume" / "model.pt").write_bytes(
        s2["model"].read_bytes())
    with pytest.raises(RuntimeError, match="checkpoint_meta"):
        runner._stage_resume_checkpoint(cfg_s4, ws_nometa,
                                        ws_nometa / "checkpoints" / "s4_126m", None)
    # Meta sha mismatch -> fail closed.
    ws_badsha = tmp_path / "s4_badsha"
    (ws_badsha / "checkpoints" / "resume").mkdir(parents=True)
    (ws_badsha / "checkpoints" / "resume" / "model.pt").write_bytes(
        s2["model"].read_bytes())
    bad_meta = dict(s2["meta"])
    bad_meta["sha256"] = "0" * 64
    (ws_badsha / "checkpoints" / "resume" / "checkpoint_meta.json").write_text(
        json.dumps(bad_meta), encoding="utf-8")
    with pytest.raises(RuntimeError):
        runner._stage_resume_checkpoint(cfg_s4, ws_badsha,
                                        ws_badsha / "checkpoints" / "s4_126m", None)
    # Wrong optimizer recipe in meta (lr001 meta against lr002 config).
    ws_badopt = tmp_path / "s4_badopt"
    (ws_badopt / "checkpoints" / "resume").mkdir(parents=True)
    (ws_badopt / "checkpoints" / "resume" / "model.pt").write_bytes(
        s2_lr001["model"].read_bytes())
    (ws_badopt / "checkpoints" / "resume" / "checkpoint_meta.json").write_bytes(
        s2_lr001["meta_path"].read_bytes())
    with pytest.raises(RuntimeError):
        runner._stage_resume_checkpoint(cfg_s4, ws_badopt,
                                        ws_badopt / "checkpoints" / "s4_126m", None)
    # Missing live optimizer state in actual checkpoint -> fail closed.
    ws_nolive = tmp_path / "s4_nolive"
    (ws_nolive / "checkpoints" / "resume").mkdir(parents=True)
    s2_nolive = _write_s2_handoff(tmp_path / "s2_nolive", phase="s2_126m",
                                  muon_lr=0.02, with_live_optimizer=False)
    (ws_nolive / "checkpoints" / "resume" / "model.pt").write_bytes(
        s2_nolive["model"].read_bytes())
    (ws_nolive / "checkpoints" / "resume" / "checkpoint_meta.json").write_bytes(
        s2_nolive["meta_path"].read_bytes())
    with pytest.raises(RuntimeError, match="live"):
        runner._stage_resume_checkpoint(cfg_s4, ws_nolive,
                                        ws_nolive / "checkpoints" / "s4_126m", None)
    # Existing S4 intermediate checkpoint: accepted only with matching provenance.
    ws_int = tmp_path / "s4_intermediate"
    origin_int = ws_int / "checkpoints" / "resume"
    origin_int.mkdir(parents=True)
    (origin_int / "model.pt").write_bytes(s2["model"].read_bytes())
    (origin_int / "checkpoint_meta.json").write_bytes(s2["meta_path"].read_bytes())
    out_int = ws_int / "checkpoints" / "s4_126m"
    runner._stage_resume_checkpoint(cfg_s4, ws_int, out_int, None)
    mid = _write_s2_handoff(tmp_path / "s4_mid", phase="s4_126m",
                            step=20000, total_steps=45777,
                            seen=20000 * schema.TOKENS_PER_STEP,
                            muon_lr=0.02)
    (out_int / "model.pt").write_bytes(mid["model"].read_bytes())
    info_int = runner._stage_resume_checkpoint(cfg_s4, ws_int, out_int, None)
    assert info_int["resume_source"] == "s4_intermediate"
    assert info_int["step"] == 20000
    assert info_int["origin_sha256"] == s2["sha256"]
    # Unbound existing S4 checkpoint without resume_origin.json -> fail closed.
    (out_int / "resume_origin.json").unlink()
    with pytest.raises(RuntimeError, match="resume_origin"):
        runner._stage_resume_checkpoint(cfg_s4, ws_int, out_int, None)


# ---------------------------------------------------------------------------
# 16. PREREG launch checklist dirs/cleanup/S4 handoff docs consistent
# ---------------------------------------------------------------------------
def test_prereg_launch_checklist_dirs_cleanup_and_s4_handoff():
    text = (ROOT / "docs" / "SCALE_PROTOCOL_PREREG.md").read_text(encoding="utf-8")
    assert "Remove-FailedPod" in text
    assert "lium rm --name-only" in text
    for watch_name, info in (
        ("s1", "lium_up_s1.json"),
        ("s2", "lium_up_s2_63m.json"),
        ("s2", "lium_up_s2_126m.json"),
        ("s3", "lium_up_s3_63m.json"),
        ("s3", "lium_up_s3_126m.json"),
        ("s4", "lium_up_s4_126m.json"),
    ):
        watchdog_dir = f"$WATCH\\{watch_name}"
        mkdir_cmd = f'New-Item -ItemType Directory -Force -Path "{watchdog_dir}"'
        assert mkdir_cmd in text
        first_mkdir = text.index(mkdir_cmd)
        first_info = text.index(f'-InfoPath "{watchdog_dir}\\{info}"')
        assert first_mkdir < first_info
        assert f'Test-Path "{watchdog_dir}\\{info}"' in text
    assert "--s4-handoff-tar" in text
    assert "-TarPath $TAR_S4" in text
    assert 'checkpoints\\s2_126m\\model.pt' in text
    assert 'checkpoints\\s2_126m\\checkpoint_meta.json' in text
    assert "rm -f" in text and "READY" in text
    assert "s4_baseline_artifacts_missing" in text or "NO-DATA" in text
    # §7 S4 watcher still points at S2 baseline artifacts root.
    assert '--baseline-phase s2_126m --baseline-artifacts-root "$WATCH\\s2\\archive\\artifacts"' in text
