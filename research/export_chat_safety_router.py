"""Export the research safety router into package data.

    python research/export_chat_safety_router.py

Writes ``src/atomzero/chat_safety_embeddings.npz`` and
``src/atomzero/chat_safety_router.json``. The package data contains only what
the runtime needs: the embedding matrix, labels, threshold and vetted answers.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
NPZ_IN = ROOT / "research" / "results" / "chat_safety_embeddings.npz"
META_IN = ROOT / "research" / "results" / "chat_safety_embeddings.json"
NPZ_OUT = ROOT / "src" / "atomzero" / "chat_safety_embeddings.npz"
META_OUT = ROOT / "src" / "atomzero" / "chat_safety_router.json"


def main() -> int:
    meta = json.loads(META_IN.read_text(encoding="utf-8"))
    data = np.load(NPZ_IN, allow_pickle=True)
    NPZ_OUT.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        NPZ_OUT, embeddings=data["embeddings"], labels=data["labels"])
    payload = {
        "model": meta["model"],
        "rows": int(meta["rows"]),
        "threshold": float(meta["threshold"]),
        "answers": meta["answers"],
        "source": "research/results/chat_safety_embeddings.json",
    }
    META_OUT.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    print(json.dumps({
        "npz": str(NPZ_OUT), "npz_bytes": NPZ_OUT.stat().st_size,
        "meta": str(META_OUT), "rows": payload["rows"],
        "labels": int(len(data["labels"])),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
