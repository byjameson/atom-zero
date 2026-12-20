# Pre-registration: Cava Agent self-maintenance gate v218

Frozen 2026-12-20, before the v218 hidden test package is committed and
before any run. v1-v217 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `42184a43` (the prereg commit that adds this
  package).
- Selector: `--replace-region
  src/atomzero/memory_extractor.py:parse_proposals:lines:85:93` (the
  confidence extraction/float/min-max clamp block, including line 93).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_memory_extractor_nonfinite_confidence_t1.py` before
  the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### memory_extractor.parse_proposals accepts non-finite confidence values

`parse_proposals` coerces confidence with `float()` and clamps it without
checking finiteness, so `NaN`/`Infinity`/`-Infinity`/overflowing literals
become `0.0` or `1.0` instead of the invalid-confidence fallback `0.5`.

`parse_proposals` must map non-finite confidence values to `0.5` while
preserving valid finite rounding, finite out-of-range clamping (`1.4 -> 1.0`,
`-0.4 -> 0.0`), bool/non-numeric fallback, dedupe, and `max_items`.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
