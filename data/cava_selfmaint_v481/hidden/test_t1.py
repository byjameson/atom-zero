"""Hidden audit80 tests: doc_memory.embed_text invalid dim validation.

Target: atomzero/doc_memory.py::embed_text. dim is never validated: 0 raises
ZeroDivisionError, negative raises IndexError, bools return short vectors,
and non-int values leak TypeError. Invalid dim must raise ValueError; valid
positive integer dims (including default 512 and dim=8) stay unchanged.
"""
from __future__ import annotations

import math

import pytest

from atomzero.doc_memory import embed_text, embedding_similarity


# ---------------------------------------------------------------- defects

def test_defect_zero_dim_raises_value_error():
    with pytest.raises(ValueError):
        embed_text("hello", dim=0)


def test_defect_negative_dim_raises_value_error():
    with pytest.raises(ValueError):
        embed_text("hello", dim=-1)
    with pytest.raises(ValueError):
        embed_text("hello", dim=-8)


def test_defect_bool_dims_rejected():
    with pytest.raises(ValueError):
        embed_text("hello", dim=True)
    with pytest.raises(ValueError):
        embed_text("hello", dim=False)


def test_defect_non_integer_dims_rejected():
    for dim in (2.5, 1.0, "8", None, [8]):
        with pytest.raises(ValueError):
            embed_text("hello", dim=dim)


def test_defect_invalid_dim_never_returns_or_leaks_other_error():
    for dim in (0, -3, True, False, 2.5, "8", None):
        try:
            out = embed_text("hello", dim=dim)
        except ValueError:
            continue
        except Exception as exc:
            pytest.fail(f"leaked {type(exc).__name__} for dim={dim!r}")
        else:
            pytest.fail(f"returned {out!r} for dim={dim!r}")


# ---------------------------------------------------------------- controls

def test_control_default_dim_and_norm_unchanged():
    vec = embed_text("hello")
    assert len(vec) == 512
    assert math.isclose(sum(v * v for v in vec), 1.0, rel_tol=1e-9)


def test_control_dim_eight_deterministic_and_normalized():
    left = embed_text("hello", dim=8)
    right = embed_text("hello", dim=8)
    assert len(left) == 8
    assert left == right
    assert math.isclose(sum(v * v for v in left), 1.0, rel_tol=1e-9)


def test_control_dim_one_valid():
    assert embed_text("hello", dim=1) == [1.0]
    assert embed_text("", dim=1) == [0.0]


def test_control_falsy_text_coercion_unchanged():
    base = embed_text("")
    assert embed_text(None) == base
    assert embed_text(0) == base
    assert embed_text(False) == base


def test_control_embedding_similarity_unchanged():
    assert embedding_similarity("hello", "hello") == pytest.approx(
        1.0, abs=1e-9)
    assert embedding_similarity("hello", "zzzzzz") < embedding_similarity(
        "hello", "hello")
