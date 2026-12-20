# retrieval_confidence treats non-finite rerank scores as maximum confidence

In `src/atomzero/doc_memory.py`, `retrieval_confidence` converts each hit's
`rerank_score` with `float(hit.get("rerank_score") or 0.0)` and clamps with
`min(1.0, ...)` / `max(0.0, ...)` without checking `math.isfinite`. `NaN`,
`Infinity`, `-Infinity`, and numeric strings such as `"NaN"` therefore
bypass the finite clamping: `min(1.0, nan)` evaluates to `1.0`, so a
non-finite top score produces `score=1.0`, `label="high"`, `margin=1.0`.
A non-finite runner-up similarly inflates `margin` to `1.0`.

Treat non-finite rerank scores (NaN or +/-inf, including numeric strings) as
zero for both the winning hit and the runner-up before computing score and
margin, while preserving finite-score calculations, invalid nonnumeric
handling, and empty-hit behavior.
