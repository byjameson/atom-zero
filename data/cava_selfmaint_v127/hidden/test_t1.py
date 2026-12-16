import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

import torch
import torch.nn as nn

from atomzero.lora import LoRAMultiheadAttention, merge_lora


class _Holder(nn.Module):
    def __init__(self, attention):
        super().__init__()
        self.attention = attention


def _bias_adapter(bias: bool):
    torch.manual_seed(0)
    base = nn.MultiheadAttention(8, 2, bias=bias, batch_first=True)
    attention = LoRAMultiheadAttention(base, r=2, alpha=4, adapt_bias=True)
    with torch.no_grad():
        attention.lora_bias_A.normal_()
        attention.lora_bias_B.normal_()
    return _Holder(attention), attention


def test_merge_keeps_bias_adapter_without_base_bias():
    model, attention = _bias_adapter(bias=False)
    x = torch.randn(2, 5, 8)
    before, _ = attention(x, x, x)
    merge_lora(model)
    after, _ = attention(x, x, x)
    assert torch.allclose(before, after, atol=1e-6)


def test_merge_keeps_bias_adapter_with_base_bias():
    model, attention = _bias_adapter(bias=True)
    x = torch.randn(2, 5, 8)
    before, _ = attention(x, x, x)
    merge_lora(model)
    after, _ = attention(x, x, x)
    assert torch.allclose(before, after, atol=1e-6)
