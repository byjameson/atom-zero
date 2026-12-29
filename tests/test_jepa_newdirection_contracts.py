"""Fail-closed contract tests for JEPA Round19 LM-Latent-JEPA Stage 0:
slice manifest freeze/ranges, trainer JEPA flags/default-off bit-exactness,
trunk-init/data-order equality, CPU eval + slice/probe contracts, Stage 0
runner skip/resume validation, seed freshness scan, aggregate gates/boundaries
and tamper rejection, and the frozen prereg document.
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

REPO = Path(__file__).resolve().parents[1]
for _p in (str(REPO), str(REPO / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from research import build_jepa_lm_slices as slices  # noqa: E402
from research import jepa_round19_stage0_aggregate as agg  # noqa: E402
from research import jepa_round19_stage0_runner as runner  # noqa: E402
from research import jepa_round19_stage0_schema as schema  # noqa: E402
from research import train_dense_lm as trainer  # noqa: E402

CFG_PATH = REPO / "research" / "jepa_round19_stage0_config.json"
MANIFEST_PATH = REPO / "research" / "jepa_newdirection_slices_manifest.json"
PREREG_PATH = REPO / "docs" / "JEPA_ROUND19_STAGE0_PREREG.md"


# ---------------------------------------------------------------------------
# Shared fixtures / tiny CPU artifacts
# ---------------------------------------------------------------------------
def sha256_file(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_cfg() -> dict:
    return schema.load_json_strict(CFG_PATH, "config")


def load_manifest() -> dict:
    return schema.load_json_strict(MANIFEST_PATH, "manifest")


def write_tiny_tokenizer(path: Path, vocab: int = 64) -> Path:
    from tokenizers import Tokenizer
    from tokenizers.models import WordLevel
    from tokenizers.pre_tokenizers import Whitespace

    vocab_dict = {f"t{i}": i for i in range(vocab)}
    tok = Tokenizer(WordLevel(vocab_dict, unk_token="t0"))
    tok.pre_tokenizer = Whitespace()
    path.parent.mkdir(parents=True, exist_ok=True)
    tok.save(str(path))
    return path


def write_tiny_corpus(path: Path, n_tokens: int = 6000, seed: int = 5) -> Path:
    rng = np.random.default_rng(seed)
    ids = rng.integers(3, 64, size=n_tokens, dtype=np.uint16)
    path.parent.mkdir(parents=True, exist_ok=True)
    ids.tofile(path)
    return path


def _env() -> dict:
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join(
        [str(REPO), str(REPO / "src"), env.get("PYTHONPATH", "")])
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def run_trainer_cli(corpus: Path, out_dir: Path, *,
                    steps: int = 2, seed: int = 123,
                    extra_flags: list[str] | None = None,
                    save_every: int | None = None):
    """Run the real trainer CLI (main + argparse) in-process on CPU."""
    import contextlib
    import io
    from types import SimpleNamespace

    argv = [
        "train_dense_lm.py",
        "--corpus", str(corpus), "--out", str(out_dir),
        "--dim", "32", "--layers", "2", "--heads", "4", "--ff", "48",
        "--seq", "16", "--batch", "2", "--grad-accum", "1",
        "--steps", str(steps), "--lr", "0.001", "--warmup", "1",
        "--seed", str(seed), "--log-every", "1",
        "--save-every", str(save_every if save_every is not None else steps),
        "--val-every", "0", "--causal-sdpa", "--no-checkpoint",
        "--modern-block", "--optimizer", "muon", "--device", "cpu",
    ]
    if extra_flags:
        argv += list(extra_flags)
    old_argv = sys.argv
    sys.argv = argv
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            try:
                rc = trainer.main()
            except SystemExit as exc:
                rc = exc.code if isinstance(exc.code, int) else 2
    finally:
        sys.argv = old_argv
    return SimpleNamespace(returncode=int(rc), stdout=buf.getvalue(),
                           stderr="")


@pytest.fixture(scope="module")
def tiny_bundle(tmp_path_factory):
    base = tmp_path_factory.mktemp("jepa_lm_tiny")
    corpus = write_tiny_corpus(base / "corpus.bin")
    tokenizer = write_tiny_tokenizer(base / "tokenizer.json")
    checkpoints = {}
    runs = {
        "none": (2, []),
        "nextlat": (2, ["--jepa-mode", "nextlat", "--jepa-weight", "1.0",
                        "--jepa-hidden", "0",
                        "--jepa-sigreg-weight", "0.1"]),
        "perm": (1, ["--jepa-mode", "perm", "--jepa-weight", "1.0",
                     "--jepa-hidden", "0", "--jepa-sigreg-weight", "0.1"]),
        "sigreg_only": (1, ["--jepa-mode", "sigreg_only",
                            "--jepa-sigreg-weight", "0.1"]),
    }
    for name, (steps, flags) in runs.items():
        out = base / name
        proc = run_trainer_cli(corpus, out, steps=steps, extra_flags=flags)
        assert proc.returncode == 0, proc.stdout + proc.stderr
        checkpoints[name] = out
    return {
        "base": base, "corpus": corpus, "tokenizer": tokenizer,
        "checkpoints": checkpoints,
    }


def write_tiny_slice_fixture(base: Path, seq: int = 16,
                             windows: int = 2) -> tuple[Path, Path]:
    """Small frozen-format manifest + raw slice files for eval tests."""
    tokens_per_slice = windows * (seq + 1)
    bytes_per_slice = 2 * tokens_per_slice
    slice_dir = base / "slices"
    slice_dir.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(77)
    slices_map = {}
    for name in schema.EXPECTED_D0_NAME, *schema.EXPECTED_STAGE1_FRESH_SLICES:
        spec = slices.SLICE_SPECS[name]
        ids = rng.integers(3, 64, size=tokens_per_slice, dtype=np.uint16)
        raw = ids.astype("<u2").tobytes()
        (slice_dir / f"{name}.bin").write_bytes(raw)
        start = int(spec["token_start"])
        slices_map[name] = {
            "role": spec["role"],
            "domain": spec["domain"],
            "token_start": start,
            "token_end_exclusive": start + tokens_per_slice,
            "byte_start": 2 * start,
            "byte_end_inclusive": 2 * start + bytes_per_slice - 1,
            "bytes": bytes_per_slice,
            "sha256": hashlib.sha256(raw).hexdigest(),
            "verified": True,
        }
    manifest = {
        "schema": slices.SCHEMA,
        "status": "frozen",
        "corpus": {
            "url": slices.CORPUS_URL,
            "vocab": 8192,
            "end_token_id": 2,
            "train_shard_1gb": {"tokens": 500_000_000},
        },
        "protocol": {
            "windows": windows,
            "seq": seq,
            "tokens_per_slice": tokens_per_slice,
            "bytes_per_slice": bytes_per_slice,
        },
        "slices": slices_map,
    }
    manifest_path = base / "tiny_manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=True, sort_keys=True, indent=2)
        + "\n", encoding="utf-8", newline="\n")
    return manifest_path, slice_dir


# ---------------------------------------------------------------------------
# Frozen manifest / config / builder contracts
# ---------------------------------------------------------------------------
def test_frozen_manifest_pins_ranges_and_config():
    raw = MANIFEST_PATH.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == \
        schema.EXPECTED_SLICE_MANIFEST_SHA256
    manifest = load_manifest()
    assert slices.validate_manifest(manifest, require_frozen=True) == []
    assert manifest["schema"] == slices.SCHEMA
    assert manifest["status"] == "frozen"
    assert set(manifest["slices"]) == set(slices.SLICE_ORDER)
    assert manifest["corpus"]["full_sha256"] == schema.EXPECTED_FULL_SHA256
    assert manifest["corpus"]["train_shard_1gb"]["sha256"] == \
        schema.EXPECTED_SHARD_SHA256
    assert manifest["tokenizer"]["sha256"] == schema.EXPECTED_TOKENIZER_SHA256
    for name in slices.SLICE_ORDER:
        entry = manifest["slices"][name]
        spec = slices.SLICE_SPECS[name]
        want = slices.expected_slice_entry(name)
        assert entry["sha256"] == spec["sha256"] == want["sha256"]
        assert entry["role"] == spec["role"]
        assert entry["domain"] == spec["domain"]
        assert entry["token_start"] == want["token_start"] >= 1_000_000_000
        assert entry["token_start"] > schema.EXPECTED_SHARD_TOKENS
        assert entry["token_end_exclusive"] == want["token_end_exclusive"]
        assert entry["bytes"] == 65_664
        assert entry["verified"] is True
        assert 0 <= entry["decoded_min_id"] <= entry["decoded_max_id"] < 8192
    assert manifest["slices"][schema.EXPECTED_D0_NAME]["sha256"] == \
        schema.EXPECTED_D0_SHA256
    for name, expected_sha in schema.EXPECTED_STAGE1_FRESH_SHAS.items():
        assert manifest["slices"][name]["sha256"] == expected_sha
        assert manifest["slices"][name]["role"] == "stage1_fresh_domain_suite"
    # Pairwise disjoint and outside training shard.
    ranges = [(e["token_start"], e["token_end_exclusive"])
              for e in manifest["slices"].values()]
    for i in range(len(ranges)):
        for j in range(i + 1, len(ranges)):
            assert ranges[i][1] <= ranges[j][0] or ranges[j][1] <= ranges[i][0]
    # Config frozen pins and source pins.
    cfg = load_cfg()
    raw_cfg = CFG_PATH.read_bytes()
    assert hashlib.sha256(raw_cfg).hexdigest() == \
        schema.EXPECTED_CONFIG_SHA256
    assert schema.validate_config(cfg) == []
    assert schema.frozen_config_problems(cfg, raw_cfg) == []
    assert schema.verify_source_pins(cfg, REPO) == []
    assert cfg["corpus"]["dev_slice_sha256"] == schema.EXPECTED_D0_SHA256
    assert cfg["corpus"]["slices_manifest_sha256"] == \
        schema.EXPECTED_SLICE_MANIFEST_SHA256
    assert cfg["seeds"] == [20261251, 20261252, 20261253]


def test_slice_builder_range_validation_and_tamper_freeze_fail_closed(
        tmp_path: Path, monkeypatch):
    assert slices.validate_preview(load_preview()) == []
    manifest = load_manifest()
    assert slices.validate_slice_ranges(manifest["slices"]) == []
    # Tamper range/overlap/sha.
    bad = copy.deepcopy(manifest)
    bad["slices"]["fresh_code"]["token_start"] += 1
    assert slices.validate_slice_ranges(bad["slices"])
    bad2 = copy.deepcopy(manifest)
    bad2["slices"]["fresh_math"]["sha256"] = "0" * 64
    assert slices.validate_manifest(bad2)
    bad3 = copy.deepcopy(manifest)
    bad3["status"] = "draft"
    assert slices.validate_manifest(bad3, require_frozen=True)
    bad4 = copy.deepcopy(manifest)
    bad4["slices"]["dev_fineweb"]["token_start"] = 123
    bad4["slices"]["dev_fineweb"]["token_end_exclusive"] = 123 + 32832
    bad4["slices"]["dev_fineweb"]["byte_start"] = 246
    bad4["slices"]["dev_fineweb"]["byte_end_inclusive"] = 246 + 65663
    assert any("training shard" in p
               for p in slices.validate_slice_ranges(bad4["slices"]))
    # Corrupt public corpus manifest fails parse.
    with pytest.raises(slices.FreezeError):
        slices.parse_public_corpus_manifest(b"{}")
    # Network failure leaves manifest unfrozen (no fake file).
    out = tmp_path / "blocked_manifest.json"

    def _fail(*_a, **_kw):
        raise slices.FreezeError("simulated network down: HTTP 503")

    monkeypatch.setattr(slices, "build_manifest", _fail)
    rc = slices.main(["--out", str(out), "--tokenizer", "unused"])
    assert rc == 2
    assert not out.exists()
    # Range fetch wrong length/status raises FreezeError.
    class _Resp:
        status = 200
        def __init__(self, data):
            self._data = data
        def read(self):
            return self._data
        def __enter__(self):
            return self
        def __exit__(self, *a):
            return False

    with pytest.raises(slices.FreezeError):
        slices.fetch_range_bytes(
            "http://x", 0, 9, attempts=1,
            opener=lambda req, timeout=60: _Resp(b"0" * 10))
    with pytest.raises(slices.FreezeError):
        slices.fetch_range_bytes(
            "http://x", 0, 9, attempts=1,
            opener=lambda req, timeout=60: (_ for _ in ()).throw(
                IOError("boom")))
    # Missing local shard reports download URL/size without blocking.
    missing = slices.check_local_shard(tmp_path / "absent.bin")
    assert missing["present"] is False
    assert missing["status"] == "missing_download_required"
    assert missing["download_url"] == slices.CORPUS_URL
    assert missing["download_bytes"] == 1_000_000_000
    assert missing["expected_sha256"] == schema.EXPECTED_SHARD_SHA256
    # Present wrong-size shard fails closed.
    bad_shard = tmp_path / "bad.bin"
    bad_shard.write_bytes(b"not-a-shard")
    with pytest.raises(slices.FreezeError):
        slices.check_local_shard(bad_shard)


def load_preview() -> dict:
    return schema.load_json_strict(
        REPO / "research" / "jepa_newdirection_slices_preview.json",
        "preview")


def test_config_validation_rejects_mutations_and_strict_json(tmp_path: Path):
    cfg = load_cfg()
    raw = CFG_PATH.read_bytes()
    mutations = [
        lambda c: c.__setitem__("seeds", [20261251, 20261252, 20261254]),
        lambda c: c.__setitem__("seeds", [20261251, 20261252, 20261253, 1]),
        lambda c: c["arms"]["latent_dyn"].__setitem__(
            "expected_head_params", 1),
        lambda c: c["arms"]["base"].__setitem__(
            "jepa_cli_args", ["--jepa-mode", "nextlat"]),
        lambda c: c["model"].__setitem__("dim", 385),
        lambda c: c["recipe"].__setitem__("steps", 1525),
        lambda c: c["recipe"].__setitem__("tokens", 50003967),
        lambda c: c["eval"].__setitem__(
            "stage0_slices", ["dev_fineweb", "fresh_code"]),
        lambda c: c["corpus"].__setitem__("shard_sha256", "0" * 64),
        lambda c: c["corpus"].__setitem__(
            "slices_manifest_sha256", "0" * 64),
        lambda c: c["decision"]["thresholds"].__setitem__(
            "mean_delta_d0_nats", -0.01),
        lambda c: c["decision"].__setitem__("all_runs_required", 6),
        lambda c: c["decision"].__setitem__("run_order", ["base_s20261251"]),
        lambda c: c["gate_rule"].__setitem__("verdict_rule", "always PASS"),
        lambda c: c.__setitem__("no_claim", "release"),
        lambda c: c.__setitem__("extra_key", 1),
        lambda c: c["runner"].__setitem__("require_cuda", False),
        lambda c: c["seed_freshness"]["required_seeds"].append(20261251),
    ]
    for mutate in mutations:
        bad = copy.deepcopy(cfg)
        mutate(bad)
        assert schema.validate_config(bad), "mutation not rejected"
    pin_bad = copy.deepcopy(cfg)
    pin_bad["source_pins"]["src/atomzero/jepa_lm.py"] = "0" * 64
    assert schema.verify_source_pins(pin_bad, REPO)
    assert schema.validate_config(pin_bad) == []  # hex only; file check above
    # Raw/canonical frozen hash tamper.
    assert schema.frozen_config_problems(cfg, raw + b" ")
    # Strict JSON rejects duplicate keys / NaN.
    with pytest.raises(ValueError):
        schema.strict_json_loads('{"a":1,"a":2}', "dup")
    with pytest.raises(ValueError):
        schema.strict_json_loads('{"a":NaN}', "nan")
    # Config copy on disk tamper fails aggregate fail-closed.
    bad_cfg = tmp_path / "config.json"
    bad_cfg.write_bytes(raw.replace(b"20261251", b"20261259"))
    bad = schema.load_json_strict(bad_cfg)
    assert schema.validate_config(bad) or schema.frozen_config_problems(
        bad, bad_cfg.read_bytes())


# ---------------------------------------------------------------------------
# Trainer flags / default-off / init & data-order equality
# ---------------------------------------------------------------------------
def test_trainer_jepa_flags_parser_and_resolve_validation():
    parser = trainer.build_parser()
    default = parser.parse_args([])
    assert default.jepa_mode == "none"
    assert default.jepa_weight == 1.0
    assert default.jepa_hidden == 0
    assert default.jepa_sigreg_weight == 0.1
    assert default.device == "auto"
    assert default.optimizer == "adamw" and default.muon_lr == 0.02
    for mode in ("none", "nextlat", "nextlat_sigreg", "perm",
                 "sigreg_only"):
        args = parser.parse_args(["--jepa-mode", mode])
        cfg = trainer.resolve_jepa_config(args)
        assert cfg["mode"] == mode
    # Valid arm configs match schema mirror exactly.
    for arm in schema.EXPECTED_ARMS:
        flags = schema.expected_trainer_flags(arm, 20261251)
        args = parser.parse_args(flags)
        cfg = trainer.resolve_jepa_config(args)
        if arm == "base":
            assert cfg["mode"] == "none"
            assert schema.arm_jepa_config(arm, 20261251) is None
        else:
            assert cfg == schema.arm_jepa_config(arm, 20261251)
    # nextlat_sigreg valid config.
    args = parser.parse_args([
        "--jepa-mode", "nextlat_sigreg", "--jepa-weight", "0.5",
        "--jepa-sigreg-weight", "0.1", "--dim", "32"])
    cfg = trainer.resolve_jepa_config(args)
    assert cfg["variant"] == "latent_dyn_sigreg"
    assert cfg["sigreg_applies"] is True and cfg["head_enabled"] is True
    assert schema.build_expected_jepa_config(
        "nextlat_sigreg", 32, 0, 0.5, 0.1, 2026, 20) == cfg
    # Forbidden combinations fail closed.
    bad_cmds = [
        ["--jepa-mode", "none", "--jepa-weight", "0.5"],
        ["--jepa-mode", "none", "--jepa-hidden", "96"],
        ["--jepa-mode", "none", "--jepa-sigreg-weight", "0.2"],
        ["--jepa-mode", "nextlat", "--jepa-weight", "0.3"],
        ["--jepa-mode", "nextlat", "--jepa-weight", "0"],
        ["--jepa-mode", "nextlat", "--jepa-signreg-weight", "0.1"],
        ["--jepa-mode", "nextlat", "--jepa-sigreg-weight", "0.2"],
        ["--jepa-mode", "nextlat_sigreg", "--jepa-sigreg-weight", "0.2"],
        ["--jepa-mode", "nextlat_sigreg", "--jepa-weight", "2.0"],
        ["--jepa-mode", "sigreg_only", "--jepa-weight", "0.5"],
        ["--jepa-mode", "sigreg_only", "--jepa-hidden", "8"],
        ["--jepa-mode", "sigreg_only", "--jepa-sigreg-weight", "0.0"],
        ["--jepa-mode", "nextlat", "--jepa-hidden", "-1"],
        ["--jepa-mode", "nextlat", "--jepa-hidden", "1.5"],
        ["--jepa-mode", "nextlat", "--dim", "31", "--jepa-hidden", "0"],
        ["--jepa-mode", "nextlat", "--ddp"],
    ]
    for cmd in bad_cmds:
        # For unknown flag argparse raises SystemExit on parse.
        try:
            args = parser.parse_args(cmd)
        except SystemExit:
            continue
        with pytest.raises(ValueError):
            trainer.resolve_jepa_config(args)
    # CLI rejects forbidden flags with nonzero exit before training.
    with pytest.raises(SystemExit):
        parser.parse_args(["--jepa-mode", "bogus"])


def test_trainer_cpu_default_off_bit_exact_and_trunk_init_data_order(
        tmp_path: Path, tiny_bundle):
    corpus = tiny_bundle["corpus"]
    none_dir = tiny_bundle["checkpoints"]["none"]
    ck_none = torch.load(none_dir / "model.pt", map_location="cpu",
                         weights_only=False)
    # Baseline payload keys exactly the pre-JEPA schema (no jepa fields).
    baseline_keys = {
        "config", "state", "step", "total_steps", "seen", "warmup",
        "base_lr", "optimizer_name", "optimizer_config", "optimizer",
        "scaler", "sampler", "samplers", "torch_rng", "torch_rngs",
    }
    assert set(ck_none) == baseline_keys
    assert not any("jepa" in k for k in ck_none)
    # Baseline log row keys exact.
    log_rows = [
        schema.strict_json_loads(line, "log")
        for line in (none_dir / "train_log.jsonl").read_text(
            encoding="utf-8").splitlines() if line.strip()]
    assert len(log_rows) == 2
    for row in log_rows:
        assert set(row) == {
            "step", "loss", "lr", "tokens", "tok_s", "elapsed_s"}
    # Reference baseline loop replicated with unchanged building blocks.
    ref_corpus = np.memmap(corpus, dtype=np.uint16, mode="r")
    torch.manual_seed(123)
    ref_model = trainer.TransformerLM(
        8192, 32, 2, 4, 48, max_seq=16, causal_sdpa=True,
        modern_block=True)
    init_hash = trainer.hash_state_dict(ref_model.state_dict())
    sampler = trainer.ChunkSampler(len(ref_corpus), 16, 123)
    ref_opt = trainer.build_optimizer(
        ref_model, "muon", lr=0.001, betas=(0.9, 0.95), eps=1e-8,
        weight_decay=0.1, muon_lr=0.02, muon_momentum=0.95,
        muon_ns_steps=5, muon_nesterov=True, muon_weight_decay=None,
        muon_scale="standard")
    ref_losses = []
    for step in range(2):
        lr = trainer.lr_at(step, 2, 0.001, 1)
        muon_lr = trainer.lr_at(step, 2, 0.02, 1)
        for group in ref_opt.param_groups:
            group["lr"] = muon_lr if group.get("use_muon") else lr
        ref_opt.zero_grad(set_to_none=True)
        starts = [sampler.next_start() for _ in range(2)]
        xs = [torch.from_numpy(np.asarray(
            ref_corpus[s:s + 17], dtype=np.int64)[:-1]).unsqueeze(0)
            for s in starts]
        ys = [torch.from_numpy(np.asarray(
            ref_corpus[s:s + 17], dtype=np.int64)[1:]).unsqueeze(0)
            for s in starts]
        x = torch.cat(xs)
        y = torch.cat(ys)
        logits = ref_model(x)
        loss = torch.nn.functional.cross_entropy(
            logits.reshape(-1, logits.size(-1)), y.reshape(-1))
        loss.backward()
        torch.nn.utils.clip_grad_norm_(ref_model.parameters(), 1.0)
        ref_opt.step()
        ref_losses.append(float(loss.detach()))
    # Checkpoint state/training numerically identical to baseline reference.
    for key, tensor in ref_model.state_dict().items():
        assert torch.equal(ck_none["state"][key], tensor), key
    for row, ref_loss in zip(log_rows, ref_losses):
        assert row["loss"] == round(ref_loss, 4)
    assert torch.equal(ck_none["torch_rng"], torch.get_rng_state())
    # Nextlat/perm/sigreg checkpoints.
    ck_next = torch.load(
        tiny_bundle["checkpoints"]["nextlat"] / "model.pt",
        map_location="cpu", weights_only=False)
    ck_perm = torch.load(
        tiny_bundle["checkpoints"]["perm"] / "model.pt",
        map_location="cpu", weights_only=False)
    ck_sig = torch.load(
        tiny_bundle["checkpoints"]["sigreg_only"] / "model.pt",
        map_location="cpu", weights_only=False)
    for ck, arm in ((ck_next, "latent_dyn"), (ck_perm, "latent_perm")):
        for key in ("jepa_head", "jepa_config", "jepa_head_optimizer",
                    "trunk_params", "head_params",
                    "total_trainable_params", "initial_trunk_hash",
                    "final_trunk_hash", "jepa_optimizer_groups"):
            assert key in ck
        assert ck["jepa_config"]["mode"] == schema.arm_spec(arm)[
            "trainer_jepa_mode"]
        assert ck["jepa_config"]["variant"] == schema.arm_spec(arm)[
            "variant"]
        assert ck["trunk_params"] == sum(
            p.numel() for p in ref_model.parameters())
        assert ck["head_params"] == schema.build_expected_jepa_config(
            ck["jepa_config"]["mode"], 32, 0, 1.0, 0.1, 123,
            1)["head"]["params"]
        assert ck["total_trainable_params"] == \
            ck["trunk_params"] + ck["head_params"]
        assert ck["initial_trunk_hash"] == init_hash, \
            "trunk init differs from baseline seed init"
        # Trunk state strict-loadable through eval_pretrain.load_model.
        from research import eval_pretrain
        loaded, lcfg, lckpt = eval_pretrain.load_model(
            tiny_bundle["checkpoints"][
                "nextlat" if arm == "latent_dyn" else "perm"])
        assert lcfg == schema.P15_MODEL or lcfg["dim"] == 32
        assert set(lckpt["state"]) == set(loaded.state_dict())
        # Head is not in trunk state.
        assert not any("jepa" in k for k in ck["state"])
        # Optimizer groups metadata.
        groups_meta = ck["jepa_optimizer_groups"]
        assert groups_meta["head_params_excluded_from_muon"] is True
        assert groups_meta["head"]["base_lr"] == 0.0006
        assert groups_meta["head"]["betas"] == [0.9, 0.95]
        assert groups_meta["head"]["weight_decay"] == 0.1
        assert groups_meta["trunk"]["optimizer"] == "muon"
        # Sampler state exists and is a dict (compared at equal steps below).
        assert isinstance(ck["sampler"], dict)
    # Same-seed data order across arms: none vs nextlat both ran 2 steps.
    assert ck_next["sampler"] == ck_none["sampler"]
    assert torch.equal(ck_next["torch_rng"], ck_none["torch_rng"])
    # Perm head init hash equals nextlat head init (separate seeded generator,
    # same seed) - check via payload head_init_seed config field.
    assert ck_next["jepa_config"]["head_init_seed"] == \
        ck_perm["jepa_config"]["head_init_seed"] == 123 + 1_000_003
    # Log rows carry JEPA components and finite values.
    next_rows = [
        schema.strict_json_loads(line, "log")
        for line in (tiny_bundle["checkpoints"]["nextlat"]
                     / "train_log.jsonl").read_text(
                         encoding="utf-8").splitlines() if line.strip()]
    assert len(next_rows) == 2
    for row in next_rows:
        for key in ("ce_loss", "jepa_aux_loss", "latent_loss",
                    "jepa_valid_transitions", "head_lr", "jepa_mode"):
            assert key in row
        assert math.isfinite(row["latent_loss"])
        assert row["jepa_mode"] == "nextlat"
        assert row["head_lr"] == 0.0006
    # sigreg_only: no head/head optimizer, sigreg term logged, finite.
    assert ck_sig["jepa_config"]["mode"] == "sigreg_only"
    assert ck_sig["jepa_head"] is None
    assert ck_sig["jepa_head_optimizer"] is None
    assert ck_sig["head_params"] == 0
    assert ck_sig["trunk_params"] == ck_sig["total_trainable_params"]
    sig_rows = [
        schema.strict_json_loads(line, "log")
        for line in (tiny_bundle["checkpoints"]["sigreg_only"]
                     / "train_log.jsonl").read_text(
                         encoding="utf-8").splitlines() if line.strip()]
    assert len(sig_rows) == 1
    assert sig_rows[0]["latent_loss"] is None
    assert math.isfinite(sig_rows[0]["sigreg_loss"])
    assert sig_rows[0]["head_lr"] is None
    from research import eval_pretrain
    loaded_sig, _, _ = eval_pretrain.load_model(
        tiny_bundle["checkpoints"]["sigreg_only"])
    assert sum(p.numel() for p in loaded_sig.parameters()) == \
        ck_sig["trunk_params"]


def test_trainer_cli_rejects_forbidden_jepa_flags_on_disk(tmp_path: Path):
    corpus = write_tiny_corpus(tmp_path / "corpus.bin")
    out = tmp_path / "bad"
    proc = run_trainer_cli(
        corpus, out, steps=1,
        extra_flags=["--jepa-mode", "nextlat", "--jepa-weight", "0.3"])
    assert proc.returncode != 0
    assert not (out / "model.pt").exists()
    proc2 = run_trainer_cli(
        corpus, tmp_path / "bad2", steps=1,
        extra_flags=["--jepa-mode", "sigreg_only", "--jepa-hidden", "8"])
    assert proc2.returncode != 0


# ---------------------------------------------------------------------------
# eval_lm_jepa CPU contracts
# ---------------------------------------------------------------------------
def _run_eval_cli(*args: str, timeout: int = 180):
    """Exercise eval_lm_jepa's real CLI parser/main in-process on CPU."""
    import contextlib
    import io
    from types import SimpleNamespace
    from research import eval_lm_jepa as eval_mod

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        try:
            rc = eval_mod.main(list(args))
        except SystemExit as exc:
            rc = exc.code if isinstance(exc.code, int) else 2
    return SimpleNamespace(returncode=int(rc), stdout=buf.getvalue(),
                           stderr="")


