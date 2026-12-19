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


def resolve_window_scoring(metadata: dict, scoring: str = "auto") -> bool:
    """Resolve whether chunk scoring uses the best window or the mean.

    ``auto`` enables max-window scoring only for checkpoints trained with
    ``--window-loss`` (or explicitly marked ``scoring == "max_window"``);
    legacy ``--window-embed`` checkpoints are mean-window unless ``max`` is
    requested explicitly.
    """
    if scoring == "max":
        return True
    if scoring == "mean":
        return False
    if scoring == "auto":
        return (bool(metadata.get("window_loss"))
                or metadata.get("scoring") == "max_window")
    raise ValueError(f"unknown scoring mode: {scoring}")


def default_start(metadata: dict) -> int:
    """Held-out default start derived from recorded training size."""
    return int(metadata.get("limit_docs")
               or metadata.get("documents")
               or 300)


def training_overlap(metadata: dict, eval_paths, root: Path = ROOT):
    """Return overlapping relative sources, or None if not recorded."""
    sources = metadata.get("training_sources")
    if not isinstance(sources, list):
        return None
    eval_sources = {path.relative_to(root).as_posix() for path in eval_paths}
    return sorted(set(str(item) for item in sources) & eval_sources)


def best_source_ranks(ranked_hits):
    """Map each source to its best (first) rank and highest JEPA score."""
    ranks = {}
    scores = {}
    for index, hit in enumerate(ranked_hits):
        source = hit["source"]
        ranks.setdefault(source, index)
        score = float(hit["jepa_score"])
        if source not in scores or score > scores[source]:
            scores[source] = score
    return ranks, scores


def load_embedder(tokenizer, checkpoint="models/jepa_docs_retrieval_v11.pt",
                  scoring: str = "auto"):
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
            return torch.stack([window_vectors(text).mean(dim=0)
                                for text in texts])
        tokens = torch.zeros(len(texts), MAX_TOKENS, dtype=torch.long)
        mask = torch.zeros(len(texts), MAX_TOKENS)
        for row, text in enumerate(texts):
            ids = tokenizer.encode(str(text)).ids[:MAX_TOKENS]
            tokens[row, :len(ids)] = torch.tensor(ids)
            mask[row, :len(ids)] = 1.0
        with torch.no_grad():
            latents = model.encode(tokens.unsqueeze(1), mask.unsqueeze(1))
        return latents.mean(dim=(1, 2))

    def window_vectors(text):
        ids = tokenizer.encode(str(text)).ids or [0]
        windows = []
        for start in range(0, len(ids), 16):
            part = ids[start:start + MAX_TOKENS]
            if not part:
                break
            windows.append(part)
        tokens = torch.zeros(len(windows), MAX_TOKENS, dtype=torch.long)
        mask = torch.zeros(len(windows), MAX_TOKENS)
        for index, part in enumerate(windows):
            tokens[index, :len(part)] = torch.tensor(part)
            mask[index, :len(part)] = 1.0
        with torch.no_grad():
            latents = model.encode(tokens.unsqueeze(1), mask.unsqueeze(1))
        return latents.mean(dim=(1, 2))

    use_window_scoring = resolve_window_scoring(metadata, scoring)
    embed.window_embed = window_vectors if use_window_scoring else None
    embed.window_scoring = "max" if use_window_scoring else "mean"

    return embed, metadata


