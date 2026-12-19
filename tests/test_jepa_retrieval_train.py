"""Regression tests for the docs JEPA retrieval trainer helpers."""
import torch

from research.train_jepa_retrieval import encode_windows


class _Encoded:
    def __init__(self, ids):
        self.ids = ids


class _Tokenizer:
    def encode(self, text):
        return _Encoded(list(range(int(text))))


class _Model:
    def encode(self, tokens, mask):
        count = tokens.shape[0]
        width = tokens.shape[-1]
        steps = torch.arange(count, dtype=torch.float32)
        return steps.view(count, 1, 1, 1).expand(count, 1, 2, width)


def test_encode_windows_tracks_owner_documents_and_stride():
    vectors, owners = encode_windows(
        _Model(), _Tokenizer(), ["10", "3"], "cpu", stride=4)
    assert owners.tolist() == [0, 0, 0, 1]
    assert vectors.shape == (4, 32)
    assert torch.equal(vectors[:, 0], torch.tensor([0., 1., 2., 3.]))