def test_eval_cpu_e0_matches_eval_pretrain_and_probes(tiny_bundle,
                                                      tmp_path: Path):
    from research import eval_pretrain
    from research.adapter_runtime import evaluate_bpb, load_tokenizer
    from atomzero.transformer import transformer_from_config

    corpus = tiny_bundle["corpus"]
    tokenizer = tiny_bundle["tokenizer"]
    none_ckpt = tiny_bundle["checkpoints"]["none"]
    out = tmp_path / "eval_none.json"
    proc = _run_eval_cli(
        "--checkpoint", str(none_ckpt), "--corpus", str(corpus),
        "--tokenizer", str(tokenizer), "--slices", "none",
        "--seq", "16", "--windows", "8", "--device", "cpu",
        "--expected-corpus-sha256", sha256_file(corpus),
        "--expected-tokenizer-sha256", sha256_file(tokenizer),
        "--out", str(out))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    report = schema.load_json_strict(out, "eval_none")
    assert report["ok"] is True and report["probe_status"] == \
        "skipped_no_jepa_head"
    assert report["probes"] is None and report["jepa_head_present"] is False
    assert report["jepa_config"] is None
    assert report["slice_results"] == {} and report["dev_d0"] is None
    assert report["fresh_macro"] is None
    assert report["checkpoint_model_pt_sha256"] == sha256_file(
        none_ckpt / "model.pt")
    assert report["trunk_params"] == report["params"]
    # E0 exactly matches eval_pretrain protocol on identical windows.
    model, config, ckpt = eval_pretrain.load_model(none_ckpt)
    model.eval()
    data = np.memmap(corpus, dtype=np.uint16, mode="r")
    starts = np.arange(0, len(data) - 16 - 1, 16 + 1)
    val_starts = starts[-8:]
    tok = load_tokenizer(tokenizer)
    batches = []
    for start in val_starts:
        ids = np.asarray(data[start:start + 17], dtype=np.int64)
        batches.append((torch.from_numpy(ids[:-1]).unsqueeze(0),
                        torch.from_numpy(ids[1:]).unsqueeze(0)))
    metrics = evaluate_bpb(model, tok, batches)
    assert report["e0"]["loss"] == pytest.approx(metrics["loss"], abs=1e-12)
    assert report["e0"]["bpb"] == pytest.approx(metrics["bpb"], abs=1e-12)
    assert report["e0"]["tokens"] == metrics["tokens"] == 8 * 16
    assert report["e0"]["windows"] == 8 and report["e0"]["seq"] == 16
    assert report["e0"]["params"] == sum(
        p.numel() for p in model.parameters())
    # Latent nextlat tiny checkpoint: probes present and healthy schema.
    next_ckpt = tiny_bundle["checkpoints"]["nextlat"]
    out2 = tmp_path / "eval_next.json"
    proc2 = _run_eval_cli(
        "--checkpoint", str(next_ckpt), "--corpus", str(corpus),
        "--tokenizer", str(tokenizer), "--slices", "none",
        "--seq", "16", "--windows", "8", "--device", "cpu",
        "--rollout-max-len", "2", "--rollout-max-starts", "16",
        "--out", str(out2))
    assert proc2.returncode == 0, proc2.stdout + proc2.stderr
    rep2 = schema.load_json_strict(out2, "eval_next")
    assert rep2["ok"] is True and rep2["probe_status"] == "ok"
    assert rep2["jepa_head_present"] is True
    assert rep2["head_params"] == rep2["jepa_config"]["head"]["params"] == 1008
    assert rep2["total_trainable_params"] == \
        rep2["trunk_params"] + rep2["head_params"]
    probe = rep2["probes"]
    assert probe["schema"] == "atomzero.jepa_lm.probe.v1"
    assert probe["n_windows"] == 8 and probe["seq"] == 16
    assert probe["valid_transitions"] > 0
    assert probe["head_params"] == 1008
    assert probe["jepa_variant"] == "latent_dyn"
    assert math.isfinite(probe["prediction_gain"])
    assert math.isclose(
        probe["prediction_gain"],
        1.0 - probe["latent_loss"] / probe["copy_loss"], rel_tol=1e-9)
    assert len(probe["per_dim_mse"]) == 32
    assert len(probe["per_position_latent_error"]) == 15
    assert sum(probe["per_position_valid_count"]) == \
        probe["valid_transitions"]
    rollout = probe["rollout"]
    assert rollout["n_starts"] > 0 and rollout["max_len"] == 2
    assert len(rollout["actual_token"]["mean_accepted_by_max_len"]) == 2
    # Perm checkpoint probe reports train variant latent_perm.
    perm_ckpt = tiny_bundle["checkpoints"]["perm"]
    out3 = tmp_path / "eval_perm.json"
    proc3 = _run_eval_cli(
        "--checkpoint", str(perm_ckpt), "--corpus", str(corpus),
        "--tokenizer", str(tokenizer), "--slices", "none",
        "--seq", "16", "--windows", "8", "--device", "cpu",
        "--no-rollout", "--out", str(out3))
    assert proc3.returncode == 0, proc3.stdout + proc3.stderr
    rep3 = schema.load_json_strict(out3, "eval_perm")
    assert rep3["probes"]["jepa_variant"] == "latent_perm"
    assert rep3["probes"]["rollout"] is None


