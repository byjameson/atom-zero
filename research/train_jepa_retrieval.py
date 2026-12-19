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


def same_source_mask(sources, device):
    """True where two batch entries come from the same source document."""
    return same_source_matrix(sources, sources, device)


def same_source_matrix(row_sources, column_sources, device):
    """Rectangular same-source mask for query rows vs candidate columns."""
    if not row_sources:
        return torch.zeros(0, len(column_sources), dtype=torch.bool,
                           device=device)
    return torch.tensor(
        [[left == right for right in column_sources]
         for left in row_sources],
        dtype=torch.bool, device=device)


def append_hard_negatives(queries, sources, memory, cache,
                          count, k=8, eligible=None):
    """Return extra lexical hard-negative (text, source) pairs per query."""
    if count <= 0 or memory is None:
        return [], []
    texts, owners = [], []
    for index, (query, source) in enumerate(zip(queries, sources)):
        if eligible is not None and not eligible[index]:
            continue
        cached = cache.get(query)
        if cached is None:
            hits = memory.search(query, k=max(k, count * 3 + 2))
            cached = [(hit.get("source", ""), hit.get("chunk", ""))
                      for hit in hits
                      if hit.get("source") and hit.get("chunk")]
            cache[query] = cached
        chosen = [(item_source, chunk) for item_source, chunk in cached
                  if item_source != source][:count]
        for item_source, chunk in chosen:
            texts.append(chunk)
            owners.append(item_source)
    return texts, owners


def hardest_negative_index(scores, valid_negatives):
    """Index of the highest-scoring unmasked negative column per row."""
    if scores.shape != valid_negatives.shape:
        raise ValueError("scores and valid_negatives must have equal shape")
    masked = scores.masked_fill(~valid_negatives, float("-inf"))
    hardest = masked.argmax(dim=1)
    has_negative = valid_negatives.any(dim=1)
    return hardest, has_negative


def regularization_loss(raw_queries, raw_positives):
    """SIGReg on raw pre-normalization embeddings (not unit-normalized)."""
    count = raw_queries.shape[0]
    return 0.1 * sigreg(torch.cat([raw_queries, raw_positives[:count]]))


def window_regularization_loss(raw_query_windows, raw_true_means):
    """SIGReg over all raw query windows plus raw true-document means."""
    return 0.1 * sigreg(torch.cat([raw_query_windows, raw_true_means]))


def window_pair_scores(query_window_vectors, query_owners,
                       doc_window_vectors, doc_owners, batch, columns):
    """Max query-window x document-window cosine per (query row, column)."""
    similarities = query_window_vectors @ doc_window_vectors.T
    device = query_window_vectors.device
    query_count = query_window_vectors.shape[0]
    per_window = torch.full((query_count, columns), float("-inf"),
                            device=device)
    per_window = per_window.scatter_reduce(
        1, doc_owners.unsqueeze(0).expand(query_count, -1),
        similarities, reduce="amax", include_self=True)
    scores = torch.full((batch, columns), float("-inf"), device=device)
    return scores.scatter_reduce(
        0, query_owners.unsqueeze(1).expand(-1, columns),
        per_window, reduce="amax", include_self=True)


def blocked_entries(shared_source, semantic, extra_start, literal_only,
                    device):
    """Mask same-source pairs and literal-only hard negatives on topic rows."""
    blocked = shared_source.clone()
    if literal_only and extra_start < blocked.shape[1] and any(semantic):
        rows = torch.tensor(semantic, dtype=torch.bool, device=device)
        blocked[rows, extra_start:] = True
    return blocked


def encode_windows(model, tokenizer, texts, device, stride=16):
    """Encode every 32-token window, returning (vectors, owners)."""
    windows = []
    owners = []
    for index, text in enumerate(texts):
        ids = tokenizer.encode(str(text)).ids or [0]
        parts = [ids[start:start + MAX_TOKENS]
                 for start in range(0, len(ids), stride)
                 if ids[start:start + MAX_TOKENS]]
        for part in parts:
            windows.append(part)
            owners.append(index)
    tokens = torch.zeros(len(windows), 1, MAX_TOKENS, dtype=torch.long)
    mask = torch.zeros(len(windows), 1, MAX_TOKENS)
    for row, part in enumerate(windows):
        tokens[row, 0, :len(part)] = torch.tensor(part)
        mask[row, 0, :len(part)] = 1.0
    latents = model.encode(tokens.to(device), mask.to(device))
    vectors = latents.mean(dim=(1, 2))
    return vectors, torch.tensor(owners, device=device)


