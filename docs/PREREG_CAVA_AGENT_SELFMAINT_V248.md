# Pre-registration: Cava Agent self-maintenance gate v248

Frozen 2026-12-21, before the v248 hidden test package is committed and
before any run. v1-v247 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `8ac6d485` (the prereg commit that adds this
  package).
- Selector: `--replace-region
  src/atomzero/transformer.py:generate:lines:95:99` (device/model eval/token id
  setup lines).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_transformer_generate_penalty_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### transformer.generate accepts invalid repetition_penalty values

`generate` uses `repetition_penalty` without validation, so zero/NaN/False
raise raw RuntimeError, negatives/+Inf corrupt logits, True is accepted as
1.0, and strings raise TypeError.

`generate` must reject boolean, non-numeric, non-finite or non-positive
`repetition_penalty` with `ValueError` before generation, while preserving
valid penalty outputs, sampling controls, `banned_ids` and stop behavior.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
