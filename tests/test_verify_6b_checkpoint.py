import numpy as np
import torch

from atomzero.transformer import TransformerLM
from research import verify_6b_checkpoint as verify


def _checkpoint(tmp_path, *, nan: bool = False):
    config = {"vocab": 8192, "dim": 64, "layers": 1, "heads": 4,
              "ff": 128, "max_seq": 16}
    model = TransformerLM(8192, 64, 1, 4, 128, max_seq=16)
    if nan:
        with torch.no_grad():
            next(model.parameters())[0, 0] = float("nan")
    return {"config": config, "state": model.state_dict(), "step": 3,
            "total_steps": 10, "seen": 96}


def test_inspect_finite_and_nan(tmp_path):
    good = verify.inspect(_checkpoint(tmp_path))
    assert good["finite"] is True
    assert good["params"] > 0
    assert good["params"] <= good["params_state"]
    assert good["step"] == 3
    bad = verify.inspect(_checkpoint(tmp_path, nan=True))
    assert bad["finite"] is False
    assert bad["nonfinite_tensors"]


def test_val_loss_on_tiny_corpus(tmp_path):
    corpus = tmp_path / "tokens.bin"
    rng = np.random.default_rng(3)
    rng.integers(0, 8192, size=20_000, dtype=np.uint16).tofile(corpus)
    result = verify.val_loss(_checkpoint(tmp_path), corpus, 2, "cpu")
    assert result["chunks"] == 2
    assert result["val_loss"] > 0
    assert result["bpb"] > 0
