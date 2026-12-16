"""Minimal Kaggle 14B Cava endpoint used by the maintenance gates."""
from __future__ import annotations

import gc
import threading

import torch
import uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    BitsAndBytesConfig,
)

BASE = "Qwen/Qwen2.5-Coder-14B-Instruct"
MAX_PROMPT_TOKENS = 3072
PROMPT_HEAD_TOKENS = 2048
MAX_NEW_TOKENS = 512
tok = AutoTokenizer.from_pretrained(BASE)
model = AutoModelForCausalLM.from_pretrained(
    BASE,
    device_map="auto",
    quantization_config=BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=torch.float16,
        bnb_4bit_use_double_quant=True,
    ),
)
app = FastAPI()
_LOCK = threading.Lock()


class Request(BaseModel):
    prompt: str
    max_new: int = 512
    temperature: float = 0.0


def _inputs(req: Request):
    inputs = tok(req.prompt, return_tensors="pt")
    ids = inputs["input_ids"]
    if ids.shape[1] > MAX_PROMPT_TOKENS:
        head = ids[:, :PROMPT_HEAD_TOKENS]
        tail = ids[:, -(MAX_PROMPT_TOKENS - PROMPT_HEAD_TOKENS):]
        ids = torch.cat([head, tail], dim=1)
        inputs = {
            "input_ids": ids,
            "attention_mask": torch.ones_like(ids),
        }
    return {key: value.to(model.device) for key, value in inputs.items()}


@app.get("/health")
def health():
    return {"ok": True, "model": BASE}


@app.post("/generate")
def generate(req: Request):
    with _LOCK:
        return _generate_locked(req)


def _generate_locked(req: Request):
    inputs = None
    prompt_tokens = 0
    max_new = max(1, min(int(req.max_new), MAX_NEW_TOKENS))
    out = None
    try:
        inputs = _inputs(req)
        prompt_tokens = int(inputs["input_ids"].shape[1])
        with torch.no_grad():
            out = model.generate(
                **inputs,
                max_new_tokens=max_new,
                do_sample=req.temperature > 0,
                temperature=max(req.temperature, 1e-5),
                pad_token_id=tok.eos_token_id,
            )
        text = tok.decode(
            out[0][prompt_tokens:], skip_special_tokens=True)
    except torch.cuda.OutOfMemoryError as exc:
        raise HTTPException(
            status_code=503,
            detail=f"CUDA out of memory (prompt_tokens={prompt_tokens})",
        ) from exc
    except RuntimeError as exc:
        if "out of memory" not in str(exc).lower():
            raise
        raise HTTPException(
            status_code=503,
            detail=f"CUDA out of memory (prompt_tokens={prompt_tokens})",
        ) from exc
    finally:
        if out is not None:
            del out
        if inputs is not None:
            del inputs
        gc.collect()
        torch.cuda.empty_cache()
    return {"text": text}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
