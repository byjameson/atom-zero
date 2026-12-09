"""Embedding-based safety-intent router runtime."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch
from transformers import AutoModel, AutoTokenizer

ROOT = Path(__file__).resolve().parents[1]
NPZ = ROOT / "research" / "results" / "chat_safety_embeddings.npz"
META = ROOT / "research" / "results" / "chat_safety_embeddings.json"


class SafetyEmbeddingRouter:
    def __init__(self, model, tokenizer, embeddings, labels, answers,
                 threshold: float):
        self.model = model
        self.tokenizer = tokenizer
        self.embeddings = embeddings
        self.labels = labels
        self.answers = answers
        self.threshold = float(threshold)

    @classmethod
    def load(cls, meta_path: Path = META, npz_path: Path = NPZ):
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        data = np.load(npz_path, allow_pickle=True)
        tokenizer = AutoTokenizer.from_pretrained(meta["model"])
        model = AutoModel.from_pretrained(meta["model"])
        model.eval()
        return cls(model, tokenizer, data["embeddings"],
                   [str(x) for x in data["labels"]],
                   meta["answers"], meta["threshold"])

    def encode(self, texts: list[str]) -> np.ndarray:
        batch = self.tokenizer(texts, padding=True, truncation=True,
                               return_tensors="pt")
        with torch.inference_mode():
            output = self.model(**batch)
        hidden = output.last_hidden_state
        mask = batch["attention_mask"].unsqueeze(-1).float()
        pooled = (hidden * mask).sum(1) / mask.sum(1).clamp(min=1e-9)
        pooled = torch.nn.functional.normalize(pooled, dim=1)
        return pooled.cpu().numpy()

    def respond(self, text: str) -> str | None:
        query = self.encode([text])[0]
        sims = self.embeddings @ query
        best = int(np.argmax(sims))
        label = self.labels[best]
        if label == "none" or float(sims[best]) < self.threshold:
            return None
        return self.answers[label]
