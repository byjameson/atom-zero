"""First text-level JEPA probe on this repository's own documentation.

Sentences from ``docs/*.md`` are the steps. Two small models read the same
text:

- ``jepa``: a sentence encoder plus a causal latent predictor trained to
  predict the next sentence's stopped latent (JEPA loss) with SIGReg;
- ``lm``: a causal ``TransformerLM`` trained with next-token cross-entropy.

Both sentence representations are then probed with a closed-form linear
classifier for the source document, and the JEPA predictor is scored on
next-sentence retrieval. Sentences are tokenized with the repository
tokenizer.

    python research/jepa_text_probe.py --steps 800 --json
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import torch  # noqa: E402
import torch.nn as nn  # noqa: E402
import torch.nn.functional as F  # noqa: E402
from tokenizers import Tokenizer  # noqa: E402

from atomzero.jepa import (  # noqa: E402
    LatentPredictor, StepEncoder, fit_linear_map, sigreg)
from atomzero.transformer import Block, TransformerLM  # noqa: E402

MAX_TOKENS = 32
SENTENCE_SPLIT = ("(?<=[.!?])\\s+|\\n+")


def load_documents(tokenizer, limit_docs=60, min_sentences=6):
    documents = []
    for path in sorted((ROOT / "docs").glob("*.md"))[:limit_docs]:
        text = path.read_text(encoding="utf-8", errors="replace")
        sentences = []
        import re
        for raw in re.split(SENTENCE_SPLIT, text):
            raw = raw.strip()
            if len(raw) < 40:
                continue
            ids = tokenizer.encode(raw).ids[:MAX_TOKENS]
            if len(ids) >= 4:
                sentences.append(ids)
        if len(sentences) >= min_sentences:
            documents.append({"name": path.name, "sentences": sentences})
    return documents


def sample_windows(documents, batch, window, generator):
    usable = [doc for doc in documents if len(doc["sentences"]) >= window]
    if not usable:
        raise SystemExit("no document has enough sentences for this window")
    windows = []
    for _ in range(batch):
        doc = usable[torch.randint(
            0, len(usable), (1,), generator=generator).item()]
        sentences = doc["sentences"]
        start = torch.randint(
            0, len(sentences) - window + 1, (1,),
            generator=generator).item()
        windows.append((doc, sentences[start:start + window]))
    return windows


def padded_batch(windows):
    batch = len(windows)
    window = len(windows[0][1])
    tokens = torch.zeros(batch, window, MAX_TOKENS, dtype=torch.long)
    mask = torch.zeros(batch, window, MAX_TOKENS, dtype=torch.float)
    for row, (_doc, sentences) in enumerate(windows):
        for column, ids in enumerate(sentences):
            length = len(ids)
            tokens[row, column, :length] = torch.tensor(ids)
            mask[row, column, :length] = 1.0
    return tokens, mask


def flat_batch(windows):
    rows = [torch.tensor([token for ids in sentences for token in ids])
            for _doc, sentences in windows]
    length = min(row.numel() for row in rows)
    return torch.stack([row[:length] for row in rows])


class SentenceJEPA(nn.Module):
    def __init__(self, vocab, dim, heads, ff, slots=2):
        super().__init__()
        self.embed = nn.Embedding(vocab, dim, padding_idx=0)
        self.encoder = StepEncoder(dim, slots=slots, heads=heads)
        self.predictor = LatentPredictor(dim, slots=slots, heads=heads, ff=ff)
        self.bag_decoder = nn.Linear(dim, dim)

    def encode(self, tokens, mask):
        batch, window, length = tokens.shape
        hidden = self.embed(tokens).reshape(batch * window, length, -1)
        slots = self.encoder(hidden, mask.reshape(batch * window, length))
        return slots.reshape(batch, window, slots.shape[1], -1)

    def forward(self, tokens, mask):
        latents = self.encode(tokens, mask)
        predicted = self.predictor(latents)
        return latents, predicted, self.bag_decoder(predicted.mean(dim=2))


def lm_hidden(model, ids):
    """Causal hidden states of TransformerLM (same path as its forward)."""
    length = ids.shape[1]
    positions = torch.arange(length, device=ids.device)
    hidden = model.tok(ids) + model.pos(positions)[None, :, :]
    mask = torch.triu(
        torch.full((length, length), float("-inf"), device=ids.device,
                   dtype=hidden.dtype), diagonal=1)
    for block in model.blocks:
        hidden = block(hidden, mask)
    return model.ln(hidden)


def retrieval_accuracy(contexts, targets, pool, distractors=64, seed=0):
    """Top-1 rate for matching each context to its true next representation."""
    if not contexts:
        return 0.0
    generator = torch.Generator().manual_seed(seed)
    correct = 0
    for context, target in zip(contexts, targets):
        negatives = pool[torch.randint(
            0, pool.shape[0], (distractors,), generator=generator)]
        candidates = torch.cat([target.unsqueeze(0), negatives])
        scores = candidates @ context
        correct += int(scores.argmax().item() == 0)
    return correct / len(contexts)


def probe_accuracy(features, labels):
    train_rows = []
    test_rows = []
    for label in labels.unique():
        rows = (labels == label).nonzero(as_tuple=False).flatten().tolist()
        half = max(1, len(rows) // 2)
        train_rows.extend(rows[:half])
        test_rows.extend(rows[half:])
    if not test_rows:
        return 0.0
    onehot = F.one_hot(labels, num_classes=int(labels.max()) + 1).float()
    mapping = fit_linear_map(features[train_rows], onehot[train_rows],
                             ridge=1e-2)
    predicted = (features[test_rows] @ mapping).argmax(dim=-1)
    return float((predicted == labels[test_rows]).float().mean())


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--steps", type=int, default=800)
    parser.add_argument("--limit-docs", type=int, default=60)
    parser.add_argument("--batch", type=int, default=32)
    parser.add_argument("--window", type=int, default=4)
    parser.add_argument("--dim", type=int, default=64)
    parser.add_argument("--heads", type=int, default=4)
    parser.add_argument("--lm-layers", type=int, default=2)
    parser.add_argument("--slots", type=int, default=2)
    parser.add_argument("--bag-weight", type=float, default=0.0)
    parser.add_argument("--lr", type=float, default=1e-3)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    torch.manual_seed(args.seed)
    tokenizer = Tokenizer.from_file(str(ROOT / "data/chat_en_bpe8k.json"))
    documents = load_documents(tokenizer, limit_docs=args.limit_docs)
    if len(documents) < 4:
        raise SystemExit("not enough documents to probe")
    vocab = tokenizer.get_vocab_size()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    generator = torch.Generator().manual_seed(args.seed)

    jepa = SentenceJEPA(
        vocab, args.dim, args.heads, args.dim * 4, slots=args.slots).to(device)
    lm = TransformerLM(vocab, args.dim, args.lm_layers, args.heads,
                       args.dim * 4, max_seq=args.window * MAX_TOKENS).to(device)
    jepa_opt = torch.optim.AdamW(jepa.parameters(), lr=args.lr)
    lm_opt = torch.optim.AdamW(lm.parameters(), lr=args.lr)

    started = time.time()
    jepa_loss_value = lm_loss_value = None
    for step in range(args.steps):
        windows = sample_windows(documents, args.batch, args.window, generator)
        tokens, mask = (value.to(device) for value in padded_batch(windows))
        latents, predicted, bag = jepa(tokens, mask)
        bag_target = ((jepa.embed(tokens) * mask.unsqueeze(-1)).sum(2)
                      / mask.sum(2).clamp_min(1.0).unsqueeze(-1))
        jepa_loss = (F.mse_loss(predicted[:, :-1], latents[:, 1:].detach())
                     + 0.1 * sigreg(latents.reshape(-1, args.dim))
                     + args.bag_weight * F.mse_loss(
                         bag[:, :-1], bag_target[:, 1:].detach()))
        jepa_opt.zero_grad()
        jepa_loss.backward()
        jepa_opt.step()
        jepa_loss_value = float(jepa_loss.detach())

        ids = flat_batch(windows).to(device)
        logits = lm(ids[:, :-1])
        lm_loss = F.cross_entropy(
            logits.reshape(-1, vocab), ids[:, 1:].reshape(-1))
        lm_opt.zero_grad()
        lm_loss.backward()
        lm_opt.step()
        lm_loss_value = float(lm_loss.detach())
    elapsed = time.time() - started

    jepa.eval()
    lm.eval()
    labels = []
    jepa_features = []
    lm_features = []
    jepa_window_features = []
    lm_window_features = []
    jepa_context = []
    jepa_target = []
    lm_context = []
    lm_target = []
    with torch.no_grad():
        for index, doc in enumerate(documents):
            sentences = doc["sentences"]
            for start in range(0, len(sentences) - args.window + 1):
                window = sentences[start:start + args.window]
                tokens, mask = (value.to(device)
                                for value in padded_batch([(doc, window)]))
                latents, predicted, bag = jepa(tokens, mask)
                jepa_features.append(latents[0, -1].mean(dim=0))
                jepa_window_features.append(latents[0].mean(dim=(0, 1)))
                jepa_context.append(predicted[0, -2].mean(dim=0))
                jepa_target.append(latents[0, -1].mean(dim=0))
                ids = flat_batch([(doc, window)]).to(device)
                hidden = lm_hidden(lm, ids)
                offset = 0
                means = []
                for sentence in window:
                    length = len(sentence)
                    means.append(hidden[0, offset:offset + length].mean(dim=0))
                    offset += length
                lm_features.append(means[-1])
                lm_window_features.append(
                    torch.stack(means).mean(dim=0))
                lm_context.append(means[-2])
                lm_target.append(means[-1])
                labels.append(index)
    labels = torch.tensor(labels, device=device)
    jepa_features = torch.stack(jepa_features)
    lm_features = torch.stack(lm_features)
    jepa_window_features = torch.stack(jepa_window_features)
    lm_window_features = torch.stack(lm_window_features)
    jepa_probe = probe_accuracy(jepa_features, labels) if len(labels) > 4 else 0.0
    lm_probe = probe_accuracy(lm_features, labels) if len(labels) > 4 else 0.0
    jepa_retrieval = retrieval_accuracy(
        jepa_context, jepa_target, torch.stack(jepa_target))
    lm_retrieval = retrieval_accuracy(
        lm_context, lm_target, torch.stack(lm_target))

    report = {
        "device": str(device),
        "documents": len(documents),
        "vocab": vocab,
        "steps": args.steps,
        "jepa_params": sum(p.numel() for p in jepa.parameters()),
        "lm_params": sum(p.numel() for p in lm.parameters()),
        "jepa_loss": round(jepa_loss_value, 4),
        "lm_loss": round(lm_loss_value, 4),
        "jepa_doc_probe": round(jepa_probe, 4),
        "lm_doc_probe": round(lm_probe, 4),
        "jepa_window_probe": round(
            probe_accuracy(jepa_window_features, labels)
            if len(labels) > 4 else 0.0, 4),
        "lm_window_probe": round(
            probe_accuracy(lm_window_features, labels)
            if len(labels) > 4 else 0.0, 4),
        "jepa_next_retrieval": round(jepa_retrieval, 4),
        "lm_next_retrieval": round(lm_retrieval, 4),
        "chance": round(1.0 / max(1, len(documents)), 4),
        "seconds": round(elapsed, 2),
    }
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
