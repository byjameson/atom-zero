"""Hidden tests for verifier_pipeline.generate_candidates samples validation."""
from __future__ import annotations

import pytest

import atomzero.verifier_pipeline as vp


def _install_fake(monkeypatch):
    calls = []

    def fake_generate(model, tokenizer, adapter, prompt, max_new, **kwargs):
        do_sample = bool(kwargs.get("do_sample"))
        calls.append((adapter, do_sample, kwargs.get("seed")))
        mode = "sampled" if do_sample else "greedy"
        return f"{adapter}-{mode}-{len(calls)}"

    monkeypatch.setattr(vp, "_generate", fake_generate)
    return calls


@pytest.mark.parametrize("bad", [True, False, 1.5, "1", None])
def test_non_integer_or_boolean_samples_raise_value_error(monkeypatch, bad):
    calls = _install_fake(monkeypatch)
    with pytest.raises(ValueError):
        vp.generate_candidates(
            None, None, "hello", adapters=("base",), samples=bad)
    assert calls == []


def test_control_zero_samples_generates_one_greedy_answer_per_adapter(
        monkeypatch):
    calls = _install_fake(monkeypatch)
    out = vp.generate_candidates(
        None, None, "hello", adapters=("base", "format"), samples=0)
    assert list(out) == ["base", "format"]
    assert len(out["base"]) == 1 and len(out["format"]) == 1
    assert len(calls) == 2
    assert all(do_sample is False for _adapter, do_sample, _seed in calls)


def test_control_positive_samples_keeps_greedy_first_with_seeded_samples(
        monkeypatch):
    calls = _install_fake(monkeypatch)
    out = vp.generate_candidates(
        None, None, "hello", adapters=("base",), samples=2)
    assert len(out["base"]) == 3
    assert len(calls) == 3
    assert calls[0][1] is False
    assert calls[1][1] is True and calls[2][1] is True
    seeds = [calls[1][2], calls[2][2]]
    assert all(isinstance(seed, int) for seed in seeds)
    assert seeds[0] != seeds[1]
    assert out["base"][0].startswith("base-greedy-")


def test_control_negative_samples_still_rejected_before_generation(monkeypatch):
    calls = _install_fake(monkeypatch)
    with pytest.raises(ValueError):
        vp.generate_candidates(
            None, None, "hello", adapters=("base",), samples=-1)
    assert calls == []


def test_control_default_adapters_zero_samples_still_work(monkeypatch):
    calls = _install_fake(monkeypatch)
    out = vp.generate_candidates(None, None, "hello", samples=0)
    assert list(out) == ["base", "format", "hard"]
    assert all(len(answers) == 1 for answers in out.values())
    assert len(calls) == 3
