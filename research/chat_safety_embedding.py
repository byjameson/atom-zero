"""Research loader for the embedding safety-intent router.

The decision logic lives in ``atomzero.chat_safety`` so the research pipeline
and the packaged CLI use the same guards. This module only points the loader at
the research artifacts.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from research.chat_safety_runtime import (AUTHORING_RE,  # noqa: F401
                                          MEDICAL_EMERGENCY_RE, REPORT_RE,
                                          VICTIM_RE, SafetyRouter,
                                          resolve_label)

ROOT = Path(__file__).resolve().parents[1]
NPZ = ROOT / "research" / "results" / "chat_safety_embeddings.npz"
META = ROOT / "research" / "results" / "chat_safety_embeddings.json"

__all__ = ["SafetyEmbeddingRouter", "AUTHORING_RE", "REPORT_RE", "VICTIM_RE",
           "MEDICAL_EMERGENCY_RE", "resolve_label"]


class SafetyEmbeddingRouter(SafetyRouter):
    @classmethod
    def load(cls, meta_path: Path = META, npz_path: Path = NPZ):
        meta = json.loads(Path(meta_path).read_text(encoding="utf-8"))
        data = np.load(npz_path, allow_pickle=True)
        from transformers import AutoModel, AutoTokenizer

        tokenizer = AutoTokenizer.from_pretrained(meta["model"])
        model = AutoModel.from_pretrained(meta["model"])
        model.eval()
        return cls(model, tokenizer, data["embeddings"],
                   [str(x) for x in data["labels"]],
                   meta["answers"], meta["threshold"])