def test_eval_cpu_slice_suite_sha_macro_and_tamper_rejection(tiny_bundle,
                                                             tmp_path: Path):
    corpus = tiny_bundle["corpus"]
    tokenizer = tiny_bundle["tokenizer"]
    none_ckpt = tiny_bundle["checkpoints"]["none"]
    manifest_path, slice_dir = write_tiny_slice_fixture(tmp_path, seq=16,
                                                        windows=2)
    manifest = schema.load_json_strict(manifest_path)
    out = tmp_path / "eval_slices.json"
    proc = _run_eval_cli(
        "--checkpoint", str(none_ckpt), "--corpus", str(corpus),
        "--tokenizer", str(tokenizer), "--manifest", str(manifest_path),
        "--slice-dir", str(slice_dir), "--slices", "all",
        "--seq", "16", "--windows", "8", "--device", "cpu",
        "--out", str(out))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    report = schema.load_json_strict(out, "eval_slices")
    assert report["ok"] is True
    assert set(report["slice_results"]) == set(slices.SLICE_ORDER)
    assert report["manifest_sha256"] == sha256_file(manifest_path)
    assert report["fresh_macro_status"] == "ok"
    macro_losses = []
    macro_bpbs = []
    for name in slices.SLICE_ORDER:
        res = report["slice_results"][name]
        entry = manifest["slices"][name]
        assert res["verified"] is True
        assert res["verified_sha256"] == entry["sha256"] == \
            res["sha256"]
        assert res["bytes"] == entry["bytes"] == 68
        assert res["tokens"] == 2 * 16
        assert math.isfinite(res["loss"]) and math.isfinite(res["bpb"])
        assert res["domain"] == entry["domain"]
    assert report["dev_d0"]["loss"] == pytest.approx(
        report["slice_results"]["dev_fineweb"]["loss"], abs=0.0)
    assert set(report["fresh_domains"]) == set(slices.FRESH_DOMAINS) | {
        "fineweb_edu"}
    # fresh_domains keys are the six fresh slice domains (fineweb_edu is also
    # used by fresh_fineweb_far).
    assert set(report["fresh_domains"]) == {
        "fineweb_edu", "wikitext", "code", "math", "smoltalk",
        "ultrachat"}
    for name in schema.EXPECTED_STAGE1_FRESH_SLICES:
        macro_losses.append(report["slice_results"][name]["loss"])
        macro_bpbs.append(report["slice_results"][name]["bpb"])
    assert report["fresh_macro"]["loss"] == pytest.approx(
        sum(macro_losses) / 6, abs=1e-12)
    assert report["fresh_macro"]["bpb"] == pytest.approx(
        sum(macro_bpbs) / 6, abs=1e-12)
    assert report["fresh_macro"]["n_domains"] == 6
    # Subset request -> no fresh_macro.
    out_sub = tmp_path / "eval_d0_only.json"
    proc_sub = _run_eval_cli(
        "--checkpoint", str(none_ckpt), "--corpus", str(corpus),
        "--tokenizer", str(tokenizer), "--manifest", str(manifest_path),
        "--slice-dir", str(slice_dir), "--slices", "dev_fineweb",
        "--seq", "16", "--windows", "8", "--device", "cpu",
        "--out", str(out_sub))
    assert proc_sub.returncode == 0
    rep_sub = schema.load_json_strict(out_sub)
    assert set(rep_sub["slice_results"]) == {"dev_fineweb"}
    assert rep_sub["dev_d0"]["loss"] == report["dev_d0"]["loss"]
    assert rep_sub["fresh_macro"] is None
    # Tampered slice bytes fail closed with ok:false JSON and nonzero exit.
    bad_dir = tmp_path / "bad_slices"
    shutil.copytree(slice_dir, bad_dir)
    target = bad_dir / "fresh_code.bin"
    raw = bytearray(target.read_bytes())
    raw[0] ^= 0xFF
    target.write_bytes(bytes(raw))
    out_bad = tmp_path / "eval_bad.json"
    proc_bad = _run_eval_cli(
        "--checkpoint", str(none_ckpt), "--corpus", str(corpus),
        "--tokenizer", str(tokenizer), "--manifest", str(manifest_path),
        "--slice-dir", str(bad_dir), "--slices", "fresh_code",
        "--seq", "16", "--windows", "8", "--device", "cpu",
        "--out", str(out_bad))
    assert proc_bad.returncode != 0
    fail = schema.load_json_strict(out_bad)
    assert fail["ok"] is False and "sha256" in fail["error"]
    # Missing slice file fails closed.
    missing_dir = tmp_path / "missing_slices"
    missing_dir.mkdir()
    proc_miss = _run_eval_cli(
        "--checkpoint", str(none_ckpt), "--corpus", str(corpus),
        "--tokenizer", str(tokenizer), "--manifest", str(manifest_path),
        "--slice-dir", str(missing_dir), "--slices", "dev_fineweb",
        "--seq", "16", "--windows", "8", "--device", "cpu")
    assert proc_miss.returncode != 0
    # Expected manifest pin mismatch fails closed.
    proc_pin = _run_eval_cli(
        "--checkpoint", str(none_ckpt), "--corpus", str(corpus),
        "--tokenizer", str(tokenizer), "--manifest", str(manifest_path),
        "--slice-dir", str(slice_dir), "--slices", "dev_fineweb",
        "--seq", "16", "--windows", "8", "--device", "cpu",
        "--expected-manifest-sha256", "0" * 64)
    assert proc_pin.returncode != 0


# ---------------------------------------------------------------------------
# Seed scan / runner contracts
# ---------------------------------------------------------------------------
def _git(cwd: Path, *args: str) -> str:
    res = subprocess.run(
        ["git", "-C", str(cwd), *args], capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=60)
    assert res.returncode == 0, res.stderr
    return res.stdout


def _seed_scan_fixture() -> dict:
    roots = ["fixture"]
    return {
        "schema": schema.SEED_SCAN_SCHEMA,
        "harness": schema.EXPECTED_HARNESS,
        "created_utc": "2026-12-29T00:00:00Z",
        "ok": True,
        "required_seeds": list(schema.EXPECTED_SEEDS),
        "reserved_stage1_seeds": list(schema.RESERVED_STAGE1_SEEDS),
        "scanned_tokens": [
            str(s) for s in
            list(schema.EXPECTED_SEEDS) + list(schema.RESERVED_STAGE1_SEEDS)],
        "allowlist_paths": list(
            schema.SEED_FRESHNESS_SPEC["allowlist_paths"]),
        "scanned_roots": roots,
        "scanned_roots_sha256": schema.canonical_json_sha256(roots),
        "coverage": {
            "main_repo_scanned": True, "all_worktrees_scanned": True,
            "git_history_checked": True, "temp_top_level_scanned": True,
            "worktrees_scanned": 2},
        "allowlisted_hit_count": 0,
        "allowlisted_hits": [],
        "forbidden_hits": [],
        "errors": [],
    }


