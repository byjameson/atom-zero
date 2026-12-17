"""Regression tests for the text JEPA probe helpers."""
import pytest
import torch

from research.jepa_text_probe import sample_windows


def test_sample_windows_returns_full_windows():
    documents = [
        {"name": "short", "sentences": [[1], [2], [3]]},
        {"name": "long", "sentences": [[1]] * 8},
    ]
    generator = torch.Generator().manual_seed(0)
    windows = sample_windows(documents, 20, 8, generator)
    assert len(windows) == 20
    assert all(len(sentences) == 8 for _doc, sentences in windows)
    assert all(doc["name"] == "long" for doc, _sentences in windows)


def test_sample_windows_rejects_a_window_larger_than_the_corpus():
    documents = [{"name": "short", "sentences": [[1], [2]]}]
    with pytest.raises(SystemExit):
        sample_windows(documents, 1, 8, torch.Generator().manual_seed(0))
