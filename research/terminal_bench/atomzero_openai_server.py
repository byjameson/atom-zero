"""Minimal OpenAI-compatible server for the Atom Zero 4.13.0 chat pair.

This is a local evaluation endpoint for the Terminal-Bench harness, not a
product server. It exposes /v1/chat/completions and generates greedily by
default.
"""
from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Any

import torch
import uvicorn
from fastapi import FastAPI
from pydantic import BaseModel
from transformers import (AutoModelForCausalLM, AutoTokenizer,
                          BitsAndBytesConfig)

ROOT = Path(__file__).resolve().parents[2]
BASE = os.environ.get("ATOMZERO_BASE", "byjameson/atom-zero-1.5b")
ADAPTER = os.environ.get(
    "ATOMZERO_ADAPTER", str(ROOT / "tmp" / "chat_correction_v25" / "adapter"))
MAX_NEW = int(os.environ.get("ATOMZERO_MAX_NEW", "768"))

app = FastAPI()
model = None
tokenizer = None


class ChatRequest(BaseModel):
    model: str = "atomzero"
    messages: list[dict[str, Any]]
    max_tokens: int | None = None
    temperature: float | None = None
    top_p: float | None = None
    stream: bool = False


def format_messages(messages: list[dict[str, Any]]) -> str:
    parts = []
    for message in messages:
        role = str(message.get("role", "user"))
        content = message.get("content", "")
        if isinstance(content, list):
            content = " ".join(
                str(item.get("text", "")) if isinstance(item, dict) else str(item)
                for item in content)
        prefix = {"system": "System", "assistant": "Assistant",
                  "user": "User"}.get(role, role.title())
        parts.append(f"{prefix}:\n{content}")
    parts.append("Assistant:")
    return "\n\n".join(parts)


def load() -> None:
    global model, tokenizer
    tokenizer = AutoTokenizer.from_pretrained(BASE)
    base = AutoModelForCausalLM.from_pretrained(
        BASE,
        quantization_config=BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=torch.float16,
            bnb_4bit_use_double_quant=True),
        device_map="auto")
    if ADAPTER and Path(ADAPTER).is_dir():
        from peft import PeftModel

        model = PeftModel.from_pretrained(base, ADAPTER)
    else:
        model = base
    model.eval()


@app.get("/v1/models")
def models() -> dict:
    return {"object": "list", "data": [{"id": "atomzero",
                                        "object": "model"}]}


@app.get("/health")
def health() -> dict:
    return {"ok": True, "cuda": torch.cuda.is_available(),
            "adapter": ADAPTER}


@app.post("/v1/chat/completions")
def chat(request: ChatRequest) -> dict:
    prompt = format_messages(request.messages)
    inputs = tokenizer(prompt, return_tensors="pt").to(model.device)
    max_new = min(int(request.max_tokens or MAX_NEW), 1024)
    temperature = float(request.temperature or 0.0)
    kwargs: dict[str, Any] = {
        "max_new_tokens": max_new,
        "pad_token_id": tokenizer.eos_token_id,
    }
    if temperature > 0:
        kwargs.update({"do_sample": True, "temperature": temperature,
                       "top_p": float(request.top_p or 1.0)})
    else:
        kwargs["do_sample"] = False
    started = time.time()
    with torch.inference_mode():
        output = model.generate(**inputs, **kwargs)
    generated = output[0][inputs["input_ids"].shape[1]:]
    text = tokenizer.decode(generated, skip_special_tokens=True)
    return {
        "id": "chatcmpl-atomzero",
        "object": "chat.completion",
        "created": int(started),
        "model": "atomzero",
        "choices": [{
            "index": 0,
            "message": {"role": "assistant", "content": text},
            "finish_reason": "stop",
        }],
        "usage": {"prompt_tokens": int(inputs["input_ids"].shape[1]),
                  "completion_tokens": int(generated.shape[0]),
                  "total_tokens": int(inputs["input_ids"].shape[1]) +
                  int(generated.shape[0])},
    }


if __name__ == "__main__":
    load()
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="warning")
