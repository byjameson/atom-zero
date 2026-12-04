"""Code proposer backed by a from-scratch dense TransformerLM checkpoint.

The 300M/6B product line is not a Hugging Face chat model; it uses the
`atomzero.transformer` architecture and the 8k BPE tokenizer with
``<|user|>``/``<|assistant|>`` tags. This proposer mirrors the HF code prompt
and uses `atomzero.transformer.generate`, so the two-model controller can be
evaluated on a dense base/SFT checkpoint without changing the tool protocol.
"""
from __future__ import annotations

from pathlib import Path

import torch
from tokenizers import Tokenizer

from atomzero.transformer import TransformerLM, generate
from research.agent_coding_loop import _extract_code, _task_spec


class DenseProposer:
    def __init__(self, checkpoint: str, tokenizer: str,
                 device: str = "cuda", max_new: int = 256,
                 temperature: float = 0.0):
        self.torch = torch
        self.device = device
        self.max_new = max_new
        self.temperature = temperature
        self.tok = Tokenizer.from_file(str(tokenizer))
        payload = torch.load(checkpoint, map_location="cpu",
                             weights_only=False)
        cfg = payload["config"]
        self.model = TransformerLM(
            int(cfg["vocab"]), int(cfg["dim"]), int(cfg["layers"]),
            int(cfg["heads"]), int(cfg["ff"]),
            max_seq=int(cfg.get("max_seq", 512)))
        self.model.load_state_dict(payload["state"])
        self.model.to(device).eval()

    def _trim(self, text: str, limit: int) -> str:
        text = str(text or "")
        return text if len(text) <= limit else text[-limit:]

    def propose(self, task, current: str, last_error: str) -> str:
        test_text = ""
        test_path = next(
            iter(sorted(task.source_dir.glob("test_*.py"))), None)
        if test_path is not None:
            test_text = test_path.read_text(encoding="utf-8")[:2000]
        if not last_error:
            doc, signature = _task_spec(task, current)
            instruction = (
                "Write a Python function for this task.\n"
                f"{doc}\n"
                f"Signature: {signature}\n"
                "Return only the complete function code in one Python code block.")
        else:
            instruction = (
                "Fix this Python file so the tests pass. Return only the "
                "complete fixed file in one Python code block.\n\n"
                f"File: {task.target_file}\n{self._trim(current, 1800)}\n\n"
                f"Tests:\n{test_text or 'not available'}\n\n"
                f"Test failure:\n{self._trim(last_error, 900)}")
        limit = max(400, self.model.max_seq * 3 - 80)
        instruction = instruction[:limit]
        prompt = f"<|user|> {instruction}\n<|assistant|>"
        text, _ = generate(
            self.model, self.tok, prompt, max_new=self.max_new,
            temperature=self.temperature, top_k=40,
            repetition_penalty=1.05, device=self.device)
        return _extract_code(text)