def main(argv=None) -> int:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--checkpoint",
                        default="models/jepa_docs_retrieval_v11.pt")
    parser.add_argument("--start", type=int, default=None,
                        help="first document index (default: metadata "
                             "limit_docs/documents, usually 300)")
    parser.add_argument("--limit", type=int, default=60)
    parser.add_argument("--k", type=int, default=8)
    parser.add_argument("--scoring", choices=("auto", "max", "mean"),
                        default="auto",
                        help="auto: max-window only for window-loss "
                             "checkpoints; legacy checkpoints need max")
    parser.add_argument("--hybrid-weight", type=float, default=0.5)
    parser.add_argument("--title-view", action="store_true",
                        help="also score the hit title as a JEPA view")
    parser.add_argument("--query-max-window", action="store_true",
                        help="score every query-window/document-window pair "
                             "and keep the maximum")
    parser.add_argument("--allow-train-overlap", action="store_true")
    args = parser.parse_args(argv)
    tokenizer = Tokenizer.from_file(str(ROOT / "data/chat_en_bpe8k.json"))
    embed, metadata = load_embedder(
        tokenizer, args.checkpoint, scoring=args.scoring)
    reranker = JEPAReranker(
        embed, window_embed=getattr(embed, "window_embed", None),
        title_view=args.title_view, query_windows=args.query_max_window)
    start = default_start(metadata) if args.start is None else args.start
    paths = sorted((ROOT / "docs").glob("*.md"))[start:start + args.limit]
    overlap = training_overlap(metadata, paths)
    if overlap and not args.allow_train_overlap:
        raise SystemExit(
            f"train/eval overlap: {len(overlap)} sources: {overlap[:3]}")
    memory = DocMemory(Path(tempfile.mkdtemp()) / "docs.db")
    try:
        for path in paths:
            memory.add_text(str(path), path.read_text(
                encoding="utf-8", errors="replace"))
        queries = []
        semantic = []
        query_rng = random.Random(0)
        for path in paths:
            lines = [line.strip() for line in path.read_text(
                encoding="utf-8", errors="replace").splitlines()
                if len(line.strip()) > 60]
            if lines:
                queries.append((query_rng.choice(lines), str(path)))
                topic = path.stem.replace("_", " ").replace("-", " ")
                semantic.append((f"What is {topic} about?", str(path)))

        def run_queries(pairs):
            counts = {"counted": 0, "lexical": 0, "jepa": 0,
                      "rank_hybrid": 0, "score_hybrid": 0, "raw_hybrid": 0,
                      "lex_score_hybrid": 0}
            weight = args.hybrid_weight
            for query, source in pairs:
                hits = memory.search(query, k=args.k)
                if not hits:
                    continue
                counts["counted"] += 1
                counts["lexical"] += hits[0]["source"] == source
                ranked = reranker.rerank(query, hits, k=args.k)
                counts["jepa"] += ranked[0]["source"] == source
                jepa_rank, jepa_score = best_source_ranks(ranked)
                fallback = min(jepa_score.values(), default=-1.0)
                raw_scores = [jepa_score.get(hit["source"], fallback)
                              for hit in hits]
                low, high = min(raw_scores), max(raw_scores)
                normalized = [
                    (value - low) / (high - low) if high > low else 0.5
                    for value in raw_scores]
                raw_best = max(
                    range(len(hits)),
                    key=lambda index: weight / (index + 1)
                    + (1 - weight) * raw_scores[index])
                counts["raw_hybrid"] += hits[raw_best]["source"] == source
                lex_scores = [float(hit.get("rerank_score") or 0.0)
                              for hit in hits]
                lex_best = max(
                    range(len(hits)),
                    key=lambda index: weight * lex_scores[index]
                    + (1 - weight) * raw_scores[index])
                counts["lex_score_hybrid"] += hits[lex_best]["source"] == source
                rank_best = max(
                    range(len(hits)),
                    key=lambda index: weight / (index + 1)
                    + (1 - weight) / (jepa_rank.get(
                        hits[index]["source"], len(hits)) + 1))
                counts["rank_hybrid"] += hits[rank_best]["source"] == source
                score_best = max(
                    range(len(hits)),
                    key=lambda index: weight / (index + 1)
                    + (1 - weight) * normalized[index])
                counts["score_hybrid"] += hits[score_best]["source"] == source
            return counts

        literal_counts = run_queries(queries)
        semantic_counts = run_queries(semantic)
    finally:
        memory.close()

    def rate(counts, key):
        return round(counts[key] / max(1, counts["counted"]), 4)

    provenance = {key: metadata.get(key) for key in (
        "documents", "limit_docs", "dim", "slots", "steps", "final_loss",
        "chunk_windows", "window_loss", "scoring", "same_source_masked",
        "hard_negatives", "hard_negatives_literal_only", "topic_positive",
        "literal_chunk", "seed", "training_sources_recorded",
        "candidate_loss", "candidate_loss_weight", "candidate_margin_weight",
        "candidates", "title_view", "candidate_scoring",
        "query_max_window", "title_aux", "title_aux_weight",
        "title_aux_literal_only", "title_aux_mode",
        "title_aux_same_source_masked", "title_aux_raw_sigreg",
        "title_aux_final_loss")}
    provenance["training_sources_recorded"] = isinstance(
        metadata.get("training_sources"), list)
    report = {
        "documents": len(paths),
        "document_start": start,
        "k": args.k,
        "queries": literal_counts["counted"],
        "lexical_top1": rate(literal_counts, "lexical"),
        "jepa_top1": rate(literal_counts, "jepa"),
        "literal_rank_hybrid_top1": rate(literal_counts, "rank_hybrid"),
        "literal_score_hybrid_top1": rate(literal_counts, "score_hybrid"),
        "literal_raw_hybrid_top1": rate(literal_counts, "raw_hybrid"),
        "literal_lex_score_hybrid_top1": rate(
            literal_counts, "lex_score_hybrid"),
        "semantic_queries": semantic_counts["counted"],
        "semantic_lexical_top1": rate(semantic_counts, "lexical"),
        "semantic_jepa_top1": rate(semantic_counts, "jepa"),
        "semantic_hybrid_top1": rate(semantic_counts, "raw_hybrid"),
        "semantic_rank_hybrid_top1": rate(semantic_counts, "rank_hybrid"),
        "semantic_score_hybrid_top1": rate(semantic_counts, "score_hybrid"),
        "semantic_lex_score_hybrid_top1": rate(
            semantic_counts, "lex_score_hybrid"),
        "hybrid_weight": args.hybrid_weight,
        "title_view": bool(args.title_view),
        "query_max_window": bool(args.query_max_window),
        "scoring": args.scoring,
        "window_scoring_effective": getattr(
            embed, "window_scoring", "mean"),
        "train_eval_overlap_checked": overlap is not None,
        "train_eval_overlap": len(overlap) if overlap is not None else None,
        "jepa_checkpoint": provenance,
    }
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
