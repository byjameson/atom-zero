from pathlib import Path

import torch
from tokenizers import Tokenizer
from tokenizers.models import WordLevel
from tokenizers.pre_tokenizers import Whitespace

from atomzero.transformer import TransformerLM
from research.agent_coding_loop import CodingTask
from research.dense_proposer import DenseProposer


def test_dense_proposer_returns_text(tmp_path):
    vocab = {"[UNK]": 0, "<|user|>": 1, "<|assistant|>": 2,
             "<|end|>": 3, "def": 4, "return": 5, "print": 6,
             "a": 7, "b": 8, "(": 9, ")": 10, ":": 11, "1": 12}
    tok = Tokenizer(WordLevel(vocab, unk_token="[UNK]"))
    tok.pre_tokenizer = Whitespace()
    tok_path = tmp_path / "tok.json"
    tok.save(str(tok_path))

    cfg = {"vocab": 8192, "dim": 32, "layers": 1, "heads": 2,
           "ff": 64, "max_seq": 32}
    model = TransformerLM(cfg["vocab"], cfg["dim"], cfg["layers"],
                          cfg["heads"], cfg["ff"], max_seq=cfg["max_seq"])
    ckpt = tmp_path / "model.pt"
    torch.save({"config": cfg, "state": model.state_dict()}, ckpt)

    task_dir = Path("examples/agent_loop_fresh/safe_divide")
    task = CodingTask(
        name="safe_divide", source_dir=task_dir, target_file="buggy.py",
        test_command=[], prompt="")
    proposer = DenseProposer(str(ckpt), str(tok_path), device="cpu",
                             max_new=4, temperature=0.0)
    out = proposer.propose(
        task, (task_dir / "buggy.py").read_text(encoding="utf-8"), "")
    assert isinstance(out, str)
