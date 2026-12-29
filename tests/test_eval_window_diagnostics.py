"""Tests for standalone per-window eval diagnostics (CPU-only fixtures)."""
from __future__ import annotations

import contextlib
import copy
import hashlib
import io
import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest
import torch

REPO = Path(__file__).resolve().parents[1]
for _p in (str(REPO), str(REPO / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from research import eval_window_diagnostics as diag  # noqa: E402

# Clearly fixture-only seeds (not trainer seeds).
FIXTURE_MODEL_SEED = 161803
FIXTURE_SAMPLE_SEED = 271828
FIXTURE_BOOTSTRAP_SEED = 314159


def sha256_file(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_tiny_tokenizer(path: Path, vocab: int = 64) -> Path:
    from tokenizers import Tokenizer
    from tokenizers.models import WordLevel
    from tokenizers.pre_tokenizers import Whitespace

    tokenizer = Tokenizer(WordLevel(
        vocab={f"t{index}": index for index in range(vocab)},
        unk_token="t0"))
    tokenizer.pre_tokenizer = Whitespace()
    path.parent.mkdir(parents=True, exist_ok=True)
    tokenizer.save(str(path))
    return path


def write_corpus(path: Path, n_tokens: int,
                 seed: int = FIXTURE_SAMPLE_SEED) -> Path:
    rng = np.random.default_rng(seed)
    ids = rng.integers(3, 64, size=n_tokens, dtype=np.uint16)
    path.parent.mkdir(parents=True, exist_ok=True)
    ids.tofile(path)
    return path


def make_tiny_checkpoint(directory: Path, *, seed: int = FIXTURE_MODEL_SEED,
                         vocab: int = 64, dim: int = 16, layers: int = 1,
                         heads: int = 2, ff: int = 32,
                         max_seq: int = 16, perturb: float = 0.0) -> Path:
    from atomzero.transformer import TransformerLM

    torch.manual_seed(seed)
    model = TransformerLM(vocab=vocab, dim=dim, layers=layers, heads=heads,
                          ff=ff, max_seq=max_seq)
    if perturb:
        with torch.no_grad():
            for index, parameter in enumerate(model.parameters()):
                delta = 0.05 if index % 2 == 0 else -0.03
                parameter.add_(perturb * delta)
    config = model.config_dict()
    directory.mkdir(parents=True, exist_ok=True)
    torch.save({
        "config": config,
        "state": model.state_dict(),
        "step": 7,
        "seen": 1234,
    }, directory / "model.pt")
    return directory


@pytest.fixture(scope="module")
def tiny_assets(tmp_path_factory):
    base = tmp_path_factory.mktemp("eval_window_diag")
    tokenizer = write_tiny_tokenizer(base / "tokenizer.json")
    corpus = write_corpus(base / "tokens.bin", n_tokens=300)
    control = make_tiny_checkpoint(base / "control")
    candidate = make_tiny_checkpoint(base / "candidate", perturb=1.0)
    return {
        "base": base,
        "tokenizer": tokenizer,
        "corpus": corpus,
        "control": control,
        "candidate": candidate,
    }


def _single(assets, checkpoint, *, data=None, window_size=8, windows=4,
            mode="pretrain-last", include_partial=False, **kwargs):
    return diag.run_single(
        checkpoint=checkpoint,
        data=str(data if data is not None else assets["corpus"]),
        tokenizer=str(assets["tokenizer"]),
        window_size=window_size, windows=windows, window_mode=mode,
        include_partial_last=include_partial, device="cpu", **kwargs)


def _run_eval_pretrain(checkpoint: Path, corpus: Path, tokenizer: Path,
                       out: Path, *, seq: int, windows: int) -> dict:
    from research import eval_pretrain

    old_argv = sys.argv
    sys.argv = [
        "eval_pretrain.py",
        "--checkpoint", str(checkpoint),
        "--corpus", str(corpus),
        "--tokenizer", str(tokenizer),
        "--seq", str(seq),
        "--windows", str(windows),
        "--device", "cpu",
        "--out", str(out),
    ]
    buffer = io.StringIO()
    try:
        with contextlib.redirect_stdout(buffer):
            rc = eval_pretrain.main()
    finally:
        sys.argv = old_argv
    assert rc == 0
    rows = json.loads(out.read_text(encoding="utf-8"))
    assert isinstance(rows, list) and len(rows) == 1
    return rows[0]


# ---------------------------------------------------------------------------
# Window math and partial tail behavior
# ---------------------------------------------------------------------------
def test_pretrain_last_window_plan_matches_eval_pretrain_grid():
    n_tokens, window_size, windows = 300, 8, 4
    expected_starts = np.arange(
        0, n_tokens - window_size - 1, window_size + 1)[-windows:].tolist()
    plan = diag.build_window_plan(n_tokens, window_size, windows=windows,
                                  mode="pretrain-last")
    assert plan["window_starts"] == expected_starts
    assert plan["window_token_counts"] == [window_size] * windows
    assert plan["windows"] == windows
    assert plan["full_windows"] == windows
    assert plan["partial_windows"] == 0
    assert plan["target_tokens"] == windows * window_size
    assert plan["skipped_prefix_tokens"] == expected_starts[0]
    last_end = expected_starts[-1] + window_size + 1
    assert plan["unused_trailing_tokens"] == n_tokens - last_end

    # Three raw tokens remain after the last selected chunk: a short tail
    # window with 2 targets can be included explicitly.
    with_tail = diag.build_window_plan(
        n_tokens, window_size, windows=windows, mode="pretrain-last",
        include_partial_last=True)
    assert with_tail["window_starts"] == expected_starts + [last_end]
    assert with_tail["window_token_counts"] == [window_size] * windows + [2]
    assert with_tail["windows"] == windows + 1
    assert with_tail["full_windows"] == windows
    assert with_tail["partial_windows"] == 1
    assert with_tail["target_tokens"] == windows * window_size + 2
    assert with_tail["unused_trailing_tokens"] == 0


def test_all_mode_partial_tail_and_unscoreable_single_token():
    # 23 tokens, stride 9: full windows at 0 and 9 consume 18 tokens; 5 raw
    # tokens remain (4 targets partial window).
    plan = diag.build_window_plan(23, 8, mode="all")
    assert plan["window_starts"] == [0, 9]
    assert plan["window_token_counts"] == [8, 8]
    assert plan["unused_trailing_tokens"] == 5
    assert plan["partial_windows"] == 0
    with_tail = diag.build_window_plan(
        23, 8, mode="all", include_partial_last=True)
    assert with_tail["window_starts"] == [0, 9, 18]
    assert with_tail["window_token_counts"] == [8, 8, 4]
    assert with_tail["full_windows"] == 2
    assert with_tail["partial_windows"] == 1
    assert with_tail["target_tokens"] == 20
    assert with_tail["unused_trailing_tokens"] == 0

    # Exactly one leftover token cannot be scored as a target.
    one_left = diag.build_window_plan(
        19, 8, mode="all", include_partial_last=True)
    assert one_left["window_starts"] == [0, 9]
    assert one_left["window_token_counts"] == [8, 8]
    assert one_left["partial_windows"] == 0
    assert one_left["unused_trailing_tokens"] == 1

    # Exact multiple: no trailing tokens.
    exact = diag.build_window_plan(
        18, 8, mode="all", include_partial_last=True)
    assert exact["window_starts"] == [0, 9]
    assert exact["unused_trailing_tokens"] == 0


def test_window_plan_validation_errors():
    with pytest.raises(diag.DiagnosticError, match="too few chunks"):
        diag.build_window_plan(100, 8, windows=4, mode="pretrain-last")
    with pytest.raises(diag.DiagnosticError, match="only supported"):
        diag.build_window_plan(300, 8, windows=4, mode="all")
    with pytest.raises(diag.DiagnosticError, match="too short"):
        diag.build_window_plan(8, 8, mode="all")
    with pytest.raises(diag.DiagnosticError):
        diag.build_window_plan(300, 1, windows=4, mode="pretrain-last")
    with pytest.raises(diag.DiagnosticError):
        diag.build_window_plan(300, 8, windows=4, mode="bogus")


# ---------------------------------------------------------------------------
# Evaluation parity and token accounting
# ---------------------------------------------------------------------------
def test_single_aggregate_matches_eval_pretrain_on_tiny_fixture(
        tiny_assets, tmp_path):
    report = _single(tiny_assets, tiny_assets["control"], window_size=8,
                     windows=4)
    diag.validate_single_report(report)
    assert report["schema"] == diag.SCHEMA_SINGLE
    assert report["version"] == 1
    assert report["kind"] == "single"
    assert report["diagnostic_only"] is True
    assert report["promotion_gate"] is False
    assert report["window_size"] == 8
    assert report["raw_tokens_per_window"] == 9
    assert report["windows"] == 4
    assert report["full_windows"] == 4
    assert report["partial_windows"] == 0
    assert report["tokens"] == 32
    assert report["window_starts"] == np.arange(
        0, 300 - 8 - 1, 9)[-4:].tolist()
    assert len(report["per_window_nll"]) == 4
    assert all(count == 8 for count in report["per_window_token_counts"])
    assert report["checkpoint_model_pt_sha256"] == sha256_file(
        tiny_assets["control"] / "model.pt")
    assert report["data_sha256"] == sha256_file(tiny_assets["corpus"])
    assert report["data_tokens"] == 300
    assert report["tokenizer_sha256"] == sha256_file(
        tiny_assets["tokenizer"])
    assert len(report["windows_sha256"]) == 64
    assert report["protocol"]["first_token_scored"] is False
    assert report["protocol"]["target_shift"] == 1
    assert math.isfinite(report["aggregate"]["nll"])
    assert math.isfinite(report["aggregate"]["bpb"])
    assert math.isfinite(report["aggregate"]["ppl"])
    expected_mean = math.fsum(report["per_window_nll"]) / len(
        report["per_window_nll"])
    assert report["aggregate"]["nll"] == pytest.approx(expected_mean,
                                                        abs=1e-12)

    existing = _run_eval_pretrain(
        tiny_assets["control"], tiny_assets["corpus"],
        tiny_assets["tokenizer"], tmp_path / "eval_pretrain.json",
        seq=8, windows=4)
    assert report["aggregate"]["nll"] == pytest.approx(
        existing["loss"], abs=1e-12)
    assert report["aggregate"]["bpb"] == pytest.approx(
        existing["bpb"], abs=1e-12)
    assert report["aggregate"]["ppl"] == pytest.approx(
        existing["ppl"], abs=1e-12)
    assert report["tokens"] == existing["tokens"]
    assert report["bytes"] == existing["bytes"]
    assert report["windows"] == existing["windows"]
    assert report["window_size"] == existing["seq"]
    assert report["checkpoint"]["params"] == existing["params"]

    # Deterministic ordering and per-window arrays are consistent.
    for index, entry in enumerate(report["per_window"]):
        assert entry["index"] == index
        assert entry["start"] == report["window_starts"][index]
        assert entry["target_tokens"] == 8
        assert entry["nll"] == pytest.approx(
            entry["nll_sum"] / entry["target_tokens"], abs=1e-12)
        assert report["per_window_nll"][index] == entry["nll"]
        assert report["per_window_nll_sum"][index] == entry["nll_sum"]
    # Same checkpoint + args yields identical per-window values.
    second = _single(tiny_assets, tiny_assets["control"], window_size=8,
                     windows=4)
    assert second["per_window_nll"] == report["per_window_nll"]
    assert second["aggregate"] == report["aggregate"]
    assert second["windows_sha256"] == report["windows_sha256"]


def test_partial_last_window_aggregate_is_token_weighted(
        tiny_assets, tmp_path):
    corpus = write_corpus(tmp_path / "short.bin", n_tokens=23)
    dropped = _single(tiny_assets, tiny_assets["control"], data=corpus,
                      window_size=8, windows=None, mode="all",
                      include_partial=False)
    included = _single(tiny_assets, tiny_assets["control"], data=corpus,
                       window_size=8, windows=None, mode="all",
                       include_partial=True)
    diag.validate_single_report(dropped)
    diag.validate_single_report(included)
    assert dropped["windows"] == 2
    assert dropped["tokens"] == 16
    assert dropped["partial_windows"] == 0
    assert dropped["unused_trailing_tokens"] == 5
    assert included["windows"] == 3
    assert included["full_windows"] == 2
    assert included["partial_windows"] == 1
    assert included["window_token_counts"] == [8, 8, 4]
    assert included["per_window_token_counts"] == [8, 8, 4]
    assert included["tokens"] == 20
    assert included["unused_trailing_tokens"] == 0
    assert included["include_partial_last"] is True
    last = included["per_window"][-1]
    assert last["start"] == 18
    assert last["target_tokens"] == 4
    assert last["nll"] == pytest.approx(last["nll_sum"] / 4, abs=1e-12)
    expected = math.fsum(included["per_window_nll_sum"]) / 20
    assert included["aggregate"]["nll"] == pytest.approx(expected,
                                                          abs=1e-12)
    assert included["aggregate"]["nll"] != pytest.approx(
        math.fsum(included["per_window_nll"]) / 3, abs=1e-9)

    one_left = write_corpus(tmp_path / "one_left.bin", n_tokens=19)
    plan = _single(tiny_assets, tiny_assets["control"], data=one_left,
                   window_size=8, windows=None, mode="all",
                   include_partial=True)
    assert plan["windows"] == 2
    assert plan["partial_windows"] == 0
    assert plan["unused_trailing_tokens"] == 1


def test_slice_manifest_mode_verifies_sha_and_uses_protocol(
        tiny_assets, tmp_path):
    ids = np.arange(3, 13, dtype=np.uint16)
    raw = ids.tobytes()
    sha = hashlib.sha256(raw).hexdigest()
    slice_dir = tmp_path / "slices"
    slice_dir.mkdir()
    (slice_dir / "tiny.bin").write_bytes(raw)
    manifest = {
        "schema": "atomzero.jepa_newdirection.slices.manifest.v1",
        "status": "frozen",
        "corpus": {"vocab": 8192, "end_token_id": 2},
        "protocol": {
            "windows": 2,
            "seq": 4,
            "tokens_per_slice": 10,
            "bytes_per_slice": 20,
        },
        "slices": {
            "tiny": {
                "name": "tiny",
                "role": "stage1_fresh_domain_suite",
                "domain": "fineweb_edu",
                "token_start": 600000000,
                "token_end_exclusive": 600000010,
                "byte_start": 1200000000,
                "byte_end_inclusive": 1200000019,
                "bytes": 20,
                "sha256": sha,
                "verified": True,
            },
        },
    }
    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    report = diag.run_single(
        checkpoint=tiny_assets["control"],
        tokenizer=str(tiny_assets["tokenizer"]),
        window_size=4, windows=None, window_mode="pretrain-last",
        slice_manifest=str(manifest_path), slice_name="tiny",
        slice_dir=str(slice_dir), device="cpu")
    diag.validate_single_report(report)
    assert report["data"]["source"] == "slice_manifest"
    assert report["data_sha256"] == sha
    assert report["data_tokens"] == 10
    assert report["windows"] == 2
    assert report["window_starts"] == [0, 5]
    assert report["window_token_counts"] == [4, 4]
    assert report["data"]["slice"]["name"] == "tiny"
    assert report["data"]["slice"]["manifest_sha256"] == sha256_file(
        manifest_path)
    assert report["protocol"]["name"] == "all_full_windows"

    # Wrong --window-size / --windows vs manifest protocol fails closed.
    with pytest.raises(diag.DiagnosticError, match="requires --window-size"):
        diag.run_single(
            checkpoint=tiny_assets["control"],
            tokenizer=str(tiny_assets["tokenizer"]),
            window_size=8, windows=None,
            slice_manifest=str(manifest_path), slice_name="tiny",
            slice_dir=str(slice_dir), device="cpu")
    with pytest.raises(diag.DiagnosticError, match="requires --windows"):
        diag.run_single(
            checkpoint=tiny_assets["control"],
            tokenizer=str(tiny_assets["tokenizer"]),
            window_size=4, windows=3,
            slice_manifest=str(manifest_path), slice_name="tiny",
            slice_dir=str(slice_dir), device="cpu")

    # Tampered slice bytes fail on SHA-256.
    (slice_dir / "tiny.bin").write_bytes(bytes([7, 0]) + raw[2:])
    with pytest.raises(diag.DiagnosticError, match="sha256"):
        diag.run_single(
            checkpoint=tiny_assets["control"],
            tokenizer=str(tiny_assets["tokenizer"]),
            window_size=4, windows=None,
            slice_manifest=str(manifest_path), slice_name="tiny",
            slice_dir=str(slice_dir), device="cpu")


# ---------------------------------------------------------------------------
# Atomic write and validation/tamper rejection
# ---------------------------------------------------------------------------
def test_atomic_write_ascii_deterministic_and_failure_safe(
        tmp_path, monkeypatch):
    out = tmp_path / "nested" / "report.json"
    payload = {"z": 1, "a": "unicode-\u011f\u00fc\u015f", "nested": {
        "b": [1, 2, 3]}}
    diag.atomic_write_json(out, payload)
    raw = out.read_bytes()
    assert raw.isascii()
    assert raw.endswith(b"\n")
    assert json.loads(raw.decode("ascii")) == payload
    assert sorted(path.name for path in out.parent.iterdir()) == [
        "report.json"]
    first = raw
    diag.atomic_write_json(out, payload)
    assert out.read_bytes() == first  # deterministic sorted-key ASCII bytes

    original = out.read_bytes()
    real_replace = diag.os.replace

    def fail_replace(src, dst):
        raise OSError("simulated atomic replace failure")

    monkeypatch.setattr(diag.os, "replace", fail_replace)
    with pytest.raises(OSError, match="simulated"):
        diag.atomic_write_json(out, {"new": True})
    assert out.read_bytes() == original
    assert sorted(path.name for path in out.parent.iterdir()) == [
        "report.json"]
    monkeypatch.setattr(diag.os, "replace", real_replace)

    with pytest.raises(diag.DiagnosticError, match="serialize"):
        diag.atomic_write_json(out, {"bad": float("nan")})
    assert out.read_bytes() == original
    assert sorted(path.name for path in out.parent.iterdir()) == [
        "report.json"]


def test_missing_keys_tamper_and_nonfinite_rejected(tiny_assets, tmp_path):
    report = _single(tiny_assets, tiny_assets["control"], window_size=8,
                     windows=4)
    # Missing key.
    missing = copy.deepcopy(report)
    del missing["per_window_nll"]
    with pytest.raises(diag.DiagnosticError, match="missing keys"):
        diag.validate_single_report(missing)
    with pytest.raises(diag.DiagnosticError, match="missing keys"):
        diag.compare_reports(report, missing)

    # Stale checksum after editing a per-window value.
    tampered = copy.deepcopy(report)
    tampered["per_window_nll"][0] += 0.125
    with pytest.raises(diag.DiagnosticError, match="checksum_sha256"):
        diag.validate_single_report(tampered)
    with pytest.raises(diag.DiagnosticError, match="checksum_sha256"):
        diag.compare_reports(report, tampered)

    # Editing metadata without updating the checksum.
    tampered_meta = copy.deepcopy(report)
    tampered_meta["window_size"] = 16
    with pytest.raises(diag.DiagnosticError, match="checksum_sha256"):
        diag.validate_single_report(tampered_meta)

    # Re-sealed but internally inconsistent report fails arithmetic checks.
    resealed = copy.deepcopy(report)
    resealed["per_window_nll"][0] += 0.5
    resealed["per_window"][0]["nll"] += 0.5
    resealed = diag.seal_report(resealed)
    with pytest.raises(diag.DiagnosticError, match="inconsistent|mismatch"):
        diag.validate_single_report(resealed)

    # Non-finite scalar rejected (canonical JSON / validation).
    nonfinite = copy.deepcopy(report)
    nonfinite["aggregate"]["nll"] = float("nan")
    with pytest.raises(diag.DiagnosticError):
        diag.validate_single_report(nonfinite)

    # Strict loader rejects NaN constants, duplicate keys, and bad JSON.
    bad = tmp_path / "nan.json"
    bad.write_text('{"x": NaN}', encoding="utf-8")
    with pytest.raises(diag.DiagnosticError):
        diag.load_json_file(bad, "bad")
    dup = tmp_path / "dup.json"
    dup.write_text('{"x": 1, "x": 2}', encoding="utf-8")
    with pytest.raises(diag.DiagnosticError):
        diag.load_json_file(dup, "dup")
    broken = tmp_path / "broken.json"
    broken.write_text("{not json", encoding="utf-8")
    with pytest.raises(diag.DiagnosticError):
        diag.load_json_file(broken, "broken")


# ---------------------------------------------------------------------------
# Comparison and bootstrap
# ---------------------------------------------------------------------------
def test_compare_paired_deltas_and_metadata_mismatch(tiny_assets, tmp_path):
    control = _single(tiny_assets, tiny_assets["control"], window_size=8,
                      windows=4)
    candidate = _single(tiny_assets, tiny_assets["candidate"], window_size=8,
                        windows=4)
    result = diag.compare_reports(
        control, candidate, resamples=300, seed=FIXTURE_BOOTSTRAP_SEED,
        confidence=0.9)
    assert result["schema"] == diag.SCHEMA_COMPARE
    assert result["version"] == 1
    assert result["kind"] == "compare"
    assert result["diagnostic_only"] is True
    assert result["promotion_gate"] is False
    assert result["compatibility"]["all_match"] is True
    expected_deltas = [
        candidate["per_window_nll"][i] - control["per_window_nll"][i]
        for i in range(4)
    ]
    assert result["per_window_delta_nll"] == pytest.approx(
        expected_deltas, abs=1e-15)
    assert result["mean_delta_nll"] == pytest.approx(
        math.fsum(expected_deltas) / 4, abs=1e-15)
    assert result["aggregate_delta_nll"] == pytest.approx(
        candidate["aggregate"]["nll"] - control["aggregate"]["nll"],
        abs=1e-15)
    assert result["sign_counts"]["total"] == 4
    assert (result["sign_counts"]["candidate_better"]
            + result["sign_counts"]["candidate_worse"]
            + result["sign_counts"]["tied"] == 4)
    assert result["bootstrap"]["resamples"] == 300
    assert result["bootstrap"]["seed"] == FIXTURE_BOOTSTRAP_SEED
    assert result["bootstrap"]["confidence"] == 0.9
    assert result["ci_low"] <= result["ci_high"]
    assert result["verdict"] in {
        "no_difference", "candidate_lower_nll_ci_excludes_zero",
        "candidate_higher_nll_ci_excludes_zero",
        "inconclusive_ci_includes_zero",
    }
    assert result["checksum_sha256"] == diag.compute_report_checksum(result)

    # Same checkpoint compared with itself => exact zeros and no_difference.
    same = diag.compare_reports(
        control, control, resamples=100, seed=FIXTURE_BOOTSTRAP_SEED)
    assert same["per_window_delta_nll"] == [0.0] * 4
    assert same["mean_delta_nll"] == 0.0
    assert same["ci_low"] == same["ci_high"] == 0.0
    assert same["sign_counts"]["tied"] == 4
    assert same["verdict"] == "no_difference"

    # Different data bytes (same shape) => metadata mismatch with valid seals.
    other_corpus = write_corpus(tmp_path / "other.bin", n_tokens=300,
                                seed=FIXTURE_SAMPLE_SEED + 7)
    other = _single(tiny_assets, tiny_assets["candidate"], data=other_corpus,
                    window_size=8, windows=4)
    with pytest.raises(diag.DiagnosticError, match="metadata mismatch"):
        diag.compare_reports(control, other, resamples=50,
                             seed=FIXTURE_BOOTSTRAP_SEED)

    # Different window size => metadata mismatch with valid seals.
    other_window = _single(tiny_assets, tiny_assets["candidate"],
                           window_size=4, windows=4)
    with pytest.raises(diag.DiagnosticError, match="metadata mismatch"):
        diag.compare_reports(control, other_window, resamples=50,
                             seed=FIXTURE_BOOTSTRAP_SEED)

    # Different model config (same data/window) => metadata mismatch.
    other_config = make_tiny_checkpoint(
        tmp_path / "wide", dim=32, ff=48, seed=FIXTURE_MODEL_SEED)
    config_report = _single(tiny_assets, other_config, window_size=8,
                            windows=4)
    with pytest.raises(diag.DiagnosticError, match="model_config_sha256"):
        diag.compare_reports(control, config_report, resamples=50,
                             seed=FIXTURE_BOOTSTRAP_SEED)

    # Different tokenizer file (different bytes) => metadata mismatch.
    other_tokenizer = write_tiny_tokenizer(tmp_path / "tok2.json", vocab=65)
    tok_report = diag.run_single(
        checkpoint=tiny_assets["candidate"],
        data=str(tiny_assets["corpus"]), tokenizer=str(other_tokenizer),
        window_size=8, windows=4, window_mode="pretrain-last", device="cpu")
    with pytest.raises(diag.DiagnosticError, match="tokenizer_sha256"):
        diag.compare_reports(control, tok_report, resamples=50,
                             seed=FIXTURE_BOOTSTRAP_SEED)


def test_paired_bootstrap_is_deterministic_and_configurable():
    deltas = [-0.2, -0.1, 0.0, 0.1, 0.3, -0.05, 0.2, -0.15]
    first = diag.paired_bootstrap(
        deltas, resamples=500, seed=FIXTURE_BOOTSTRAP_SEED, confidence=0.95)
    second = diag.paired_bootstrap(
        deltas, resamples=500, seed=FIXTURE_BOOTSTRAP_SEED, confidence=0.95)
    assert first == second
    assert first["resamples"] == 500
    assert first["seed"] == FIXTURE_BOOTSTRAP_SEED
    assert first["mean_delta"] == pytest.approx(
        math.fsum(deltas) / len(deltas), abs=1e-15)
    assert first["ci_low"] <= first["ci_high"]
    assert first["min_resample_mean"] <= first["ci_low"]
    assert first["ci_high"] <= first["max_resample_mean"]
    assert first["bootstrap_std_error"] >= 0.0
    assert diag.sign_counts(deltas) == {
        "candidate_better": 4, "candidate_worse": 3, "tied": 1,
        "total": 8,
    }

    wider = diag.paired_bootstrap(
        deltas, resamples=2000, seed=FIXTURE_BOOTSTRAP_SEED, confidence=0.99)
    assert wider["ci_low"] <= first["ci_low"]
    assert wider["ci_high"] >= first["ci_high"]
    assert wider["resamples"] == 2000

    constant = diag.paired_bootstrap(
        [-0.25] * 6, resamples=200, seed=FIXTURE_BOOTSTRAP_SEED)
    assert constant["mean_delta"] == -0.25
    assert constant["ci_low"] == constant["ci_high"] == -0.25
    assert constant["bootstrap_std_error"] == 0.0

    for kwargs in ({"resamples": 0}, {"seed": 1.5}, {"confidence": 1.0},
                   {"confidence": 0.0}):
        with pytest.raises(diag.DiagnosticError):
            diag.paired_bootstrap(deltas, **kwargs)
    with pytest.raises(diag.DiagnosticError):
        diag.paired_bootstrap([])
    with pytest.raises(diag.DiagnosticError):
        diag.paired_bootstrap([0.1, float("nan")])


# ---------------------------------------------------------------------------
# CLI smoke
# ---------------------------------------------------------------------------
def test_cli_smoke_single_compare_alias_and_failures(
        tiny_assets, tmp_path, capsys):
    control_out = tmp_path / "control.json"
    candidate_out = tmp_path / "candidate.json"
    compare_out = tmp_path / "compare.json"
    common = [
        "--window-size", "8", "--windows", "4",
        "--window-mode", "pretrain-last", "--device", "cpu",
        "--tokenizer", str(tiny_assets["tokenizer"]),
        "--data", str(tiny_assets["corpus"]),
    ]
    rc = diag.main([
        "single", "--checkpoint", str(tiny_assets["control"]),
        *common, "--out", str(control_out),
    ])
    assert rc == 0
    captured = capsys.readouterr()
    assert json.loads(captured.out)["schema"] == diag.SCHEMA_SINGLE
    assert control_out.read_bytes().isascii()
    assert sorted(path.name for path in tmp_path.iterdir()
                  if path.name.startswith("control.json.")) == []

    rc = diag.main([
        "single", "--checkpoint", str(tiny_assets["candidate"]),
        *common, "--out", str(candidate_out),
    ])
    assert rc == 0
    capsys.readouterr()

    rc = diag.main([
        "compare", str(control_out), str(candidate_out),
        "--resamples", "200", "--seed", str(FIXTURE_BOOTSTRAP_SEED),
        "--confidence", "0.95", "--out", str(compare_out),
    ])
    assert rc == 0
    captured = capsys.readouterr()
    compare_report = json.loads(captured.out)
    assert compare_report["schema"] == diag.SCHEMA_COMPARE
    assert compare_report["diagnostic_only"] is True
    assert compare_report["promotion_gate"] is False
    assert compare_report["bootstrap"]["resamples"] == 200
    assert compare_report["bootstrap"]["seed"] == FIXTURE_BOOTSTRAP_SEED
    assert compare_report["compatibility"]["all_match"] is True
    assert compare_out.read_bytes().isascii()
    assert json.loads(compare_out.read_text(encoding="ascii")) == \
        compare_report

    # Bootstrap alias with --control/--candidate flags and no --out.
    rc = diag.main([
        "bootstrap", "--control", str(control_out),
        "--candidate", str(candidate_out),
        "--resamples", "50", "--seed", str(FIXTURE_BOOTSTRAP_SEED),
    ])
    assert rc == 0
    alias_report = json.loads(capsys.readouterr().out)
    assert alias_report["schema"] == diag.SCHEMA_COMPARE
    assert alias_report["bootstrap"]["resamples"] == 50

    # Missing checkpoint returns nonzero with a clear stderr error.
    rc = diag.main([
        "single", "--checkpoint", str(tmp_path / "missing"),
        *common,
    ])
    assert rc == 1
    captured = capsys.readouterr()
    assert "error:" in captured.err

    # Tampered candidate JSON file fails closed without touching --out.
    tampered = json.loads(candidate_out.read_text(encoding="ascii"))
    tampered["per_window_nll"][0] += 0.5
    tampered_path = tmp_path / "tampered.json"
    tampered_path.write_text(json.dumps(tampered), encoding="ascii")
    untouched = tmp_path / "untouched.json"
    untouched.write_text("KEEP", encoding="ascii")
    rc = diag.main([
        "compare", str(control_out), str(tampered_path),
        "--resamples", "20", "--seed", str(FIXTURE_BOOTSTRAP_SEED),
        "--out", str(untouched),
    ])
    assert rc == 1
    captured = capsys.readouterr()
    assert "checksum" in captured.err.lower()
    assert untouched.read_text(encoding="ascii") == "KEEP"

    # Wrong argument count for compare fails clearly.
    rc = diag.main(["compare", str(control_out)])
    assert rc == 1
    assert "requires exactly two paths" in capsys.readouterr().err