def embed_windows(model, tokenizer, texts, device, stride=16):
    """Mean of 32-token windows over the full text (differentiable)."""
    vectors, owners = encode_windows(model, tokenizer, texts, device,
                                     stride=stride)
    totals = torch.zeros(len(texts), vectors.shape[-1], device=device)
    counts = torch.zeros(len(texts), 1, device=device)
    totals.index_add_(0, owners, vectors)
    counts.index_add_(0, owners, torch.ones(len(vectors), 1, device=device))
    return totals / counts.clamp_min(1)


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
    parser.add_argument("--literal-chunk", action="store_true",
                        help="pair literal queries with the real chunk that "
                             "contains the query line")
    parser.add_argument("--window-embed", action="store_true",
                        help="embed texts as the mean of 32-token windows "
                             "and record chunk_windows in metadata")
    parser.add_argument("--window-loss", action="store_true",
                        help="score each document by its best-matching "
                             "32-token window in InfoNCE, matching max-window "
                             "evaluation; implies chunk_windows metadata")
    parser.add_argument("--query-max-window", action="store_true",
                        help="score each query/document pair by max over "
                             "query-window x document-window cosine "
                             "(requires --window-loss)")
    parser.add_argument("--hard-negatives", type=int, default=0,
                        help="append K lexical-search hard-negative chunks "
                             "per query as extra InfoNCE columns")
    parser.add_argument("--hard-negatives-literal-only", action="store_true",
                        help="only add lexical hard negatives for literal "
                             "queries, leaving semantic topic queries intact")
    parser.add_argument("--out", default="models/jepa_docs_retrieval.pt")
    args = parser.parse_args(argv)
    if args.query_max_window and not args.window_loss:
        parser.error("--query-max-window requires --window-loss")

    torch.manual_seed(args.seed)
    random.seed(args.seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    tokenizer = Tokenizer.from_file(str(ROOT / "data/chat_en_bpe8k.json"))
    from atomzero.doc_memory import _chunks
    memory = None
    hard_cache = {}
    if args.hard_negatives > 0:
        import tempfile
        from atomzero.doc_memory import DocMemory
        memory = DocMemory(Path(tempfile.mkdtemp()) / "train_docs.db")
    lines_by_doc = []
    for path in sorted((ROOT / "docs").glob("*.md"))[:args.limit_docs]:
        text = path.read_text(encoding="utf-8", errors="replace")
        lines = [line.strip() for line in text.splitlines()
                 if len(line.strip()) > 60]
        if len(lines) >= 2:
            lead = " ".join(text.split("\n\n")[0].split())
            lines_by_doc.append((path.stem, lines, lead, _chunks(text),
                                 str(path), text))
            if memory is not None:
                memory.add_text(str(path), text, title=path.stem)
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
        for stem, lines, _lead, _chunks_list, _source, _text in picked:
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
        for line, is_topic, (_stem, lines, lead, chunks_list,
                             _source, _text) in zip(
                queries, semantic, picked):
            if args.topic_positive and is_topic and lead:
                positives.append(lead)
                continue
            if args.literal_chunk and not is_topic:
                containing = next(
                    (chunk for chunk in chunks_list if line in chunk), None)
                if containing:
                    positives.append(containing)
                    continue
            other = random.choice(lines)
            while other == line and len(lines) > 1:
                other = random.choice(lines)
            positives.append(other)
        sources = [item[4] for item in picked]
        extra_texts, extra_sources = append_hard_negatives(
            queries, sources, memory, hard_cache,
            args.hard_negatives,
            eligible=([not flag for flag in semantic]
                      if args.hard_negatives_literal_only else None)
        ) if args.hard_negatives else ([], [])
        column_texts = positives + extra_texts
        column_sources = sources + extra_sources
        target = torch.arange(len(queries), device=device)
        same_source = same_source_matrix(sources, column_sources, device)
        confirm = torch.zeros(
            len(queries), len(column_texts), dtype=torch.bool,
            device=device)
        confirm[target, target] = True
        shared_source = blocked_entries(
            same_source & ~confirm, semantic, len(positives),
            args.hard_negatives_literal_only and args.hard_negatives > 0,
            device)
        valid_negatives = ~shared_source & ~confirm
        if args.window_loss:
            raw_vectors, owners = encode_windows(
                model, tokenizer, column_texts, device)
            window_vectors = F.normalize(raw_vectors, dim=-1)
            totals = torch.zeros(
                len(column_texts), raw_vectors.shape[-1], device=device)
            counts = torch.zeros(len(column_texts), 1, device=device)
            totals.index_add_(0, owners, raw_vectors)
            counts.index_add_(
                0, owners, torch.ones(len(raw_vectors), 1, device=device))
            raw_mean = totals / counts.clamp_min(1)
            if args.query_max_window:
                raw_query_windows, query_owners = encode_windows(
                    model, tokenizer, queries, device)
                query_window_vectors = F.normalize(
                    raw_query_windows, dim=-1)
                doc_scores = window_pair_scores(
                    query_window_vectors, query_owners,
                    window_vectors, owners, len(queries),
                    len(column_texts))
                reg = window_regularization_loss(
                    raw_query_windows, raw_mean[:len(queries)])
            else:
                raw_queries = embed_windows(
                    model, tokenizer, queries, device)
                query_vectors = F.normalize(raw_queries, dim=-1)
                similarities = query_vectors @ window_vectors.T
                doc_scores = torch.full(
                    (len(queries), len(column_texts)),
                    float("-inf"), device=device)
                doc_scores = doc_scores.scatter_reduce(
                    1, owners.unsqueeze(0).expand(len(queries), -1),
                    similarities, reduce="amax", include_self=True)
                reg = regularization_loss(raw_queries, raw_mean)
            logits = (doc_scores / args.temperature).masked_fill(
                shared_source, float("-inf"))
            loss = F.cross_entropy(logits, target) + reg
            hardest, has_negative = hardest_negative_index(
                logits, valid_negatives)
            margin_terms = F.relu(
                doc_scores[target, hardest]
                - doc_scores[target, target]
                + args.margin)
            margin = (margin_terms * has_negative.to(margin_terms.dtype)
                      ).sum() / has_negative.sum().clamp_min(1)
            loss = loss + margin
        else:
            embedder = embed_windows if args.window_embed else embed
            raw_queries = embedder(model, tokenizer, queries, device)
            query_vectors = F.normalize(raw_queries, dim=-1)
            raw_positives = embedder(model, tokenizer, column_texts, device)
            positive_vectors = F.normalize(raw_positives, dim=-1)
            logits = (query_vectors @ positive_vectors.T
                      / args.temperature).masked_fill(
                          shared_source, float("-inf"))
            loss = (F.cross_entropy(logits, target)
                    + regularization_loss(raw_queries, raw_positives))
            # Hard-negative mining: push away the most similar wrong document.
            hardest, has_negative = hardest_negative_index(
                logits, valid_negatives)
            margin_terms = F.relu(
                (query_vectors * positive_vectors[hardest]).sum(dim=-1)
                - (query_vectors * positive_vectors[target]).sum(dim=-1)
                + args.margin)
            margin = (margin_terms * has_negative.to(margin_terms.dtype)
                      ).sum() / has_negative.sum().clamp_min(1)
            loss = loss + margin
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        last = float(loss.detach())
        if step % 200 == 0:
            print(f"step {step:4d} loss {last:.4f}", flush=True)
    if memory is not None:
        memory.close()
    metadata = {
        "kind": "sentence_jepa_retrieval",
        "objective": "info_nce",
        "temperature": args.temperature,
        "documents": len(lines_by_doc),
        "limit_docs": args.limit_docs,
        "training_sources": [
            Path(item[4]).relative_to(ROOT).as_posix()
            for item in lines_by_doc],
        "scoring": ("max_window" if args.window_loss
                    else ("mean_window" if args.window_embed
                          else "first_window")),
        "dim": args.dim,
        "heads": args.heads,
        "slots": args.slots,
        "max_tokens": MAX_TOKENS,
        "steps": args.steps,
        "seed": args.seed,
        "topic_positive": bool(args.topic_positive),
        "literal_chunk": bool(args.literal_chunk),
        "chunk_windows": bool(args.window_embed or args.window_loss),
        "window_loss": bool(args.window_loss),
        "query_max_window": bool(args.query_max_window),
        "hard_negatives": int(args.hard_negatives),
        "hard_negatives_literal_only": bool(
            args.hard_negatives_literal_only),
        "same_source_masked": True,
        "final_loss": round(last, 4),
        "tokenizer": "data/chat_en_bpe8k.json",
    }
    path = save_jepa(ROOT / args.out, model.cpu(), metadata)
    print(f"saved {path} (documents {len(lines_by_doc)}, loss {last:.4f})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
