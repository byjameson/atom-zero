import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.neural_embedder import NeuralReranker


class _Tokenizer:
    def __call__(self, batch, **kwargs):
        raise AssertionError("no batch should be encoded")


class _Model:
    def __call__(self, **kwargs):
        raise AssertionError("no batch should be encoded")


def _fake_model_reranker():
    reranker = NeuralReranker()
    reranker._load = lambda: None
    reranker._tokenizer = _Tokenizer()
    reranker._model = _Model()
    return reranker


def test_embed_empty_list_returns_an_empty_tensor():
    out = _fake_model_reranker().embed([])
    assert out.numel() == 0


def test_embed_non_empty_still_uses_the_model():
    reranker = _fake_model_reranker()
    try:
        reranker.embed(["hello"])
    except AssertionError as exc:
        assert "no batch should be encoded" in str(exc)
    else:
        raise AssertionError("the model path was not used")
