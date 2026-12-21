# Pre-registration: Cava Agent self-maintenance gate v249

Frozen 2026-12-21, before the v249 hidden test package is committed and
before any run. v1-v248 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `11094db4` (the prereg commit that adds this
  package).
- Selector: `--replace-region
  src/atomzero/jepa_rerank.py:JEPAReranker.__init__:lines:35:42` (lexical
  weight validation through assignment).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_jepa_rerank_lexical_weight_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### JEPAReranker.__init__ coerces invalid lexical_weight values

`JEPAReranker.__init__` uses `float(lexical_weight)` validation, accepting
booleans and numeric strings and leaking raw TypeError for containers instead
of ValueError.

`JEPAReranker.__init__` must accept `lexical_weight` only as `None` or a
non-bool finite numeric value in `[0,1]`, raising `ValueError` for booleans,
strings, non-numeric objects, non-finite values and out-of-range values, while
preserving valid weights and other constructor checks.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
