"""Regression tests for the docs JEPA retrieval trainer helpers."""
import pytest
import torch

from research.train_jepa_retrieval import (
    append_hard_negatives, blocked_entries, encode_windows,
    hardest_negative_index, regularization_loss, same_source_mask,
    same_source_matrix, window_pair_scores, window_regularization_loss)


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


def test_append_hard_negatives_cache_filters_each_own_source():
    memory = _FakeMemory([
        {"source": "a", "chunk": "a chunk"},
        {"source": "b", "chunk": "b chunk"},
    ])
    cache = {}
    texts, owners = append_hard_negatives(
        ["same query", "same query"], ["a", "b"], memory, cache, 1)
    assert texts == ["b chunk", "a chunk"]
    assert owners == ["b", "a"]
    assert memory.calls == 1


def test_same_source_matrix_matches_full_path_hard_negatives():
    rows = ["C:/docs/a.md", "C:/docs/b.md"]
    columns = rows + ["C:/docs/b.md", "C:/docs/a.md"]
    matrix = same_source_matrix(rows, columns, "cpu")
    assert matrix[1, 2].item() is True
    assert matrix[0, 3].item() is True
    assert matrix[0, 1].item() is False


def test_hardest_negative_index_skips_masked_columns():
    scores = torch.tensor([[0.1, 0.9, 0.5], [0.1, 0.9, 0.5]])
    valid = torch.tensor([[True, False, True], [False, False, False]])
    hardest, has_negative = hardest_negative_index(scores, valid)
    assert hardest.tolist()[0] == 2
    assert has_negative.tolist() == [True, False]


def test_regularization_loss_distinguishes_collapsed_raw_embeddings():
    torch.manual_seed(0)
    raw_iso = torch.randn(64, 16)
    raw_collapsed = torch.full((64, 16), 0.1)
    assert regularization_loss(raw_collapsed, raw_collapsed) > 5 * (
        regularization_loss(raw_iso, raw_iso))


def test_blocked_entries_masks_literal_only_extras_on_topic_rows():
    shared = torch.tensor([[False, True, False, False],
                           [False, False, False, False]])
    blocked = blocked_entries(shared, [True, False], 2, True, "cpu")
    assert blocked.tolist() == [[False, True, True, True],
                                [False, False, False, False]]
    plain = blocked_entries(shared, [True, False], 2, False, "cpu")
    assert plain.tolist() == shared.tolist()


def test_window_pair_scores_takes_max_over_both_window_sets():
    q = torch.tensor([[1.0, 0.0], [0.0, 1.0], [1.0, 0.0]])
    d = torch.tensor([[1.0, 0.0], [0.0, 1.0],
                      torch.tensor([1.0, 1.0]) / (2 ** 0.5)])
    scores = window_pair_scores(
        q, torch.tensor([0, 0, 1]), d, torch.tensor([0, 1, 1]),
        batch=2, columns=2)
    assert scores[0, 0].item() == pytest.approx(1.0)
    assert scores[0, 1].item() == pytest.approx(1.0)
    assert scores[1, 0].item() == pytest.approx(1.0)
    assert scores[1, 1].item() == pytest.approx(2 ** -0.5)


def test_window_regularization_distinguishes_collapsed_windows():
    torch.manual_seed(0)
    iso = torch.randn(64, 16)
    collapsed = torch.full((64, 16), 0.1)
    assert window_regularization_loss(collapsed, collapsed) > 5 * (
        window_regularization_loss(iso, iso))
