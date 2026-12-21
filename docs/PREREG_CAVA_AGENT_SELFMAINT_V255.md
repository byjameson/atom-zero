# Pre-registration: Cava Agent self-maintenance gate v255

Frozen 2026-12-21, before the v255 hidden test package is committed and
before any run. v1-v252 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `cd4bdc8e` (product HEAD before this package).
- Selector: `--replace-region src/atomzero/verifier_pipeline.py:generate_candidates:lines:167:168`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_verifier_generate_samples_guard_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### verifier_pipeline.generate_candidates coerces invalid samples values

`generate_candidates` only checks `samples < 0`, accepting booleans and
leaking raw TypeError for float/string/None values during generation.

`generate_candidates` must reject boolean, non-integer, string, None or
negative `samples` values with ValueError before any `_generate` call, while
preserving valid integer sample behavior (including zero greedy control).

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
