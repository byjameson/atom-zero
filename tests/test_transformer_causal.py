"""The causal-SDPA path must be numerically equivalent to the float mask."""
from __future__ import annotations

import torch

from atomzero.transformer import TransformerLM


def _build(causal_sdpa: bool) -> TransformerLM:
    torch.manual_seed(7)
    return TransformerLM(
        64, 32, 2, 4, 64, max_seq=16, causal_sdpa=causal_sdpa).eval()


def test_causal_sdpa_matches_explicit_mask() -> None:
    explicit = _build(False)
    fast = _build(True)
    fast.load_state_dict(explicit.state_dict())
    assert list(explicit.state_dict()) == list(fast.state_dict())
    x = torch.randint(0, 64, (2, 16))
    with torch.no_grad():
        expected = explicit(x)
        actual = fast(x)
    assert torch.allclose(expected, actual, atol=1e-5, rtol=1e-4)


def test_causal_sdpa_keeps_checkpoint_keys() -> None:
    explicit = set(_build(False).state_dict())
    fast = set(_build(True).state_dict())
    assert explicit == fast