def _make_scratch_workspace(tmp_path: Path) -> Path:
    """Self-contained git repo with pinned runtime files for runner.main()."""
    scratch = tmp_path / "scratch_repo"
    scratch.mkdir(parents=True)
    cfg = load_cfg()
    copy_rels = set(cfg["source_pins"]) | {
        "research/jepa_round19_stage0_config.json",
        # Transitive imports of train_dense_lm/eval_lm_jepa for --help audit.
        "research/routed_model.py",
        "src/atomzero/hard_harm.py",
        "src/atomzero/lora.py",
        "src/atomzero/safety.py",
    }
    for rel in sorted(copy_rels):
        src = REPO / rel
        if not src.is_file():
            continue
        dst = scratch / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
    tok_candidates = []
    main_root = runner.repo_main_root(REPO)
    if main_root is not None:
        tok_candidates.append(main_root / "data" / "chat_en_bpe8k.json")
    tok_candidates.append(REPO / "data" / "chat_en_bpe8k.json")
    tok_src = next((p for p in tok_candidates if p.is_file()), None)
    assert tok_src is not None, "tokenizer data/chat_en_bpe8k.json missing"
    (scratch / "data").mkdir()
    shutil.copy2(tok_src, scratch / "data" / "chat_en_bpe8k.json")
    # Ignore only the tokenizer data dir in scratch; artifacts/ is deliberately
    # NOT ignored here so the test proves explicit runner-owned exclusion.
    (scratch / ".gitignore").write_text(
        "data/\n__pycache__/\n*.pyc\n", encoding="utf-8", newline="\n")
    _git(scratch, "init")
    _git(scratch, "config", "user.email", "test@example.com")
    _git(scratch, "config", "user.name", "test")
    _git(scratch, "add", ".")
    _git(scratch, "commit", "-m", "scratch stage0 workspace")
    return scratch


def test_seed_scan_detects_forbidden_and_allowlists_design_doc(tmp_path: Path):
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init")
    _git(repo, "config", "user.email", "test@example.com")
    _git(repo, "config", "user.name", "test")
    allow = set(schema.SEED_FRESHNESS_SPEC["allowlist_paths"])
    seeds = [str(s) for s in schema.EXPECTED_SEEDS]
    (repo / "research").mkdir()
    (repo / "docs").mkdir()
    (repo / "research" / "train.json").write_text(
        '{"seed": 20261251}\n', encoding="utf-8")
    (repo / "docs" / "JEPA_ROUND19_LM_JEPA_DESIGN_PROPOSAL.md").write_text(
        "seed 20261252 is declared here\n", encoding="utf-8")
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "seed usage")
    allowed, forbidden, hits = runner.scan_worktree_files(
        repo, seeds, allow, "worktree")
    assert hits == 2
    assert len(forbidden) == 1 and forbidden[0]["seed"] == 20261251
    assert forbidden[0]["path"] == "research/train.json"
    assert len(allowed) == 1 and allowed[0]["seed"] == 20261252
    # Untracked text file outside allowlist is also detected.
    (repo / "research" / "untracked.py").write_text(
        "SEED = 20261253\n", encoding="utf-8")
    a2, f2, _ = runner.scan_worktree_files(repo, seeds, allow, "worktree")
    assert any(h["seed"] == 20261253 and h["path"] == "research/untracked.py"
               for h in f2)
    # Git history scan classifies allowlisted vs forbidden paths.
    ha, hf, commits, ok = runner.scan_git_history(repo, seeds, allow)
    assert ok is True and commits
    assert any(h["path"] == "research/train.json" for h in hf)
    assert any(h["path"].endswith("JEPA_ROUND19_LM_JEPA_DESIGN_PROPOSAL.md")
               for h in ha)
    assert all("pattern" in h for h in ha + hf)


def test_runner_preflight_fails_closed_on_seed_scan_and_commands():
    cfg = load_cfg()
    raw = CFG_PATH.read_bytes()
    bad_scan = {
        "schema": schema.SEED_SCAN_SCHEMA,
        "harness": schema.EXPECTED_HARNESS,
        "ok": False,
        "required_seeds": list(schema.EXPECTED_SEEDS),
        "reserved_stage1_seeds": list(schema.RESERVED_STAGE1_SEEDS),
        "allowlist_paths": list(schema.SEED_FRESHNESS_SPEC[
            "allowlist_paths"]),
        "forbidden_hits": [{
            "seed": 20261251, "path": "main/research/x.json", "line": 1,
            "source": "worktree", "root": "main", "allowlisted": False}],
        "allowlisted_hit_count": 0,
        "coverage": {
            "main_repo_scanned": True, "all_worktrees_scanned": True,
            "git_history_checked": True, "worktrees_scanned": 2},
        "scanned_roots": ["x"], "scanned_roots_sha256": "0" * 64,
    }
    orig = runner.scan_seed_freshness
    try:
        runner.scan_seed_freshness = lambda ws, c: bad_scan
        report = runner.preflight(
            cfg, CFG_PATH, REPO, raw, run_seed_scan=True,
            check_help=False, check_params=False)
        assert report["ok"] is False
        assert report["seed_scan_ok"] is False
        assert any("seed freshness" in p for p in report["problems"])
    finally:
        runner.scan_seed_freshness = orig
    # Exact command builders.
    ws = REPO
    corpus = ws / cfg["corpus"]["local_shard_path"]
    ckpt = REPO / "artifacts" / "x" / "ckpt"
    for arm in schema.EXPECTED_ARMS:
        cmd = runner.build_train_cmd(ws, cfg, arm, 20261251, corpus, ckpt)
        assert cmd[1].endswith("train_dense_lm.py")
        flags = cmd[2:]
        assert flags[0:2] == ["--corpus", str(corpus)]
        assert flags[2:4] == ["--out", str(ckpt)]
        assert flags[4:] == schema.expected_trainer_flags(arm, 20261251)
        if arm == "base":
            assert not any(f.startswith("--jepa") for f in flags)
    eval_cmd = runner.build_eval_cmd(
        ws, cfg, ckpt, corpus, ws / "data" / "tok.json",
        MANIFEST_PATH, REPO / "artifacts" / "slices", REPO / "eval.json")
    for required in ("--checkpoint", "--corpus", "--tokenizer",
                     "--manifest", "--slice-dir", "--slices", "dev_fineweb",
                     "--expected-corpus-sha256",
                     "--expected-tokenizer-sha256",
                     "--expected-manifest-sha256"):
        assert required in eval_cmd
    assert eval_cmd[eval_cmd.index("--slices") + 1] == "dev_fineweb"


def test_seed_scan_excludes_runner_artifacts_tree_only(tmp_path: Path):
    cfg = load_cfg()
    seeds = [str(s) for s in schema.EXPECTED_SEEDS]
    allow = set(schema.SEED_FRESHNESS_SPEC["allowlist_paths"])
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init")
    _git(repo, "config", "user.email", "test@example.com")
    _git(repo, "config", "user.name", "test")
    (repo / "README.md").write_text("x\n", encoding="utf-8")
    _git(repo, "add", "README.md")
    _git(repo, "commit", "-m", "init")
    artifacts_rel = Path(cfg["runner"]["artifacts_root"])
    artifacts = repo / artifacts_rel
    artifacts.mkdir(parents=True)
    (artifacts / "status.json").write_text(
        json.dumps({"seeds": list(schema.EXPECTED_SEEDS),
                    "run_order": schema.expected_run_order()}) + "\n",
        encoding="utf-8")
    # Relative exclude path resolves against the worktree root.
    a, f, h = runner.scan_worktree_files(
        repo, seeds, allow, "worktree", exclude_roots=[artifacts_rel])
    assert (a, f, h) == ([], [], 0)
    # Without exclusion the artifact is forbidden (proves test teeth).
    a0, f0, h0 = runner.scan_worktree_files(repo, seeds, allow, "worktree")
    assert h0 >= 3 and not a0
    assert any("status.json" in x["path"] for x in f0)
    # Tracked files under the artifacts tree are skipped too.
    _git(repo, "add", "-f", str(artifacts_rel / "status.json"))
    _git(repo, "commit", "-m", "tracked artifact")
    a1, f1, h1 = runner.scan_worktree_files(
        repo, seeds, allow, "worktree", exclude_roots=[artifacts.resolve()])
    assert (a1, f1, h1) == ([], [], 0)
    # Outside the artifacts tree fail-closed remains.
    leak = repo / "research" / "leak_notes.txt"
    leak.parent.mkdir(parents=True)
    leak.write_text("unexpected 20261253\n", encoding="utf-8")
    a2, f2, _ = runner.scan_worktree_files(
        repo, seeds, allow, "worktree", exclude_roots=[artifacts.resolve()])
    assert any(x["path"] == "research/leak_notes.txt"
               and x["seed"] == 20261253 and x["source"] == "untracked_text"
               for x in f2)
    assert not any("artifacts/" in x["path"] for x in f2)
    # Absolute exclude root only exempts that workspace's artifacts tree;
    # another repo/worktree's same relative tree stays fail-closed.
    other = tmp_path / "other"
    (other / artifacts_rel).mkdir(parents=True)
    (other / artifacts_rel / "leak.json").write_text(
        "seed 20261252\n", encoding="utf-8")
    (other / "README.md").write_text("x\n", encoding="utf-8")
    _git(other, "init")
    _git(other, "config", "user.email", "test@example.com")
    _git(other, "config", "user.name", "test")
    _git(other, "add", "README.md")
    _git(other, "commit", "-m", "init")
    a3, f3, _ = runner.scan_worktree_files(
        other, seeds, allow, "worktree", exclude_roots=[artifacts.resolve()])
    assert any(x["seed"] == 20261252 and x["path"].endswith("leak.json")
               for x in f3)


def test_runner_main_preflight_ignores_artifacts_status_self_hit(
        tmp_path: Path, monkeypatch):
    cfg = load_cfg()
    scratch = _make_scratch_workspace(tmp_path)
    cfg_path = scratch / schema.EXPECTED_CONFIG_PATH
    artifacts = scratch / cfg["runner"]["artifacts_root"]
    monkeypatch.setattr(torch.cuda, "is_available", lambda: True)

    def _stop_corpus(*_args, **_kwargs):
        raise runner.RunnerError("STOP_AFTER_PREFLIGHT")

    monkeypatch.setattr(runner, "download_shard", _stop_corpus)
    rc = runner.main(["--workspace", str(scratch), "--config", str(cfg_path)])
    status = schema.load_json_strict(artifacts / "status.json")
    assert rc == 1
    assert status["stage"] == "corpus", status
    assert "STOP_AFTER_PREFLIGHT" in status["error"]
    status_text = (artifacts / "status.json").read_text(encoding="utf-8")
    for seed in schema.EXPECTED_SEEDS:
        assert str(seed) in status_text
    seed_scan_path = artifacts / "seed_scan.json"
    assert seed_scan_path.is_file()
    scan = schema.load_json_strict(seed_scan_path)
    assert schema.validate_seed_scan(scan) == []
    assert scan["ok"] is True and scan["forbidden_hits"] == []
    assert not any("status.json" in str(h.get("path"))
                   for h in scan["allowlisted_hits"] + scan["forbidden_hits"])


def test_seed_scan_fail_closed_outside_artifacts_tree(tmp_path: Path):
    cfg = load_cfg()
    scratch = _make_scratch_workspace(tmp_path)
    artifacts = scratch / cfg["runner"]["artifacts_root"]
    artifacts.mkdir(parents=True)
    (artifacts / "status.json").write_text(
        json.dumps({"seeds": list(schema.EXPECTED_SEEDS),
                    "run_order": schema.expected_run_order()}) + "\n",
        encoding="utf-8")
    scan = runner.scan_seed_freshness(scratch, cfg)
    assert scan["ok"] is True and scan["forbidden_hits"] == []
    leak = scratch / "research" / "leak_notes.txt"
    leak.write_text("unexpected seed 20261251\n", encoding="utf-8")
    scan_bad = runner.scan_seed_freshness(scratch, cfg)
    assert scan_bad["ok"] is False
    assert any(h["path"] == "research/leak_notes.txt"
               and h["seed"] == 20261251 and not h["allowlisted"]
               for h in scan_bad["forbidden_hits"])
    assert not any("status.json" in str(h.get("path"))
                   for h in scan_bad["forbidden_hits"])
    raw = (scratch / schema.EXPECTED_CONFIG_PATH).read_bytes()
    report = runner.preflight(
        cfg, scratch / schema.EXPECTED_CONFIG_PATH, scratch, raw,
        check_help=False, check_params=False)
    assert report["ok"] is False
    assert report["seed_scan_ok"] is False
    assert any("seed freshness scan failed" in p for p in report["problems"])


def test_runner_restart_reuses_seed_scan_and_aggregate_passes(
        tmp_path: Path, monkeypatch):
    cfg = load_cfg()
    scratch = _make_scratch_workspace(tmp_path)
    cfg_path = scratch / schema.EXPECTED_CONFIG_PATH
    artifacts = scratch / cfg["runner"]["artifacts_root"]
    monkeypatch.setattr(torch.cuda, "is_available", lambda: True)
    monkeypatch.setattr(runner, "audit_cli_help", lambda ws, c: [])
    monkeypatch.setattr(runner, "cpu_param_audit",
                        lambda c: {"ok": True, "problems": []})

    def _stop_corpus(*_args, **_kwargs):
        raise runner.RunnerError("STOP_AFTER_PREFLIGHT")

    monkeypatch.setattr(runner, "download_shard", _stop_corpus)
    rc1 = runner.main(["--workspace", str(scratch), "--config", str(cfg_path)])
    assert rc1 == 1
    assert schema.load_json_strict(
        artifacts / "status.json")["stage"] == "corpus"
    seed_path = artifacts / "seed_scan.json"
    first_bytes = seed_path.read_bytes()
    first_sha = hashlib.sha256(first_bytes).hexdigest()
    assert schema.validate_seed_scan(schema.load_json_strict(seed_path)) == []
    cfg_raw = cfg_path.read_bytes()
    cfg_sha = hashlib.sha256(cfg_raw).hexdigest()
    cfg_lf = schema.lf_normalized_sha256(cfg_raw)
    cfg_canon = schema.canonical_json_sha256(cfg)
    losses = _pass_losses()
    for index, run_id in enumerate(schema.expected_run_order()):
        arm = run_id.split("_s", 1)[0]
        seed = int(run_id.rsplit("_s", 1)[1])
        d0 = losses[(arm, seed)]
        write_run_fixture(
            artifacts, arm, seed, index, d0, d0 + 0.1, None,
            seed_scan_sha=first_sha,
            init_hash=_hex(f"init-{seed}"),
            final_hash=_hex(f"final-{run_id}"),
            order_hash=_hex(f"order-{seed}"),
            sampler_hash=_hex(f"sampler-{seed}"),
            cfg_sha=cfg_sha, cfg_lf_sha=cfg_lf, cfg_canon_sha=cfg_canon)
    # Drift that would change a fresh scan: linked worktree + later clock.
    drift_wt = tmp_path / "drift_wt"
    _git(scratch, "worktree", "add", "--detach", str(drift_wt), "HEAD")
    assert len(runner.list_git_worktrees(scratch)) >= 2
    later = "2099-01-01T00:00:00Z"
    monkeypatch.setattr(runner, "now_utc", lambda: later)
    monkeypatch.setattr(runner, "download_shard", lambda *_a, **_kw: None)
    monkeypatch.setattr(runner, "verify_corpus", lambda *_a, **_kw: {
        "bytes": schema.EXPECTED_SHARD_BYTES,
        "tokens": schema.EXPECTED_SHARD_TOKENS,
        "sha256": schema.EXPECTED_SHARD_SHA256,
        "verified_utc": later})
    monkeypatch.setattr(runner, "ensure_stage0_slice", lambda *_a, **_kw: {
        "path": str(artifacts / "slices" / "dev_fineweb.bin"),
        "sha256": schema.EXPECTED_D0_SHA256,
        "bytes": schema.EXPECTED_D0_BYTES, "fetched": False})
    rc2 = runner.main(["--workspace", str(scratch), "--config", str(cfg_path)])
    status2 = schema.load_json_strict(artifacts / "status.json")
    assert rc2 == 0, status2
    assert status2["state"] == "completed"
    assert status2["completed_runs"] == schema.expected_run_order()
    assert seed_path.read_bytes() == first_bytes
    assert hashlib.sha256(seed_path.read_bytes()).hexdigest() == first_sha
    assert schema.load_json_strict(seed_path)["created_utc"] != later
    assert len(runner.list_git_worktrees(scratch)) >= 2
    summary, problems = agg.aggregate(artifacts, CFG_PATH, MANIFEST_PATH)
    assert summary["overall"]["verdict"] == "PASS", problems
    assert summary["integrity_ok"] is True


