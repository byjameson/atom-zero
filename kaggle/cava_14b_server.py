"""Minimal Kaggle 14B Cava endpoint used by the maintenance gates."""
from __future__ import annotations

import torch
import uvicorn
from fastapi import FastAPI
from pydantic import BaseModel
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    BitsAndBytesConfig,
)

BASE = "Qwen/Qwen2.5-Coder-14B-Instruct"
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


class Request(BaseModel):
    prompt: str
    max_new: int = 512
    temperature: float = 0.0


@app.get("/health")
def health():
    return {"ok": True, "model": BASE}


@app.post("/generate")
def generate(req: Request):
    inputs = tok(req.prompt, return_tensors="pt").to(model.device)
    with torch.no_grad():
        out = model.generate(
            **inputs,
            max_new_tokens=req.max_new,
            do_sample=req.temperature > 0,
            temperature=max(req.temperature, 1e-5),
            pad_token_id=tok.eos_token_id,
        )
    text = tok.decode(
        out[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True)
    return {"text": text}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
