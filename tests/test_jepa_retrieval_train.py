"""Regression tests for the docs JEPA retrieval trainer helpers."""
import torch

from research.train_jepa_retrieval import (
    append_hard_negatives, encode_windows, same_source_mask)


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


def test_same_source_mask_marks_document_pairs():
    mask = same_source_mask(["a", "b", "a"], "cpu")
    assert mask.tolist() == [[True, False, True],
                             [False, True, False],
                             [True, False, True]]
    assert same_source_mask([], "cpu").shape == (0, 0)


class _FakeMemory:
    def __init__(self, hits):
        self.hits = hits
        self.calls = 0

    def search(self, query, k=8):
        self.calls += 1
        return self.hits


def test_append_hard_negatives_skips_same_source_and_caches():
    memory = _FakeMemory([
        {"source": "a", "chunk": "same source chunk"},
        {"source": "b", "chunk": "wrong chunk"},
        {"source": "c", "chunk": "other chunk"},
    ])
    cache = {}
    texts, owners = append_hard_negatives(
        ["query", "query"], ["a", "a"], memory, cache, 2)
    assert texts == ["wrong chunk", "other chunk"] * 2
    assert owners == ["b", "c", "b", "c"]
    assert memory.calls == 1
    assert append_hard_negatives(["q"], ["a"], None, {}, 2) == ([], [])
    assert append_hard_negatives(["q"], ["a"], memory, {}, 0) == ([], [])


def test_append_hard_negatives_respects_literal_only_flags():
    memory = _FakeMemory([
        {"source": "a", "chunk": "same source chunk"},
        {"source": "b", "chunk": "wrong chunk"},
        {"source": "c", "chunk": "other chunk"},
    ])
    texts, owners = append_hard_negatives(
        ["literal", "semantic"], ["a", "b"], memory, {}, 1,
        eligible=[True, False])
    assert texts == ["wrong chunk"]
    assert owners == ["b"]