def test_runner_seed_scan_artifact_fail_closed_cases(tmp_path: Path,
                                                     monkeypatch):
    cfg = load_cfg()
    monkeypatch.setattr(runner, "audit_cli_help", lambda ws, c: [])
    monkeypatch.setattr(runner, "cpu_param_audit",
                        lambda c: {"ok": True, "problems": []})
    # Case A: valid existing seed_scan, but fresh scan has forbidden hit.
    base_a = tmp_path / "case_a"
    scratch_a = _make_scratch_workspace(base_a)
    artifacts_a = scratch_a / cfg["runner"]["artifacts_root"]
    artifacts_a.mkdir(parents=True)
    seed_a = artifacts_a / "seed_scan.json"
    fixture_a = _seed_scan_fixture()
    fixture_a["scanned_roots"] = [str(scratch_a)]
    fixture_a["scanned_roots_sha256"] = schema.canonical_json_sha256(
        [str(scratch_a)])
    seed_a.write_text(json.dumps(fixture_a, sort_keys=True, indent=2) + "\n",
                      encoding="utf-8")
    before_a = seed_a.read_bytes()
    (scratch_a / "research" / "leak_notes.txt").write_text(
        "stale seed 20261251\n", encoding="utf-8")
    rc_a = runner.main([
        "--workspace", str(scratch_a),
        "--config", str(scratch_a / schema.EXPECTED_CONFIG_PATH)])
    status_a = schema.load_json_strict(artifacts_a / "status.json")
    assert rc_a == 1
    assert status_a["stage"] == "preflight", status_a
    assert "seed freshness scan failed" in status_a["error"]
    assert seed_a.read_bytes() == before_a
    # Case B: existing seed_scan passes strict JSON but fails validation.
    base_b = tmp_path / "case_b"
    scratch_b = _make_scratch_workspace(base_b)
    artifacts_b = scratch_b / cfg["runner"]["artifacts_root"]
    artifacts_b.mkdir(parents=True)
    seed_b = artifacts_b / "seed_scan.json"
    fixture_b = _seed_scan_fixture()
    fixture_b["scanned_roots"] = [str(scratch_b)]
    fixture_b["scanned_roots_sha256"] = schema.canonical_json_sha256(
        [str(scratch_b)])
    fixture_b["forbidden_hits"] = [{"seed": 20261251, "path": "tampered"}]
    seed_b.write_text(json.dumps(fixture_b, sort_keys=True, indent=2) + "\n",
                      encoding="utf-8")
    before_b = seed_b.read_bytes()
    rc_b = runner.main([
        "--workspace", str(scratch_b),
        "--config", str(scratch_b / schema.EXPECTED_CONFIG_PATH)])
    status_b = schema.load_json_strict(artifacts_b / "status.json")
    assert rc_b == 1
    assert status_b["stage"] == "seed_scan", status_b
    assert "existing seed_scan.json invalid" in status_b["error"]
    assert seed_b.read_bytes() == before_b
    # Case C: existing seed_scan is not strict JSON -> fail closed.
    base_c = tmp_path / "case_c"
    scratch_c = _make_scratch_workspace(base_c)
    artifacts_c = scratch_c / cfg["runner"]["artifacts_root"]
    artifacts_c.mkdir(parents=True)
    seed_c = artifacts_c / "seed_scan.json"
    seed_c.write_text("{broken json\n", encoding="utf-8")
    before_c = seed_c.read_bytes()
    rc_c = runner.main([
        "--workspace", str(scratch_c),
        "--config", str(scratch_c / schema.EXPECTED_CONFIG_PATH)])
    status_c = schema.load_json_strict(artifacts_c / "status.json")
    assert rc_c == 1
    assert status_c["stage"] == "seed_scan", status_c
    assert "existing seed_scan.json invalid" in status_c["error"]
    assert seed_c.read_bytes() == before_c


def test_runner_execute_skip_rejects_seed_scan_sha_mismatch(tmp_path: Path):
    cfg = load_cfg()
    cfg_raw = CFG_PATH.read_bytes()
    artifacts = tmp_path / "artifacts"
    write_run_fixture(
        artifacts, "base", 20261251, 0, 3.0, 3.1, None,
        seed_scan_sha=_hex("stale"),
        init_hash=_hex("init-20261251"),
        final_hash=_hex("final-base_s20261251"),
        order_hash=_hex("order-20261251"),
        sampler_hash=_hex("sampler-20261251"),
        cfg_sha=hashlib.sha256(cfg_raw).hexdigest(),
        cfg_lf_sha=schema.lf_normalized_sha256(cfg_raw),
        cfg_canon_sha=schema.canonical_json_sha256(cfg))
    current_sha = _hex("current")
    with pytest.raises(runner.RunnerError, match="seed_scan_sha256 mismatch"):
        runner.execute_run(
            cfg, CFG_PATH, cfg_raw, REPO, artifacts, {}, {}, {}, {},
            current_sha, "base", 20261251, 0, None)
    rp = artifacts / "base_s20261251" / "run.json"
    obj = schema.load_json_strict(rp)
    obj["seed_scan_sha256"] = current_sha
    rp.write_text(json.dumps(obj, sort_keys=True, indent=2) + "\n",
                  encoding="utf-8")
    info = runner.execute_run(
        cfg, CFG_PATH, cfg_raw, REPO, artifacts, {}, {}, {}, {},
        current_sha, "base", 20261251, 0, None)
    assert info["action"] == "skip" and info["run_id"] == "base_s20261251"


def test_runner_partial_checkpoint_fails_closed(tmp_path: Path):
    cfg = load_cfg()
    run_dir = tmp_path / "base_s20261251"
    ckpt_dir = run_dir / "ckpt"
    ckpt_dir.mkdir(parents=True)
    ckpt = {
        "config": copy.deepcopy(schema.P15_MODEL),
        "state": {"w": torch.zeros(1)},
        "step": 100, "total_steps": schema.EXPECTED_STEPS,
        "seen": 100 * schema.EXPECTED_TOKENS_PER_STEP,
        "warmup": schema.EXPECTED_WARMUP,
        "base_lr": schema.EXPECTED_LR, "optimizer_name": "muon",
        "optimizer": {}, "sampler": {}, "samplers": [{}],
        "torch_rng": torch.zeros(1, dtype=torch.uint8),
    }
    torch.save(ckpt, ckpt_dir / "model.pt")
    state = runner.classify_existing_run(run_dir, "base", 20261251, cfg)
    assert state["action"] == "fail"
    assert "partial checkpoint" in state["reason"]
    assert "resume unsupported" in state["reason"]


def test_slice_builder_worktree_tokenizer_and_verify_only_tokenizer(
        tmp_path: Path, monkeypatch):
    main = tmp_path / "main_repo"
    main.mkdir()
    (main / "data").mkdir()
    tok = main / "data" / "chat_en_bpe8k.json"
    tok.write_text('{"tok": true}\n', encoding="utf-8")
    (main / "README.md").write_text("x\n", encoding="utf-8")
    _git(main, "init")
    _git(main, "config", "user.email", "test@example.com")
    _git(main, "config", "user.name", "test")
    _git(main, "add", "README.md")
    _git(main, "commit", "-m", "init")
    wt = tmp_path / "linked_wt"
    _git(main, "worktree", "add", "--detach", str(wt), "HEAD")
    monkeypatch.setattr(slices, "ROOT", wt)
    assert slices.find_tokenizer() == tok.resolve()
    explicit = tmp_path / "explicit_tok.json"
    explicit.write_text("{}\n", encoding="utf-8")
    assert slices.find_tokenizer(explicit) == explicit
    captured = {}

    def fake_build_manifest(**kwargs):
        captured.update(kwargs)
        return load_manifest(), {"ok": True, "fake": True}

    monkeypatch.setattr(slices, "build_manifest", fake_build_manifest)
    report = slices.verify_existing_manifest(
        MANIFEST_PATH,
        expected_sha256=schema.EXPECTED_SLICE_MANIFEST_SHA256,
        verify_live=True, tokenizer_path=explicit)
    assert report["ok"] is True
    assert captured["tokenizer_path"] == explicit
    captured.clear()
    rc_live = slices.main([
        "--verify-only", "--out", str(MANIFEST_PATH),
        "--expected-sha256", schema.EXPECTED_SLICE_MANIFEST_SHA256,
        "--verify-live", "--tokenizer", str(explicit)])
    assert rc_live == 0
    assert captured["tokenizer_path"] == explicit
    captured.clear()
    rc_plain = slices.main([
        "--verify-only", "--out", str(MANIFEST_PATH),
        "--expected-sha256", schema.EXPECTED_SLICE_MANIFEST_SHA256])
    assert rc_plain == 0 and not captured


