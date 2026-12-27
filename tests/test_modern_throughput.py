"""Regression tests for modern-block dtype/throughput correctness."""
from __future__ import annotations

import pytest
import torch
import torch.nn.functional as F

from atomzero.transformer import (
    RMSNorm, TransformerLM, _apply_rope, _rope_tables)

requires_cuda = pytest.mark.skipif(
    not torch.cuda.is_available(), reason="requires CUDA")


def _reference_rmsnorm(x: torch.Tensor, weight: torch.Tensor,
                       eps: float = 1e-6) -> torch.Tensor:
    xf = x.float()
    y = xf * torch.rsqrt(xf.square().mean(dim=-1, keepdim=True) + eps)
    return (y * weight.float()).to(x.dtype)


def _reference_rope(x: torch.Tensor, cos: torch.Tensor,
                    sin: torch.Tensor) -> torch.Tensor:
    half = x.shape[-1] // 2
    x1, x2 = x[..., :half], x[..., half:]
    cos = cos.to(x.dtype)
    sin = sin.to(x.dtype)
    return torch.cat((x1 * cos - x2 * sin, x2 * cos + x1 * sin), dim=-1)


def _tolerance(dtype: torch.dtype) -> tuple[float, float]:
    if dtype == torch.float32:
        return 2e-6, 1e-5
    if dtype == torch.float16:
        return 5e-3, 5e-3
    return 3e-2, 3e-2


@pytest.mark.parametrize("shape", [
    (2, 8), (2, 3, 16), (2, 3, 5, 16)])
@pytest.mark.parametrize("dtype", [
    torch.float32, torch.float16, torch.bfloat16])
def test_rmsnorm_matches_reference_and_preserves_dtype(shape, dtype):
    torch.manual_seed(0)
    x = torch.randn(*shape, dtype=dtype)
    weight = torch.randn(shape[-1]) * 0.1 + 1.0
    norm = RMSNorm(shape[-1])
    with torch.no_grad():
        norm.weight.copy_(weight.float())
    out = norm(x)
    expected = _reference_rmsnorm(x, weight)
    assert out.dtype == dtype
    assert expected.dtype == dtype
    atol, rtol = _tolerance(dtype)
    assert torch.allclose(out.float(), expected.float(),
                          atol=atol, rtol=rtol)


def test_rmsnorm_keeps_low_precision_when_weight_is_fp32():
    # Regression: multiplying the cast output by an fp32 weight promoted
    # fp16/bfloat16 q/k activations back to fp32 under autocast.
    norm = RMSNorm(16)
    assert norm.weight.dtype == torch.float32
    for dtype in (torch.float16, torch.bfloat16):
        x = torch.randn(2, 8, 16, dtype=dtype)
        assert norm(x).dtype == dtype


@pytest.mark.parametrize("shape", [(2, 3, 5, 16), (2, 3)])
def test_rmsnorm_gradients_match_reference(shape):
    torch.manual_seed(1)
    dim = shape[-1]
    x = torch.randn(*shape, requires_grad=True)
    weight = torch.randn(dim) * 0.1 + 1.0
    norm = RMSNorm(dim)
    with torch.no_grad():
        norm.weight.copy_(weight)
    grad = torch.randn(*shape)

    out = norm(x)
    (out * grad).sum().backward()

    x_ref = x.detach().clone().requires_grad_()
    w_ref = weight.clone().requires_grad_()
    out_ref = _reference_rmsnorm(x_ref, w_ref)
    (out_ref * grad).sum().backward()

    assert torch.allclose(out, out_ref, atol=2e-6, rtol=1e-5)
    assert torch.allclose(x.grad, x_ref.grad, atol=2e-6, rtol=1e-5)
    assert torch.allclose(norm.weight.grad, w_ref.grad,
                          atol=2e-6, rtol=1e-5)


@pytest.mark.parametrize("shape", [(1, 1, 1, 2), (2, 3, 5, 8),
                                   (1, 2, 16, 64)])
@pytest.mark.parametrize("dtype", [
    torch.float32, torch.float16, torch.bfloat16])
def test_apply_rope_matches_reference_and_preserves_dtype(shape, dtype):
    torch.manual_seed(2)
    x = torch.randn(*shape, dtype=dtype)
    # Tables are float32, as produced by the model's embedding dtype under
    # autocast; _apply_rope must cast them to x.dtype instead of promoting x.
    cos, sin = _rope_tables(shape[2], shape[-1], "cpu", torch.float32)
    out = _apply_rope(x, cos, sin)
    assert out.dtype == dtype
    expected = _reference_rope(x, cos, sin)
    atol, rtol = _tolerance(dtype)
    assert torch.allclose(out.float(), expected.float(),
                          atol=atol, rtol=rtol)


