import sys
from pathlib import Path

import torch

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.routed import RoutedModel


class _BadTokenizer:
    def decode(self, ids, skip_special_tokens=False):
        raise ValueError("bad ids")


class _Marker:
    def __init__(self, marker):
        self.marker = marker
        self.calls = 0

    def __call__(self, ids):
        self.calls += 1
        return torch.full((1, 1, 1), float(self.marker))


def test_a_decode_failure_uses_the_base_path():
    base, echo = _Marker(1), _Marker(2)
    model = RoutedModel(base, echo, _BadTokenizer())
    output = model(torch.tensor([[1, 2, 3]]))
    assert float(output[0, 0, 0]) == 1.0
    assert echo.calls == 0


def test_a_normal_prompt_still_routes():
    class _Tok:
        def decode(self, ids, skip_special_tokens=False):
            return "plan a picnic"

    base, echo = _Marker(1), _Marker(2)
    model = RoutedModel(base, echo, _Tok())
    assert float(model(torch.tensor([[1, 2, 3]]))[0, 0, 0]) == 2.0