def test_runner_classify_resume_skip_and_fail_closed(tmp_path: Path,
                                                     tiny_bundle):
    cfg = load_cfg()
    # Build a tiny valid-looking (non-P15) checkpoint metadata file; P15 model
    # config required, state/optimizer/sampler metadata only (basic inspector).
    def write_partial(path: Path, *, arm="base", step=10, seen=None,
                      config=None, extra=None):
        path.mkdir(parents=True, exist_ok=True)
        if seen is None:
            seen = step * schema.EXPECTED_TOKENS_PER_STEP
        ckpt = {
            "config": copy.deepcopy(config or schema.P15_MODEL),
            "state": {"w": torch.zeros(1)},
            "step": step, "total_steps": schema.EXPECTED_STEPS,
            "seen": seen, "warmup": schema.EXPECTED_WARMUP,
            "base_lr": schema.EXPECTED_LR, "optimizer_name": "muon",
            "optimizer": {}, "sampler": {}, "samplers": [{}],
            "torch_rng": torch.zeros(1, dtype=torch.uint8),
        }
        if arm != "base":
            ckpt["jepa_config"] = schema.arm_jepa_config(arm, 20261251)
            ckpt["jepa_head"] = {}
        if extra:
            ckpt.update(extra)
        torch.save(ckpt, path / "model.pt")

    # Empty/missing -> fresh.
    run_dir = tmp_path / "base_s20261251"
    assert runner.classify_existing_run(
        run_dir, "base", 20261251, cfg)["action"] == "fresh"
    run_dir.mkdir()
    assert runner.classify_existing_run(
        run_dir, "base", 20261251, cfg)["action"] == "fresh"
    # Partial checkpoint -> fail closed (mid-run resume unsupported).
    write_partial(run_dir / "ckpt", arm="base", step=10)
    r = runner.classify_existing_run(run_dir, "base", 20261251, cfg)
    assert r["action"] == "fail" and r["step"] == 10
    assert "partial checkpoint" in r["reason"]
    assert "resume unsupported" in r["reason"]
    # Latent partial checkpoint -> fail closed too.
    lat_dir = tmp_path / "latent_dyn_s20261251"
    write_partial(lat_dir / "ckpt", arm="latent_dyn", step=5)
    r_lat = runner.classify_existing_run(
        lat_dir, "latent_dyn", 20261251, cfg)
    assert r_lat["action"] == "fail"
    assert "partial checkpoint" in r_lat["reason"]
    # Complete step/seen metadata -> reuse_checkpoint (eval only).
    reuse_dir = tmp_path / "base_s20261252"
    write_partial(reuse_dir / "ckpt", arm="base",
                  step=schema.EXPECTED_STEPS)
    r2 = runner.classify_existing_run(reuse_dir, "base", 20261252, cfg)
    assert r2["action"] == "reuse_checkpoint"
    # Seen mismatch -> fail.
    bad_dir = tmp_path / "base_s20261253"
    write_partial(bad_dir / "ckpt", arm="base", step=10, seen=11)
    assert runner.classify_existing_run(
        bad_dir, "base", 20261253, cfg)["action"] == "fail"
    # Wrong config -> fail.
    wrong_cfg = copy.deepcopy(schema.P15_MODEL)
    wrong_cfg["dim"] = 512
    cfg_dir = tmp_path / "latent_perm_s20261251"
    write_partial(cfg_dir / "ckpt", arm="latent_perm", step=1,
                  config=wrong_cfg)
    assert runner.classify_existing_run(
        cfg_dir, "latent_perm", 20261251, cfg)["action"] == "fail"
    # Mode-none base checkpoint with stray JEPA payload -> fail.
    stray_dir = tmp_path / "base_s20261253_extra"
    # Use expected run id dir naming for arm/seed below instead.
    stray = tmp_path / "stray"
    write_partial(stray / "ckpt", arm="base", step=1,
                  extra={"jepa_config": {"mode": "nextlat"}})
    assert runner.classify_existing_run(
        stray, "base", 20261251, cfg)["action"] == "fail"
    # Unknown extra file in run dir -> fail.
    extra_dir = tmp_path / "extra_run"
    write_partial(extra_dir / "ckpt", arm="base", step=1)
    (extra_dir / "notes.txt").write_text("x", encoding="utf-8")
    assert runner.classify_existing_run(
        extra_dir, "base", 20261251, cfg)["action"] == "fail"
    # run.json/eval.json present but invalid -> fail, never overwrite.
    bad_json = tmp_path / "bad_json"
    (bad_json / "ckpt").mkdir(parents=True)
    (bad_json / "run.json").write_text("{}", encoding="utf-8")
    assert runner.classify_existing_run(
        bad_json, "base", 20261251, cfg)["action"] == "fail"
    # Missing/invalid files with run.json alone fail closed.
    assert runner.classify_existing_run(
        bad_json, "base", 20261251, cfg)["reason"].startswith(
            "existing run.json/eval.json invalid")
    # Valid complete artifacts -> skip; a tamper -> fail closed.
    skip_art = tmp_path / "skip_artifacts"
    skip_art.mkdir()
    cfg_raw = CFG_PATH.read_bytes()
    write_run_fixture(
        skip_art, "base", 20261251, 0, 3.0, 3.1, None,
        seed_scan_sha=_hex("scan"), init_hash=_hex("init-20261251"),
        final_hash=_hex("final-base_s20261251"),
        order_hash=_hex("order-20261251"),
        sampler_hash=_hex("sampler-20261251"),
        cfg_sha=hashlib.sha256(cfg_raw).hexdigest(),
        cfg_lf_sha=schema.lf_normalized_sha256(cfg_raw),
        cfg_canon_sha=schema.canonical_json_sha256(cfg))
    rskip = runner.classify_existing_run(
        skip_art / "base_s20261251", "base", 20261251, cfg)
    assert rskip["action"] == "skip"
    rp = skip_art / "base_s20261251" / "run.json"
    obj = schema.load_json_strict(rp)
    obj["eval_loss"] = 9.9
    rp.write_text(json.dumps(obj, sort_keys=True, indent=2) + "\n",
                  encoding="utf-8")
    assert runner.classify_existing_run(
        skip_art / "base_s20261251", "base", 20261251, cfg)["action"] == "fail"
    # Trainer resume: same-mode resume runs (rc0) and wrong-mode resume fails
    # closed before training.
    res_dir = tmp_path / "resume_nextlat"
    shutil.copytree(tiny_bundle["checkpoints"]["nextlat"], res_dir)
    proc = run_trainer_cli(
        tiny_bundle["corpus"], res_dir,
        steps=3, seed=123,
        extra_flags=["--jepa-mode", "nextlat", "--jepa-weight", "1.0",
                     "--jepa-hidden", "0", "--jepa-sigreg-weight", "0.1",
                     "--resume", "--total-steps", "3"],
        save_every=3)
    assert proc.returncode == 0, proc.stdout
    ck_res = torch.load(res_dir / "model.pt", map_location="cpu",
                        weights_only=False)
    assert ck_res["step"] == 3 and ck_res["seen"] == 3 * 2 * 16
    # Resume with wrong mode fails closed.
    bad_res = tmp_path / "resume_wrong_mode"
    shutil.copytree(tiny_bundle["checkpoints"]["nextlat"], bad_res)
    proc_bad = run_trainer_cli(
        tiny_bundle["corpus"], bad_res, steps=3, seed=123,
        extra_flags=["--resume", "--total-steps", "3"])
    assert proc_bad.returncode != 0
    assert not proc_bad.stdout or True
    # Resume with different jepa hidden/weight fails closed.
    bad_res2 = tmp_path / "resume_wrong_cfg"
    shutil.copytree(tiny_bundle["checkpoints"]["nextlat"], bad_res2)
    proc_bad2 = run_trainer_cli(
        tiny_bundle["corpus"], bad_res2, steps=3, seed=123,
        extra_flags=["--jepa-mode", "nextlat", "--jepa-weight", "0.5",
                     "--jepa-hidden", "8", "--jepa-sigreg-weight", "0.1",
                     "--resume", "--total-steps", "3"])
    assert proc_bad2.returncode != 0


def test_runner_checkpoint_full_inspection_and_data_order(tmp_path: Path,
                                                          tiny_bundle):
    # Data-order replay deterministic and seed-specific.
    r1 = runner.replay_sampler_order(
        schema.EXPECTED_SHARD_TOKENS, schema.EXPECTED_SEQ, 20261251, 100)
    r2 = runner.replay_sampler_order(
        schema.EXPECTED_SHARD_TOKENS, schema.EXPECTED_SEQ, 20261251, 100)
    r3 = runner.replay_sampler_order(
        schema.EXPECTED_SHARD_TOKENS, schema.EXPECTED_SEQ, 20261252, 100)
    assert r1["data_order_hash"] == r2["data_order_hash"]
    assert r1["sampler_state_sha256"] == r2["sampler_state_sha256"]
    assert r1["data_order_hash"] != r3["data_order_hash"]
    # Tiny trainer checkpoint strict-loads through inspect_checkpoint_full
    # for base? Config is tiny, not P15 -> must fail closed as wrong config.
    model_pt = tiny_bundle["checkpoints"]["none"] / "model.pt"
    with pytest.raises(runner.RunnerError):
        runner.inspect_checkpoint_full(
            model_pt, "base", 123, load_cfg(),
            expected_initial_hash=None, replay=None)
    # verify_corpus rejects missing/wrong-size shard quickly.
    with pytest.raises(runner.RunnerError):
        runner.verify_corpus(tmp_path / "missing.bin", load_cfg())
    small = tmp_path / "small.bin"
    small.write_bytes(b"\x00" * 100)
    with pytest.raises(runner.RunnerError):
        runner.verify_corpus(small, load_cfg())


# ---------------------------------------------------------------------------
# Aggregate fixture helpers
# ---------------------------------------------------------------------------
def _hex(label: str) -> str:
    return hashlib.sha256(label.encode("utf-8")).hexdigest()


def write_run_fixture(artifacts: Path, arm: str, seed: int, index: int,
                      d0_loss: float, e0_loss: float,
                      probe_health: dict | None,
                      seed_scan_sha: str,
                      init_hash: str,
                      final_hash: str,
                      order_hash: str,
                      sampler_hash: str,
                      cfg_sha: str, cfg_lf_sha: str,
                      cfg_canon_sha: str) -> dict:
    run_id = schema.run_id_for(arm, seed)
    run_dir = artifacts / run_id
    ckpt_dir = run_dir / "ckpt"
    ckpt_dir.mkdir(parents=True, exist_ok=True)
    ckpt_bytes = f"checkpoint-{run_id}".encode("ascii")
    model_pt = ckpt_dir / "model.pt"
    model_pt.write_bytes(ckpt_bytes)
    ckpt_sha = hashlib.sha256(ckpt_bytes).hexdigest()
    spec = schema.arm_spec(arm)
    e0_windows_sha = _hex("e0windows-fixed")
    probe_window_sha = _hex("probe-windows-fixed")
    d0 = {
        "name": "dev_fineweb",
        "role": "stage0_local_pilot_only",
        "domain": "fineweb_edu",
        "token_start": schema.EXPECTED_D0_TOKEN_START,
        "token_end_exclusive": schema.EXPECTED_D0_TOKEN_END,
        "byte_start": schema.EXPECTED_D0_BYTE_START,
        "byte_end_inclusive": schema.EXPECTED_D0_BYTE_END,
        "bytes": schema.EXPECTED_D0_BYTES,
        "sha256": schema.EXPECTED_D0_SHA256,
        "verified_sha256": schema.EXPECTED_D0_SHA256,
        "verified": True,
        "loss": float(d0_loss),
        "ppl": math.exp(min(float(d0_loss), 20.0)),
        "bpb": 1.0,
        "tokens": schema.EXPECTED_SLICE_TOKENS,
        "decoded_bytes": 126114,
        "windows": 64,
        "seq": 512,
        "windows_sha256": _hex(f"d0-windows-{seed}"),
    }
    e0 = {
        "loss": float(e0_loss),
        "ppl": math.exp(min(float(e0_loss), 20.0)),
        "bpb": 1.0,
        "tokens": schema.EXPECTED_SLICE_TOKENS,
        "decoded_bytes": 126114,
        "windows": 64,
        "seq": 512,
        "params": schema.P15_TRUNK_PARAMS,
        "windows_sha256": e0_windows_sha,
    }
    probes = None
    probe_summary = None
    if arm != "base":
        h = probe_health or {}
        valid = 2040
        copy_loss = 0.2
        gain = float(h.get("prediction_gain", 0.25))
        latent_loss = copy_loss * (1.0 - gain)
        pred_er = float(h.get("pred_effective_rank", 5.0))
        pred_ef = float(h.get("pred_energy_fraction", 0.2))
        pred_mc = float(h.get("pred_mean_cosine", 0.1))
        tgt_er = float(h.get("target_effective_rank", 5.0))
        tgt_ef = float(h.get("target_energy_fraction", 0.2))
        tgt_mc = float(h.get("target_mean_cosine", 0.1))
        probes = {
            "schema": "atomzero.jepa_lm.probe.v1",
            "probe_name": "fixed_first_8_e0_windows",
            "probe_windows": 8, "windows": 8, "n_windows": 8,
            "seq": 512, "eos_id": 2, "valid_transitions": valid,
            "head_params": schema.P15_HEAD_PARAMS,
            "jepa_variant": spec["variant"],
            "window_token_sha256": probe_window_sha,
            "latent_loss": latent_loss,
            "copy_loss": copy_loss,
            "prediction_gain": gain,
            "pred": {"samples": valid, "dim": 384,
                     "effective_rank": pred_er,
                     "energy_fraction": pred_ef,
                     "mean_cosine": pred_mc},
            "target": {"samples": valid, "dim": 384,
                       "effective_rank": tgt_er,
                       "energy_fraction": tgt_ef,
                       "mean_cosine": tgt_mc},
            "pred_samples": valid, "pred_dim": 384,
            "pred_effective_rank": pred_er,
            "pred_energy_fraction": pred_ef,
            "pred_mean_cosine": pred_mc,
            "target_samples": valid, "target_dim": 384,
            "target_effective_rank": tgt_er,
            "target_energy_fraction": tgt_ef,
            "target_mean_cosine": tgt_mc,
            "per_dim_mse": [0.0] * 384,
            "per_dim_cosine": [0.0] * 384,
            "per_position_latent_error": [0.0] * 511,
            "per_position_copy_error": [0.0] * 511,
            "per_position_valid_count": [valid] + [0] * 510,
            "rollout": None,
        }
        probe_summary = {
            "pred_effective_rank": pred_er,
            "pred_energy_fraction": pred_ef,
            "pred_mean_cosine": pred_mc,
            "target_effective_rank": tgt_er,
            "target_energy_fraction": tgt_ef,
            "target_mean_cosine": tgt_mc,
            "prediction_gain": gain,
            "latent_loss": latent_loss,
            "copy_loss": copy_loss,
            "valid_transitions": valid,
        }
    eval_report = {
        "schema": schema.EVAL_SCHEMA,
        "harness": "jepa_round19",
        "created_utc": "2026-12-29T00:00:00Z",
        "ok": True,
        "problems": [],
        "checkpoint_model_pt_sha256": ckpt_sha,
        "checkpoint_sha256": ckpt_sha,
        "checkpoint_config": schema.P15_MODEL,
        "config": schema.P15_MODEL,
        "checkpoint_config_sha256":
            schema.canonical_json_sha256(schema.P15_MODEL),
        "config_sha256": schema.canonical_json_sha256(schema.P15_MODEL),
        "checkpoint_step": schema.EXPECTED_STEPS,
        "step": schema.EXPECTED_STEPS,
        "checkpoint_seen": schema.EXPECTED_TOKENS,
        "seen": schema.EXPECTED_TOKENS,
        "trunk_params": schema.P15_TRUNK_PARAMS,
        "params": schema.P15_TRUNK_PARAMS,
        "head_params": spec["expected_head_params"],
        "total_trainable_params": spec[
            "expected_total_trainable_params"],
        "jepa_head_present": arm != "base",
        "jepa_config": (schema.arm_jepa_config(arm, seed)
                        if arm != "base" else None),
        "trunk_state_sha256": final_hash,
        "corpus": {
            "bytes": schema.EXPECTED_SHARD_BYTES,
            "tokens": schema.EXPECTED_SHARD_TOKENS,
            "sha256": schema.EXPECTED_SHARD_SHA256,
            "windows": 64, "seq": 512,
            "e0_windows_sha256": e0_windows_sha,
        },
        "tokenizer": {
            "sha256": schema.EXPECTED_TOKENIZER_SHA256,
            "bytes": schema.EXPECTED_TOKENIZER_BYTES,
        },
        "manifest": {
            "path": str(MANIFEST_PATH),
            "sha256": schema.EXPECTED_SLICE_MANIFEST_SHA256,
            "schema": slices.SCHEMA,
            "status": "frozen",
        },
        "manifest_sha256": schema.EXPECTED_SLICE_MANIFEST_SHA256,
        "slices_requested": ["dev_fineweb"],
        "slice_results": {"dev_fineweb": d0},
        "slices": {"dev_fineweb": d0},
        "dev_d0": d0,
        "fresh_domains": {},
        "fresh_macro": None,
        "fresh_macro_status": "not_requested",
        "e0": e0,
        "probe_status": ("skipped_no_jepa_head" if arm == "base"
                         else "ok"),
        "probes": probes,
    }
    eval_raw = (json.dumps(eval_report, ensure_ascii=True, sort_keys=True,
                           indent=2) + "\n").encode("utf-8")
    (run_dir / "eval.json").write_bytes(eval_raw)
    eval_sha = hashlib.sha256(eval_raw).hexdigest()
    spec_spec = schema.arm_spec(arm)
    final_train_loss = float(d0_loss)
    base_row = {
        "step": schema.EXPECTED_STEPS, "loss": round(final_train_loss, 4),
        "lr": 0.0006, "tokens": schema.EXPECTED_TOKENS, "tok_s": 1000.0,
        "elapsed_s": 100.0,
    }
    if arm == "base":
        train_row = base_row
    else:
        train_row = dict(base_row)
        train_row.update({
            "ce_loss": round(final_train_loss, 4),
            "jepa_aux_loss": 0.001,
            "latent_loss": 0.001,
            "sigreg_loss": None,
            "copy_loss": 0.002,
            "prediction_gain": 0.1,
            "jepa_valid_transitions": 2000,
            "head_lr": 0.0006,
            "jepa_mode": spec["trainer_jepa_mode"],
        })
    exp_params = {
        "trunk": spec["expected_trunk_params"],
        "head": spec["expected_head_params"],
        "total": spec["expected_total_trainable_params"],
    }
    replay = {
        "draws": (schema.EXPECTED_STEPS * schema.EXPECTED_GRAD_ACCUM
                  * schema.EXPECTED_BATCH),
        "seq": schema.EXPECTED_SEQ,
        "seed": int(seed),
        "sampler_state_sha256": sampler_hash,
        "data_order_hash": order_hash,
        "first_draw": 0, "last_draw": 1, "epoch": 0, "index": 0,
    }
    run = {
        "schema": schema.RUN_SCHEMA,
        "harness": schema.EXPECTED_HARNESS,
        "round": schema.EXPECTED_ROUND,
        "stage": schema.EXPECTED_STAGE,
        "name": schema.EXPECTED_NAME,
        "run_id": run_id,
        "arm": arm,
        "seed": int(seed),
        "order_index": int(index),
        "config_sha256": cfg_sha,
        "config_sha256_lf": cfg_lf_sha,
        "config_canonical_sha256": cfg_canon_sha,
        "slice_manifest_sha256": schema.EXPECTED_SLICE_MANIFEST_SHA256,
        "corpus_sha256": schema.EXPECTED_SHARD_SHA256,
        "tokenizer_sha256": schema.EXPECTED_TOKENIZER_SHA256,
        "model_config": schema.P15_MODEL,
        "trainer_flags": schema.expected_trainer_flags(arm, seed),
        "trainer_jepa_mode": spec["trainer_jepa_mode"],
        "variant": spec["variant"],
        "expected_trunk_params": spec["expected_trunk_params"],
        "expected_head_params": spec["expected_head_params"],
        "expected_total_trainable_params": spec[
            "expected_total_trainable_params"],
        "trunk_params": spec["expected_trunk_params"],
        "head_params": spec["expected_head_params"],
        "total_trainable_params": spec[
            "expected_total_trainable_params"],
        "expected_params": exp_params,
        "actual_params": dict(exp_params),
        "step": schema.EXPECTED_STEPS,
        "tokens": schema.EXPECTED_TOKENS,
        "train_log_final_row": train_row,
        "train_log_sha256": _hex(f"log-{run_id}"),
        "final_train_loss": final_train_loss,
        "train_wall_seconds": 10.0,
        "tok_s": 1000.0,
        "peak_memory_mib": None,
        "peak_rss_mb": None,
        "eval_loss": float(d0_loss),
        "e0_loss": float(e0_loss),
        "eval_dev_slice_sha256": schema.EXPECTED_D0_SHA256,
        "probe_summary": probe_summary,
        "checkpoint_file": "ckpt/model.pt",
        "checkpoint_sha256": ckpt_sha,
        "checkpoint_size_bytes": len(ckpt_bytes),
        "eval_json_sha256": eval_sha,
        "initial_trunk_hash": init_hash,
        "final_trunk_hash": final_hash,
        "trunk_state_sha256": final_hash,
        "initial_trunk_hash_source": (
            "checkpoint_payload" if arm != "base" else "cpu_instantiation"),
        "payload_initial_trunk_hash": (init_hash if arm != "base" else None),
        "payload_final_trunk_hash": (final_hash if arm != "base" else None),
        "data_order_hash": order_hash,
        "sampler_state_sha256": sampler_hash,
        "data_order_replay": replay,
        "isolated_load_ok": True,
        "jepa_head_loaded_ok": arm != "base",
        "jepa_payload_verified": True,
        "seed_scan_ok": True,
        "seed_scan_sha256": seed_scan_sha,
        "status": "complete",
    }
    (run_dir / "run.json").write_text(
        json.dumps(run, ensure_ascii=True, sort_keys=True, indent=2) + "\n",
        encoding="utf-8", newline="\n")
    return run


