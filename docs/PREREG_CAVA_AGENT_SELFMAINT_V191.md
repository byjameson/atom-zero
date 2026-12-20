# Pre-registration: Cava Agent self-maintenance gate v191

Frozen 2026-12-20, before the v191 hidden test package is committed and
before any run. v1-v190 tasks are not reused. This is a single-function gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict function semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `4bd0dec6` (the prereg commit that adds this
  package).
- Selector: `--replace src/atomzero/doc_memory.py:retrieval_confidence`
  (top-level function, lines 406-441 on current HEAD).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_doc_memory_retrieval_confidence_finite_t1.py` before
  the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one function edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### retrieval_confidence treats non-finite rerank scores as maximum confidence

In `src/atomzero/doc_memory.py`, `retrieval_confidence` converts each hit's
`rerank_score` with `float(hit.get("rerank_score") or 0.0)` and clamps with
`min(1.0, ...)` / `max(0.0, ...)` without checking `math.isfinite`. `NaN`,
`Infinity`, `-Infinity`, and numeric strings such as `"NaN"` bypass the
clamping because `min(1.0, nan)` evaluates to `1.0`, producing `score=1.0`,
`label="high"`, `margin=1.0`; a non-finite runner-up also inflates margin to
`1.0`.

Treat non-finite rerank scores as zero for both the winning hit and the
runner-up before computing score and margin, while preserving finite-score
calculations, invalid nonnumeric handling, and empty-hit behavior.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
