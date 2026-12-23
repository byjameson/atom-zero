# neural_reranker.rerank negative k

In `src/atomzero/neural_embedder.py`, `NeuralReranker.rerank()` uses `ranked[:k]` directly. A negative `k` slices from the end and returns suffix-dropped hits instead of an empty list for a non-positive limit.

Non-positive `k` must return `[]`; positive/default ordering, precomputed `neural_score` handling, tie order, empty hits and input immutability stay unchanged.