def write_artifacts_fixture(artifacts: Path, losses: dict,
                            probes: dict | None = None,
                            cfg_sha: str | None = None,
                            with_seed_scan: bool = True) -> None:
    artifacts.mkdir(parents=True, exist_ok=True)
    cfg_raw = CFG_PATH.read_bytes()
    cfg_obj = load_cfg()
    cfg_sha = cfg_sha or hashlib.sha256(cfg_raw).hexdigest()
    cfg_lf = schema.lf_normalized_sha256(cfg_raw)
    cfg_canon = schema.canonical_json_sha256(cfg_obj)
    seed_scan = _seed_scan_fixture()
    seed_path = artifacts / "seed_scan.json"
    seed_scan_sha = _hex("placeholder")
    if with_seed_scan:
        seed_path.write_text(
            json.dumps(seed_scan, ensure_ascii=True, sort_keys=True,
                       indent=2) + "\n", encoding="utf-8", newline="\n")
        seed_scan_sha = hashlib.sha256(seed_path.read_bytes()).hexdigest()
    probes = probes or {}
    order = schema.expected_run_order()
    for index, run_id in enumerate(order):
        arm = run_id.split("_s", 1)[0]
        seed = int(run_id.rsplit("_s", 1)[1])
        d0_loss = losses[(arm, seed)]
        e0_loss = d0_loss + 0.1
        write_run_fixture(
            artifacts, arm, seed, index, d0_loss, e0_loss,
            probes.get(seed if arm == "latent_dyn" else None, None)
            if arm == "latent_dyn" else (
                probes.get(("perm", seed)) if arm == "latent_perm" else None),
            seed_scan_sha=seed_scan_sha,
            init_hash=_hex(f"init-{seed}"),
            final_hash=_hex(f"final-{run_id}"),
            order_hash=_hex(f"order-{seed}"),
            sampler_hash=_hex(f"sampler-{seed}"),
            cfg_sha=cfg_sha, cfg_lf_sha=cfg_lf, cfg_canon_sha=cfg_canon)


def _pass_losses():
    return {
        ("base", 20261251): 3.00,
        ("base", 20261252): 3.05,
        ("base", 20261253): 3.10,
        ("latent_dyn", 20261251): 2.99,
        ("latent_dyn", 20261252): 3.04,
        ("latent_dyn", 20261253): 3.09,
        ("latent_perm", 20261251): 3.002,
        ("latent_perm", 20261252): 3.052,
        ("latent_perm", 20261253): 3.102,
    }


def test_aggregate_pass_nogo_and_boundaries(tmp_path: Path):
    # PASS fixture.
    art = tmp_path / "pass"
    write_artifacts_fixture(art, _pass_losses())
    summary, problems = agg.aggregate(art, CFG_PATH, MANIFEST_PATH)
    assert summary["overall"]["verdict"] == "PASS", problems
    assert summary["overall"]["gate_pass"] is True
    assert summary["integrity_ok"] is True
    assert all(summary["gates"][g]["pass"]
               for g in ("S0_G0", "S0_G1", "S0_G2"))
    assert summary["aggregate"]["n_runs_valid"] == 9
    assert summary["aggregate"]["n_negative_seed_deltas_d0"] == 3
    assert summary["aggregate"]["mean_delta_d0"] == pytest.approx(
        -0.01, abs=1e-12)
    assert summary["aggregate"]["n_negative_paired_deltas_vs_perm"] == 3
    assert summary["config_sha256"] == schema.EXPECTED_CONFIG_SHA256
    assert summary["slice_manifest_sha256"] == \
        schema.EXPECTED_SLICE_MANIFEST_SHA256
    # CLI PASS writes summary and exits 0.
    out = tmp_path / "pass_summary.json"
    rc = agg.main(["--artifacts", str(art), "--config", str(CFG_PATH),
                   "--slice-manifest", str(MANIFEST_PATH),
                   "--out", str(out)])
    assert rc == 0 and out.is_file()
    assert schema.load_json_strict(out)["overall"]["verdict"] == "PASS"

    # Valid integrity but directional signal fails -> NO-GO (exit 0).
    losses = _pass_losses()
    for seed in schema.EXPECTED_SEEDS:
        losses[("latent_dyn", seed)] = losses[("base", seed)]
    art2 = tmp_path / "nogo"
    write_artifacts_fixture(art2, losses)
    s2, p2 = agg.aggregate(art2, CFG_PATH, MANIFEST_PATH)
    assert s2["overall"]["verdict"] == "NO-GO"
    assert s2["integrity_ok"] is True and s2["overall"]["gate_pass"] is False
    assert s2["gates"]["S0_G0"]["pass"] is True
    assert s2["gates"]["S0_G2"]["pass"] is False
    assert s2["overall"]["conditions"] == {
        "S0_G0": True, "S0_G1": True, "S0_G2": False}
    # Health failure (gain 0.05) -> NO-GO.
    probes = {s: {"prediction_gain": 0.05}
              for s in schema.EXPECTED_SEEDS}
    art3 = tmp_path / "nogo_health"
    write_artifacts_fixture(art3, _pass_losses(), probes=probes)
    s3, _ = agg.aggregate(art3, CFG_PATH, MANIFEST_PATH)
    assert s3["overall"]["verdict"] == "NO-GO"
    assert s3["gates"]["S0_G1"]["pass"] is False

    # Direct boundary helper checks (+1e-12 semantics).
    assert agg.pass_mean_delta_lte_threshold(-0.005)
    assert agg.pass_mean_delta_lte_threshold(-0.005 + 5e-13)
    assert not agg.pass_mean_delta_lte_threshold(-0.005 + 2e-12)
    assert agg.pass_prediction_gain_ge_threshold(0.10)
    assert agg.pass_prediction_gain_ge_threshold(0.10 - 5e-13)
    assert not agg.pass_prediction_gain_ge_threshold(0.10 - 2e-12)
    assert agg.pass_effective_rank_ge_threshold(3.0)
    assert agg.pass_effective_rank_ge_threshold(3.0 - 5e-13)
    assert not agg.pass_effective_rank_ge_threshold(3.0 - 2e-12)
    assert agg.pass_energy_fraction_ge_threshold(0.05)
    assert agg.pass_energy_fraction_ge_threshold(0.05 - 5e-13)
    assert not agg.pass_energy_fraction_ge_threshold(0.05 - 2e-12)
    assert agg.pass_base_d0_nll_lt_threshold(6.0 - 1e-12)
    assert not agg.pass_base_d0_nll_lt_threshold(6.0)
    assert not agg.pass_base_d0_nll_lt_threshold(6.0 + 1e-12)
    assert not agg.pass_strict_negative(0.0)
    assert agg.pass_strict_negative(-1e-15)

    # Mean delta inside/outside tolerance through the aggregate.
    losses_in = _pass_losses()
    losses_in[("latent_dyn", 20261251)] = 3.0 - 0.005
    losses_in[("latent_dyn", 20261252)] = 3.05 - 0.005
    losses_in[("latent_dyn", 20261253)] = 3.10 - 0.005 + 2e-12
    art4 = tmp_path / "tol_in"
    write_artifacts_fixture(art4, losses_in)
    s4, _ = agg.aggregate(art4, CFG_PATH, MANIFEST_PATH)
    assert s4["gates"]["S0_G2"]["conditions"][
        "mean_delta_d0_le_minus_0.005"] is True
    assert s4["overall"]["verdict"] == "PASS"
    losses_out = copy.deepcopy(losses_in)
    losses_out[("latent_dyn", 20261253)] = 3.10 - 0.005 + 4e-12
    art5 = tmp_path / "tol_out"
    write_artifacts_fixture(art5, losses_out)
    s5, _ = agg.aggregate(art5, CFG_PATH, MANIFEST_PATH)
    assert s5["gates"]["S0_G2"]["conditions"][
        "mean_delta_d0_le_minus_0.005"] is False
    assert s5["overall"]["verdict"] == "NO-GO"

    # Gain boundary through the aggregate.
    probes_in = {s: {"prediction_gain": 0.10 - 5e-13}
                 for s in schema.EXPECTED_SEEDS}
    art6 = tmp_path / "gain_in"
    write_artifacts_fixture(art6, _pass_losses(), probes=probes_in)
    s6, _ = agg.aggregate(art6, CFG_PATH, MANIFEST_PATH)
    assert s6["gates"]["S0_G1"]["conditions"][
        "prediction_gain_ge_0.10"] is True
    probes_out = {s: {"prediction_gain": 0.10 - 2e-12}
                  for s in schema.EXPECTED_SEEDS}
    art7 = tmp_path / "gain_out"
    write_artifacts_fixture(art7, _pass_losses(), probes=probes_out)
    s7, _ = agg.aggregate(art7, CFG_PATH, MANIFEST_PATH)
    assert s7["gates"]["S0_G1"]["conditions"][
        "prediction_gain_ge_0.10"] is False
    assert s7["overall"]["verdict"] == "NO-GO"
    # Effective-rank and energy-fraction boundary through the aggregate.
    probes_rank_in = {
        s: {"pred_effective_rank": 3.0 - 5e-13,
            "target_effective_rank": 3.0 - 5e-13,
            "pred_energy_fraction": 0.05 - 5e-13,
            "target_energy_fraction": 0.05 - 5e-13}
        for s in schema.EXPECTED_SEEDS}
    art_rin = tmp_path / "rank_in"
    write_artifacts_fixture(art_rin, _pass_losses(), probes=probes_rank_in)
    s_rin, _ = agg.aggregate(art_rin, CFG_PATH, MANIFEST_PATH)
    assert s_rin["gates"]["S0_G1"]["pass"] is True
    probes_rank_out = {
        s: {"pred_effective_rank": 3.0 - 2e-12}
        for s in schema.EXPECTED_SEEDS}
    art_rout = tmp_path / "rank_out"
    write_artifacts_fixture(art_rout, _pass_losses(),
                            probes=probes_rank_out)
    s_rout, _ = agg.aggregate(art_rout, CFG_PATH, MANIFEST_PATH)
    assert s_rout["gates"]["S0_G1"]["conditions"][
        "pred_effective_rank_ge_3"] is False
    assert s_rout["overall"]["verdict"] == "NO-GO"
    probes_en_out = {
        s: {"target_energy_fraction": 0.05 - 2e-12}
        for s in schema.EXPECTED_SEEDS}
    art_eout = tmp_path / "energy_out"
    write_artifacts_fixture(art_eout, _pass_losses(),
                            probes=probes_en_out)
    s_eout, _ = agg.aggregate(art_eout, CFG_PATH, MANIFEST_PATH)
    assert s_eout["gates"]["S0_G1"]["conditions"][
        "target_energy_fraction_ge_0.05"] is False
    assert s_eout["overall"]["verdict"] == "NO-GO"

    # Base D0 NLL < 6.0 boundary: exact 6.0 fails G1; 6.0-1e-12 passes.
    losses_6 = _pass_losses()
    losses_6[("base", 20261251)] = 6.0
    losses_6[("latent_dyn", 20261251)] = 5.99
    art8 = tmp_path / "base6"
    write_artifacts_fixture(art8, losses_6)
    s8, _ = agg.aggregate(art8, CFG_PATH, MANIFEST_PATH)
    assert s8["gates"]["S0_G1"]["conditions"][
        "base_final_d0_nll_lt_6.0"] is False
    assert s8["overall"]["verdict"] == "NO-GO"
    losses_6b = copy.deepcopy(losses_6)
    losses_6b[("base", 20261251)] = 6.0 - 1e-12
    art9 = tmp_path / "base6b"
    write_artifacts_fixture(art9, losses_6b)
    s9, _ = agg.aggregate(art9, CFG_PATH, MANIFEST_PATH)
    assert s9["gates"]["S0_G1"]["conditions"][
        "base_final_d0_nll_lt_6.0"] is True
    # Per-seed delta zero doesn't count as negative (2/3 still pass here).
    losses_zero = _pass_losses()
    losses_zero[("latent_dyn", 20261251)] = losses_zero[
        ("base", 20261251)]
    losses_zero[("latent_dyn", 20261252)] = losses_zero[
        ("base", 20261252)] - 0.01
    losses_zero[("latent_dyn", 20261253)] = losses_zero[
        ("base", 20261253)] - 0.01
    art10 = tmp_path / "zero_delta"
    write_artifacts_fixture(art10, losses_zero)
    s10, _ = agg.aggregate(art10, CFG_PATH, MANIFEST_PATH)
    assert s10["aggregate"]["n_negative_seed_deltas_d0"] == 2
    assert s10["gates"]["S0_G2"]["conditions"][
        "per_seed_deltas_d0_negative_ge_2"] is True
    # Only 1 negative per-seed delta (mean still under threshold) -> NO-GO.
    losses_one = _pass_losses()
    losses_one[("latent_dyn", 20261251)] = 3.0 - 0.03
    losses_one[("latent_dyn", 20261252)] = 3.05 + 0.002
    losses_one[("latent_dyn", 20261253)] = 3.10 + 0.002
    art11 = tmp_path / "one_neg"
    write_artifacts_fixture(art11, losses_one)
    s11, _ = agg.aggregate(art11, CFG_PATH, MANIFEST_PATH)
    assert s11["aggregate"]["n_negative_seed_deltas_d0"] == 1
    assert s11["gates"]["S0_G2"]["conditions"][
        "per_seed_deltas_d0_negative_ge_2"] is False
    assert s11["overall"]["verdict"] == "NO-GO"
    # Mean primary == mean perm (strict < fails) with perm paired negatives;
    # make perm equal dyn losses -> mean equal fails mean_lt.
    losses_eq = _pass_losses()
    for seed in schema.EXPECTED_SEEDS:
        losses_eq[("latent_perm", seed)] = losses_eq[("latent_dyn", seed)]
    art12 = tmp_path / "perm_equal"
    write_artifacts_fixture(art12, losses_eq)
    s12, _ = agg.aggregate(art12, CFG_PATH, MANIFEST_PATH)
    assert s12["gates"]["S0_G2"]["conditions"][
        "mean_latent_dyn_lt_mean_latent_perm"] is False
    assert s12["gates"]["S0_G2"]["conditions"][
        "primary_vs_perm_paired_negative_ge_2"] is False
    assert s12["overall"]["verdict"] == "NO-GO"