@pytest.mark.parametrize("cos_shape", [(1, 1, 5, 4), (5, 4)])
def test_apply_rope_gradients_match_reference(cos_shape):
    torch.manual_seed(3)
    x = torch.randn(2, 3, 5, 8, requires_grad=True)
    cos = torch.randn(*cos_shape, requires_grad=True)
    sin = torch.randn(*cos_shape, requires_grad=True)
    grad = torch.randn(2, 3, 5, 8)

    out = _apply_rope(x, cos, sin)
    (out * grad).sum().backward()

    x_ref = x.detach().clone().requires_grad_()
    cos_ref = cos.detach().clone().requires_grad_()
    sin_ref = sin.detach().clone().requires_grad_()
    out_ref = _reference_rope(x_ref, cos_ref, sin_ref)
    (out_ref * grad).sum().backward()

    assert torch.allclose(out, out_ref, atol=1e-6, rtol=1e-5)
    assert torch.allclose(x.grad, x_ref.grad, atol=1e-6, rtol=1e-5)
    assert cos.grad.shape == cos.shape
    assert sin.grad.shape == sin.shape
    assert torch.allclose(cos.grad, cos_ref.grad, atol=2e-5, rtol=1e-4)
    assert torch.allclose(sin.grad, sin_ref.grad, atol=2e-5, rtol=1e-4)


def test_apply_rope_no_grad_path_matches_reference():
    torch.manual_seed(4)
    x = torch.randn(2, 2, 6, 16, dtype=torch.float16)
    cos, sin = _rope_tables(6, 16, "cpu", torch.float32)
    with torch.no_grad():
        out = _apply_rope(x, cos, sin)
    expected = _reference_rope(x, cos, sin)
    assert out.dtype == torch.float16
    assert torch.allclose(out.float(), expected.float(),
                          atol=5e-3, rtol=5e-3)


@requires_cuda
@pytest.mark.parametrize("dtype", [torch.float16, torch.bfloat16])
def test_rmsnorm_cuda_autocast_preserves_dtype_and_reference(dtype):
    torch.manual_seed(5)
    dim = 64
    x = torch.randn(2, 4, 8, dim, device="cuda", dtype=dtype)
    weight = (torch.randn(dim, device="cuda") * 0.1 + 1.0)
    norm = RMSNorm(dim).cuda()
    with torch.no_grad():
        norm.weight.copy_(weight)
    with torch.amp.autocast("cuda", dtype=dtype):
        out = norm(x)
    expected = _reference_rmsnorm(x, weight)
    assert out.dtype == dtype
    atol, rtol = _tolerance(dtype)
    assert torch.allclose(out.float(), expected.float(),
                          atol=atol, rtol=rtol)


@requires_cuda
@pytest.mark.parametrize("causal_sdpa", [True, False])
def test_modern_autocast_keeps_fp16_attention_inputs(monkeypatch,
                                                     causal_sdpa):
    torch.manual_seed(6)
    model = TransformerLM(
        64, 32, 3, 4, 48, max_seq=16, modern_block=True,
        causal_sdpa=causal_sdpa).cuda()
    x = torch.randint(0, 64, (2, 12), device="cuda")
    seen = []
    original = F.scaled_dot_product_attention

    def recording_sdpa(q, k, v, *args, **kwargs):
        seen.append((q.dtype, k.dtype, v.dtype))
        return original(q, k, v, *args, **kwargs)

    monkeypatch.setattr(F, "scaled_dot_product_attention", recording_sdpa)
    with torch.no_grad(), torch.amp.autocast("cuda", dtype=torch.float16):
        logits = model(x)

    assert len(seen) == len(model.blocks)
    # Regression: fp32 RoPE tables promoted q/k to fp32, the fp32 RMSNorm
    # weight promoted q/k (and the fp32 value gate promoted v) to fp32.
    assert all(q == k == v == torch.float16 for q, k, v in seen)
    assert logits.dtype == torch.float16
    assert torch.isfinite(logits.float()).all()


@requires_cuda
def test_modern_autocast_backward_gradients_finite():
    torch.manual_seed(7)
    model = TransformerLM(
        64, 32, 2, 4, 48, max_seq=16, modern_block=True,
        causal_sdpa=True).cuda()
    model.train()
    x = torch.randint(0, 64, (2, 8), device="cuda")
    with torch.amp.autocast("cuda", dtype=torch.float16):
        logits = model(x)
        loss = logits.float().square().mean()
    loss.backward()
    for name, param in model.named_parameters():
        assert param.grad is not None, name
        assert torch.isfinite(param.grad).all(), name
    # Value-residual gates receive gradient through the mixed value path.
    for block in model.blocks[1:]:
        assert block.value_gate.grad is not None
        assert block.value_gate.grad.abs().sum() > 0
