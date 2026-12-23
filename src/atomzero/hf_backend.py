"""Optional Hugging Face backend for larger local checkpoints.

The default Atom Zero path loads the custom 63M `TransformerLM` checkpoint.
This module adds a separate, optional path for HF causal LMs (for example the
Qwen2.5-1.5B tier) without changing the small-model loader:

    backend = HFBackend("path/to/merged-checkpoint")
    text = backend.chat([{"role": "user", "content": "Hello"}], max_new=64)

`transformers` and `torch` are optional dependencies; importing this module is
safe without them. Generation is greedy by default; pass ``temperature > 0``
to sample.
"""
from __future__ import annotations

from pathlib import Path

__all__ = ["HFBackend", "resolve_device", "normalize_messages",
           "ATOMZERO_SYSTEM"]

ATOMZERO_SYSTEM = (
    "You are Atom Zero, a local assistant created by Gokhan Cava. "
    "Do not describe yourself as a generic AI language model. "
    "Answer the user's latest question directly in one to three sentences. "
    "Stay on the conversation topic and use specific details from the chat.")


def resolve_device(device: str | None = None) -> str:
    """Return an explicit device or pick CUDA when available."""
    if device:
        return str(device)
    try:
        import torch

        return "cuda" if torch.cuda.is_available() else "cpu"
    except Exception:
        return "cpu"


def normalize_messages(messages) -> list[dict]:
    """Accept strings, (role, content) pairs or dicts and return chat dicts."""
    out: list[dict] = []
    if isinstance(messages, str):
        messages = [messages] if messages.strip() else []
    elif isinstance(messages, dict):
        messages = [messages]
    elif isinstance(messages, tuple) and len(messages) == 2:
        messages = [messages]
    for item in messages or []:
        if isinstance(item, str):
            out.append({"role": "user", "content": item})
        elif isinstance(item, dict):
            role = str(item.get("role", "user"))
            raw = item.get("content", "")
            if isinstance(raw, list):
                raw = " ".join(
                    str(part.get("text", "")) for part in raw
                    if isinstance(part, dict))
            content = ("" if raw is None else str(raw)).strip()
            if content:
                out.append({"role": role, "content": content})
        elif isinstance(item, (tuple, list)) and len(item) == 2:
            raw = item[1]
            content = ("" if raw is None else str(raw)).strip()
            if content:
                out.append({"role": str(item[0]), "content": content})
    return out


class HFBackend:
    """Lazy loader and greedy/sampled chat generator for HF causal LMs."""

    def __init__(self, model_dir: str | Path, *, device: str | None = None,
                 dtype: str = "float16", load_4bit: bool = False,
                 max_new: int = 128, system: str = ATOMZERO_SYSTEM,
                 adapter_dir: str | Path | None = None):
        self.model_dir = str(model_dir)
        self.adapter_dir = str(adapter_dir) if adapter_dir else ""
        self.device = resolve_device(device)
        self.dtype = dtype
        self.load_4bit = bool(load_4bit) and self.device.startswith("cuda")
        self.max_new = int(max_new)
        self.system = str(system)
        self._model = None
        self._tokenizer = None

    def _ensure_loaded(self) -> None:
        if self._model is not None:
            return
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        tokenizer = AutoTokenizer.from_pretrained(self.model_dir)
        if tokenizer.pad_token is None:
            tokenizer.pad_token = tokenizer.eos_token
        dtype = {"float16": torch.float16, "bfloat16": torch.bfloat16,
                 "float32": torch.float32}[self.dtype]
        kwargs = {"torch_dtype": dtype}
        if self.load_4bit:
            from transformers import BitsAndBytesConfig

            kwargs["quantization_config"] = BitsAndBytesConfig(
                load_in_4bit=True, bnb_4bit_compute_dtype=dtype,
                bnb_4bit_quant_type="nf4", bnb_4bit_use_double_quant=True)
            kwargs["device_map"] = "auto"
        elif self.device.startswith("cuda"):
            kwargs["device_map"] = self.device
        self._tokenizer = tokenizer
        self._model = AutoModelForCausalLM.from_pretrained(
            self.model_dir, **kwargs)
        if self.adapter_dir:
            try:
                from peft import PeftModel
            except ImportError as exc:
                raise RuntimeError(
                    'peft is required for adapter_dir; install "atomzero[hf]"'
                ) from exc
            self._model = PeftModel.from_pretrained(
                self._model, self.adapter_dir)
        if not self.load_4bit:
            self._model.to(self.device)
        self._model.eval()

    def chat(self, messages, *, max_new: int | None = None,
             temperature: float = 0.0, top_p: float = 0.9) -> str:
        """Generate one reply for a chat transcript."""
        import torch

        chat = normalize_messages(messages)
        if not chat:
            return ""
        self._ensure_loaded()
        if self.system and not any(message.get("role") == "system"
                                   for message in chat):
            chat = [{"role": "system", "content": self.system}] + chat
        text = self._tokenizer.apply_chat_template(
            chat, tokenize=False, add_generation_prompt=True)
        enc = self._tokenizer(
            text, return_tensors="pt", add_special_tokens=False).to(self.device)
        limit = int(self.max_new if max_new is None else max_new)
        with torch.no_grad():
            out = self._model.generate(
                **enc, max_new_tokens=limit,
                do_sample=temperature > 0.0,
                temperature=temperature if temperature > 0.0 else None,
                top_p=top_p if temperature > 0.0 else None,
                pad_token_id=self._tokenizer.eos_token_id)
        return self._tokenizer.decode(
            out[0][enc["input_ids"].shape[1]:], skip_special_tokens=True).strip()