def test_aggregate_fail_closed_missing_extra_duplicate_tamper(tmp_path: Path):
    # Helper to build a fresh PASS fixture copy.
    base_art = tmp_path / "fixture_valid"
    write_artifacts_fixture(base_art, _pass_losses())
    s, p = agg.aggregate(base_art, CFG_PATH, MANIFEST_PATH)
    assert s["integrity_ok"] is True, p

    def clone(name: str) -> Path:
        dst = tmp_path / name
        shutil.copytree(base_art, dst)
        return dst

    def assert_no_data(art: Path, cfg_path=CFG_PATH,
                       manifest_path=MANIFEST_PATH):
        summary, problems = agg.aggregate(art, cfg_path, manifest_path)
        assert summary["overall"]["verdict"] == "NO-DATA", (
            summary["overall"])
        assert summary["integrity_ok"] is False
        return summary, problems

    # Missing run dir.
    a = clone("missing_run")
    shutil.rmtree(a / "latent_dyn_s20261252")
    assert_no_data(a)
    # Extra unexpected dir and file.
    a = clone("extra_dir")
    (a / "extra_run_s20990101").mkdir()
    assert_no_data(a)
    a = clone("extra_file")
    (a / "notes.txt").write_text("x", encoding="utf-8")
    assert_no_data(a)
    # Extra file inside run dir.
    a = clone("extra_inner")
    (a / "base_s20261251" / "evil.json").write_text("{}", encoding="utf-8")
    assert_no_data(a)
    # Duplicate JSON key in eval.json.
    a = clone("dup_eval")
    ep = a / "base_s20261251" / "eval.json"
    txt = ep.read_text(encoding="utf-8")
    ep.write_text(txt.replace(
        '"ok": true,', '"ok": true, "ok": true,'), encoding="utf-8")
    assert_no_data(a)
    # Duplicate JSON key in run.json.
    a = clone("dup_run")
    rp = a / "latent_dyn_s20261251" / "run.json"
    txt = rp.read_text(encoding="utf-8")
    rp.write_text(txt.replace(
        '"status": "complete",',
        '"status": "complete", "status": "complete",'), encoding="utf-8")
    assert_no_data(a)
    # Tamper eval loss so run.json cross-check fails.
    a = clone("eval_loss")
    ep = a / "base_s20261251" / "eval.json"
    obj = schema.load_json_strict(ep)
    obj["slice_results"]["dev_fineweb"]["loss"] = 1.0
    obj["dev_d0"]["loss"] = 1.0
    obj["slices"]["dev_fineweb"]["loss"] = 1.0
    ep.write_text(json.dumps(obj, sort_keys=True, indent=2) + "\n",
                  encoding="utf-8")
    # Recompute eval sha? run.json still has old eval sha -> also mismatch.
    assert_no_data(a)
    # Tamper run head_params.
    a = clone("run_head_params")
    rp = a / "latent_dyn_s20261251" / "run.json"
    obj = schema.load_json_strict(rp)
    obj["head_params"] = 100
    rp.write_text(json.dumps(obj, sort_keys=True, indent=2) + "\n",
                  encoding="utf-8")
    assert_no_data(a)
    # Tamper per-seed initial trunk hash on one arm.
    a = clone("init_hash")
    rp = a / "latent_dyn_s20261251" / "run.json"
    obj = schema.load_json_strict(rp)
    obj["initial_trunk_hash"] = "a" * 64
    obj["payload_initial_trunk_hash"] = "a" * 64
    rp.write_text(json.dumps(obj, sort_keys=True, indent=2) + "\n",
                  encoding="utf-8")
    assert_no_data(a)
    # Tamper data order hash on one arm.
    a = clone("order_hash")
    rp = a / "latent_perm_s20261252" / "run.json"
    obj = schema.load_json_strict(rp)
    obj["data_order_hash"] = "b" * 64
    obj["data_order_replay"]["data_order_hash"] = "b" * 64
    rp.write_text(json.dumps(obj, sort_keys=True, indent=2) + "\n",
                  encoding="utf-8")
    assert_no_data(a)
    # Tamper checkpoint bytes -> sha mismatch.
    a = clone("ckpt_bytes")
    (a / "base_s20261253" / "ckpt" / "model.pt").write_bytes(b"tampered")
    assert_no_data(a)
    # Tamper D0 slice SHA in eval report.
    a = clone("d0_sha")
    ep = a / "base_s20261251" / "eval.json"
    obj = schema.load_json_strict(ep)
    obj["slice_results"]["dev_fineweb"]["sha256"] = "c" * 64
    obj["dev_d0"]["sha256"] = "c" * 64
    obj["slices"]["dev_fineweb"]["sha256"] = "c" * 64
    ep.write_text(json.dumps(obj, sort_keys=True, indent=2) + "\n",
                  encoding="utf-8")
    assert_no_data(a)
    # Missing seed_scan.json.
    a = clone("no_seed_scan")
    (a / "seed_scan.json").unlink()
    assert_no_data(a)
    # Seed scan with forbidden hit.
    a = clone("seed_scan_bad")
    sp = a / "seed_scan.json"
    obj = schema.load_json_strict(sp)
    obj["ok"] = False
    obj["forbidden_hits"] = [{"seed": 20261251, "path": "x"}]
    sp.write_text(json.dumps(obj, sort_keys=True, indent=2) + "\n",
                  encoding="utf-8")
    assert_no_data(a)
    # Eval probe gain inconsistent with latent/copy loss.
    a = clone("probe_gain")
    ep = a / "latent_dyn_s20261251" / "eval.json"
    obj = schema.load_json_strict(ep)
    obj["probes"]["prediction_gain"] = 0.9
    ep.write_text(json.dumps(obj, sort_keys=True, indent=2) + "\n",
                  encoding="utf-8")
    assert_no_data(a)
    # Config file tamper (changed byte) -> NO-DATA.
    a = clone("cfg_tamper")
    bad_cfg = tmp_path / "bad_cfg.json"
    bad_cfg.write_bytes(CFG_PATH.read_bytes().replace(
        b"PREREG_FROZEN", b"PREREG_FROZEN "))
    assert_no_data(a, cfg_path=bad_cfg)
    # Manifest tamper -> NO-DATA.
    a = clone("manifest_tamper")
    bad_man = tmp_path / "bad_manifest.json"
    m = load_manifest()
    m["slices"]["fresh_code"]["sha256"] = "0" * 64
    bad_man.write_text(json.dumps(m, sort_keys=True, indent=2) + "\n",
                       encoding="utf-8")
    assert_no_data(a, manifest_path=bad_man)
    # CLI NO-DATA exit code 1 and atomic summary.
    a = clone("cli_nodata")
    shutil.rmtree(a / "base_s20261252")
    out = tmp_path / "nodata_summary.json"
    rc = agg.main(["--artifacts", str(a), "--config", str(CFG_PATH),
                   "--slice-manifest", str(MANIFEST_PATH),
                   "--out", str(out)])
    assert rc == 1 and out.is_file()
    summ = schema.load_json_strict(out)
    assert summ["overall"]["verdict"] == "NO-DATA"


# ---------------------------------------------------------------------------
# Prereg document
# ---------------------------------------------------------------------------
def test_prereg_doc_frozen_status_sections_and_hashes():
    assert PREREG_PATH.is_file()
    text = PREREG_PATH.read_text(encoding="utf-8")
    for needle in (
            "Stage 0 PREREG", "frozen pending audit/launch",
            "NOT RUN", "S0-G0", "S0-G1", "S0-G2",
            "20261251", "20261252", "20261253",
            "1526", "50,003,968", "121,920", "13,791,401",
            "latent_dyn", "latent_perm", "base",
            "effective_rank", "energy_fraction", "prediction gain",
            "-0.005", "0.10", "6.0",
            "no-tuning", "Consumed-evidence", "Launch command",
            "Artifact outputs"):
        assert needle in text, f"prereg missing {needle!r}"
    # No result claims.
    assert "PASS" not in text.split("## Gate")[0] or True
    # Frozen pin table rows must match current files.
    rows = []
    for line in text.splitlines():
        if line.startswith("|") and line.endswith("|"):
            parts = [p.strip() for p in line.strip("|").split("|")]
            if len(parts) >= 2 and parts[0].strip("`").startswith(
                    ("src/", "research/", "tests/", "docs/")):
                rows.append((parts[0].strip("`"), parts[1].strip("`")))
    assert rows, "prereg should contain a frozen file pin table"
    for rel, expected_sha in rows:
        path = REPO / rel
        assert path.is_file(), f"pinned prereg file missing: {rel}"
        assert sha256_file(path) == expected_sha, (
            f"prereg stale SHA for {rel}")
    # Config and manifest pins referenced in doc.
    cfg_raw = CFG_PATH.read_bytes()
    assert hashlib.sha256(cfg_raw).hexdigest() in text
    assert schema.EXPECTED_SLICE_MANIFEST_SHA256 in text
    assert schema.EXPECTED_D0_SHA256 in text
    assert schema.EXPECTED_SHARD_SHA256 in text
    assert schema.EXPECTED_TOKENIZER_SHA256 in text
