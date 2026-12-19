"""Compare the lexical reranker with the saved docs JEPA reranker.

The corpus is docs/*.md. Each query is a long line from one document, so the
top-1 hit should come from that same source. Both rerankers see the same
lexical candidate list from ``DocMemory.search``; only the ordering differs.

``train_jepa_retrieval.py`` trains on the first ``--limit-docs`` documents
(300 by default), so evaluating on ``docs[:60]`` is in-sample. This script
defaults to the held-out range ``--start 300 --limit 60`` instead.

    python research/jepa_vs_lexical_rerank.py
    python research/jepa_vs_lexical_rerank.py --start 0 --limit 60
"""
from __future__ import annotations

import json
import random
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

import torch  # noqa: E402
from tokenizers import Tokenizer  # noqa: E402

from atomzero.doc_memory import DocMemory  # noqa: E402
from atomzero.jepa import load_jepa  # noqa: E402
from atomzero.jepa_rerank import JEPAReranker  # noqa: E402
from research.jepa_text_probe import SentenceJEPA  # noqa: E402

MAX_TOKENS = 32


def load_embedder(tokenizer, checkpoint="models/jepa_docs.pt"):
    payload = torch.load(ROOT / checkpoint, map_location="cpu",
                         weights_only=False)
    meta = payload.get("metadata", {}) or {}
    dim = int(meta.get("dim", 64))
    model = SentenceJEPA(tokenizer.get_vocab_size(), dim,
                         int(meta.get("heads", 4)), dim * 4,
                         slots=int(meta.get("slots", 2)))
    metadata = load_jepa(ROOT / checkpoint, model)
    model.eval()

    def embed(texts):
        if metadata.get("chunk_windows"):
            windows = []
            owners = []
            for row, text in enumerate(texts):
                ids = tokenizer.encode(str(text)).ids or [0]
                for start in range(0, len(ids), 16):
                    part = ids[start:start + MAX_TOKENS]
                    if not part:
                        break
                    windows.append(part)
                    owners.append(row)
            tokens = torch.zeros(len(windows), MAX_TOKENS, dtype=torch.long)
            mask = torch.zeros(len(windows), MAX_TOKENS)
            for index, part in enumerate(windows):
                tokens[index, :len(part)] = torch.tensor(part)
                mask[index, :len(part)] = 1.0
            with torch.no_grad():
                latents = model.encode(tokens.unsqueeze(1),
                                       mask.unsqueeze(1))
            vectors = latents.mean(dim=(1, 2))
            totals = torch.zeros(len(texts), vectors.shape[-1])
            counts = torch.zeros(len(texts), 1)
            owners_tensor = torch.tensor(owners)
            totals.index_add_(0, owners_tensor, vectors)
            counts.index_add_(0, owners_tensor,
                              torch.ones(len(windows), 1))
            return totals / counts.clamp_min(1)
        tokens = torch.zeros(len(texts), MAX_TOKENS, dtype=torch.long)
        mask = torch.zeros(len(texts), MAX_TOKENS)
        for row, text in enumerate(texts):
            ids = tokenizer.encode(str(text)).ids[:MAX_TOKENS]
            tokens[row, :len(ids)] = torch.tensor(ids)
            mask[row, :len(ids)] = 1.0
        with torch.no_grad():
            latents = model.encode(tokens.unsqueeze(1), mask.unsqueeze(1))
        return latents.mean(dim=(1, 2))

    return embed, metadata


def main(argv=None) -> int:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--checkpoint",
                        default="models/jepa_docs_retrieval_v11.pt")
    parser.add_argument("--start", type=int, default=300,
                        help="first document index (default: after the 300 "
                             "documents the retrieval trainer uses)")
    parser.add_argument("--limit", type=int, default=60)
    parser.add_argument("--k", type=int, default=8)
    args = parser.parse_args(argv)
    random.seed(0)
    tokenizer = Tokenizer.from_file(str(ROOT / "data/chat_en_bpe8k.json"))
    embed, metadata = load_embedder(tokenizer, args.checkpoint)
    reranker = JEPAReranker(embed)
    memory = DocMemory(Path(tempfile.mkdtemp()) / "docs.db")
    paths = sorted((ROOT / "docs").glob("*.md"))[
        args.start:args.start + args.limit]
    try:
        for path in paths:
            memory.add_text(str(path), path.read_text(
                encoding="utf-8", errors="replace"))
        queries = []
        semantic = []
        for path in paths:
            lines = [line.strip() for line in path.read_text(
                encoding="utf-8", errors="replace").splitlines()
                if len(line.strip()) > 60]
            if lines:
                queries.append((random.choice(lines), str(path)))
                topic = path.stem.replace("_", " ").replace("-", " ")
                semantic.append((f"What is {topic} about?", str(path)))
        def run_queries(pairs):
            lexical = jepa = counted = 0
            for query, source in pairs:
                hits = memory.search(query, k=args.k)
                if not hits:
                    continue
                counted += 1
                lexical += hits[0]["source"] == source
                reranked = reranker.rerank(query, hits, k=args.k)
                jepa += reranked[0]["source"] == source
            return counted, lexical, jepa

        counted, lexical, jepa = run_queries(queries)
        s_counted, s_lexical, s_jepa = run_queries(semantic)

        def hybrid_top1(pairs, weight=0.5):
            correct = total = 0
            for query, source in pairs:
                hits = memory.search(query, k=args.k)
                if not hits:
                    continue
                scores = reranker.score(
                    query, [hit.get("chunk", "") for hit in hits])
                blended = [
                    weight * (1.0 / (index + 1)) + (1 - weight) * score
                    for index, score in enumerate(scores)]
                best = max(range(len(hits)), key=lambda index: blended[index])
                total += 1
                correct += hits[best]["source"] == source
            return round(correct / max(1, total), 4)

        s_hybrid = hybrid_top1(semantic)
    finally:
        memory.close()
    report = {
        "documents": len(paths),
        "document_start": args.start,
        "k": args.k,
        "queries": counted,
        "lexical_top1": round(lexical / max(1, counted), 4),
        "jepa_top1": round(jepa / max(1, counted), 4),
        "semantic_queries": s_counted,
        "semantic_lexical_top1": round(s_lexical / max(1, s_counted), 4),
        "semantic_jepa_top1": round(s_jepa / max(1, s_counted), 4),
        "semantic_hybrid_top1": s_hybrid,
        "jepa_checkpoint": {k: metadata.get(k) for k in
                            ("documents", "dim", "slots", "steps",
                             "final_loss")},
    }
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
