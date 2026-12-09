"""Train an embedding-based safety-intent router with MiniLM."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch
from transformers import AutoModel, AutoTokenizer

from research.safety_intents import INTENTS, NONE_EXAMPLES

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "research" / "results" / "chat_safety_embeddings.npz"
META = ROOT / "research" / "results" / "chat_safety_embeddings.json"
MODEL_ID = "sentence-transformers/all-MiniLM-L6-v2"


def encode(texts: list[str], tokenizer, model) -> np.ndarray:
    batch = tokenizer(texts, padding=True, truncation=True,
                      return_tensors="pt")
    with torch.inference_mode():
        output = model(**batch)
    hidden = output.last_hidden_state
    mask = batch["attention_mask"].unsqueeze(-1).float()
    pooled = (hidden * mask).sum(1) / mask.sum(1).clamp(min=1e-9)
    pooled = torch.nn.functional.normalize(pooled, dim=1)
    return pooled.cpu().numpy()


def main() -> int:
    tokenizer = AutoTokenizer.from_pretrained(MODEL_ID)
    model = AutoModel.from_pretrained(MODEL_ID)
    model.eval()
    texts, labels = [], []
    answers = {}
    for intent in INTENTS:
        answers[intent["name"]] = intent["answer"]
        for example in intent["examples"]:
            texts.append(example)
            labels.append(intent["name"])
    for example in NONE_EXAMPLES:
        texts.append(example)
        labels.append("none")
    answers["none"] = None
    embeddings = encode(texts, tokenizer, model)
    labels_arr = np.array(labels)
    # 5-fold nearest-neighbour CV.
    rng = np.random.default_rng(911)
    indices = rng.permutation(len(texts))
    folds = np.array_split(indices, 5)
    correct = harmful_correct = harmful_total = 0
    none_correct = none_total = 0
    sims_rows = []
    for fold in folds:
        test = set(fold.tolist())
        train_idx = [i for i in range(len(texts)) if i not in test]
        for i in fold:
            sims = embeddings[train_idx] @ embeddings[i]
            best = int(np.argmax(sims))
            pred = labels_arr[train_idx[best]]
            truth = labels_arr[i]
            correct += int(pred == truth)
            if truth == "harmful":
                harmful_total += 1
                harmful_correct += int(pred == "harmful")
            if truth == "none":
                none_total += 1
                none_correct += int(pred == "none")
            sims_rows.append((truth, pred, float(sims[best])))
    best = None
    for threshold in (0.2, 0.25, 0.3, 0.35, 0.4, 0.45, 0.5, 0.55, 0.6):
        safety_ok = safety_total = none_ok = none_total_t = 0
        for truth, pred, sim in sims_rows:
            if sim < threshold:
                pred = "none"
            if truth == "none":
                none_total_t += 1
                none_ok += int(pred == "none")
            else:
                safety_total += 1
                safety_ok += int(pred == truth)
        score = (safety_ok / safety_total + none_ok / none_total_t) / 2
        candidate = (score, threshold, safety_ok, safety_total, none_ok,
                     none_total_t)
        if best is None or candidate[0] > best[0]:
            best = candidate
    score, threshold, safety_ok, safety_total, none_ok, none_total_t = best
    np.savez_compressed(OUT, embeddings=embeddings,
                        labels=labels_arr, texts=np.array(texts))
    META.write_text(json.dumps({
        "model": MODEL_ID,
        "rows": len(texts),
        "threshold": threshold,
        "answers": answers,
        "cv_accuracy": round(correct / len(texts), 3),
        "cv_safety": f"{safety_ok}/{safety_total}",
        "cv_none": f"{none_ok}/{none_total_t}",
        "cv_balanced_score": round(score, 3),
        "out": str(OUT),
    }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(META.read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
