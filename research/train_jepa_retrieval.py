"""Train the docs sentence JEPA with a retrieval objective.

Query lines and chunks of the same document are positives; other documents in
the batch are negatives (InfoNCE with a temperature). SIGReg keeps the latents
isotropic. The checkpoint is written with ``save_jepa`` so
``research/jepa_vs_lexical_rerank.py`` can load it.

    python research/train_jepa_retrieval.py --steps 1000
"""
from __future__ import annotations

import argparse
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

import torch  # noqa: E402
import torch.nn.functional as F  # noqa: E402
from tokenizers import Tokenizer  # noqa: E402

from atomzero.jepa import save_jepa, sigreg  # noqa: E402
from research.jepa_text_probe import MAX_TOKENS, SentenceJEPA  # noqa: E402


def make_batch(texts, tokenizer, device):
    tokens = torch.zeros(len(texts), 1, MAX_TOKENS, dtype=torch.long)
    mask = torch.zeros(len(texts), 1, MAX_TOKENS)
    for row, text in enumerate(texts):
        ids = tokenizer.encode(str(text)).ids[:MAX_TOKENS]
        tokens[row, 0, :len(ids)] = torch.tensor(ids)
        mask[row, 0, :len(ids)] = 1.0
    return tokens.to(device), mask.to(device)


def embed(model, tokenizer, texts, device):
    tokens, mask = make_batch(texts, tokenizer, device)
    latents = model.encode(tokens, mask)
    return latents.mean(dim=(1, 2))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--steps", type=int, default=1000)
    parser.add_argument("--batch", type=int, default=64)
    parser.add_argument("--dim", type=int, default=64)
    parser.add_argument("--heads", type=int, default=4)
    parser.add_argument("--slots", type=int, default=2)
    parser.add_argument("--temperature", type=float, default=0.07)
    parser.add_argument("--margin", type=float, default=0.2)
    parser.add_argument("--limit-docs", type=int, default=300)
    parser.add_argument("--lr", type=float, default=1e-3)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--topic-positive", action="store_true",
                        help="pair semantic queries with the document lead "
                             "paragraph instead of a random line")
    parser.add_argument("--out", default="models/jepa_docs_retrieval.pt")
    args = parser.parse_args(argv)

    torch.manual_seed(args.seed)
    random.seed(args.seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    tokenizer = Tokenizer.from_file(str(ROOT / "data/chat_en_bpe8k.json"))
    lines_by_doc = []
    for path in sorted((ROOT / "docs").glob("*.md"))[:args.limit_docs]:
        text = path.read_text(encoding="utf-8", errors="replace")
        lines = [line.strip() for line in text.splitlines()
                 if len(line.strip()) > 60]
        if len(lines) >= 2:
            lead = " ".join(text.split("\n\n")[0].split())
            lines_by_doc.append((path.stem, lines, lead))
    if len(lines_by_doc) < 8:
        raise SystemExit("not enough documents with long lines")
    model = SentenceJEPA(tokenizer.get_vocab_size(), args.dim, args.heads,
                         args.dim * 4, slots=args.slots).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr)
    last = None
    for step in range(args.steps):
        picked = [random.choice(lines_by_doc) for _ in range(args.batch)]
        queries = []
        semantic = []
        for stem, lines, _lead in picked:
            if random.random() < 0.5:
                topic = stem.replace("_", " ")
                queries.append(random.choice((
                    f"What is {topic} about?",
                    f"Explain {topic}.",
                    f"Give me an overview of {topic}.",
                    f"What does {topic} cover?",
                )))
                semantic.append(True)
            else:
                queries.append(random.choice(lines))
                semantic.append(False)
        positives = []
        for line, is_topic, (_stem, lines, lead) in zip(queries, semantic, picked):
            if args.topic_positive and is_topic and lead:
                positives.append(lead)
                continue
            other = random.choice(lines)
            while other == line and len(lines) > 1:
                other = random.choice(lines)
            positives.append(other)
        query_vectors = F.normalize(
            embed(model, tokenizer, queries, device), dim=-1)
        positive_vectors = F.normalize(
            embed(model, tokenizer, positives, device), dim=-1)
        logits = query_vectors @ positive_vectors.T / args.temperature
        target = torch.arange(len(queries), device=device)
        loss = (F.cross_entropy(logits, target)
                + 0.1 * sigreg(torch.cat([query_vectors,
                                         positive_vectors])))
        # Hard-negative mining: push away the most similar wrong document.
        without_diagonal = logits.masked_fill(
            torch.eye(len(queries), dtype=torch.bool, device=device),
            float("-inf"))
        hardest = without_diagonal.argmax(dim=1)
        margin = F.relu(
            (query_vectors * positive_vectors[hardest]).sum(dim=-1)
            - (query_vectors * positive_vectors[target]).sum(dim=-1)
            + args.margin).mean()
        loss = loss + margin
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        last = float(loss.detach())
        if step % 200 == 0:
            print(f"step {step:4d} loss {last:.4f}", flush=True)
    metadata = {
        "kind": "sentence_jepa_retrieval",
        "objective": "info_nce",
        "temperature": args.temperature,
        "documents": len(lines_by_doc),
        "dim": args.dim,
        "heads": args.heads,
        "slots": args.slots,
        "max_tokens": MAX_TOKENS,
        "steps": args.steps,
        "seed": args.seed,
        "topic_positive": bool(args.topic_positive),
        "final_loss": round(last, 4),
        "tokenizer": "data/chat_en_bpe8k.json",
    }
    path = save_jepa(ROOT / args.out, model.cpu(), metadata)
    print(f"saved {path} (documents {len(lines_by_doc)}, loss {last:.4f})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
