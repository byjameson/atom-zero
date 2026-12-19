# Pre-registration: Cava Agent self-maintenance gate v174

Frozen 2026-12-19, before the v174 hidden test package is committed and
before any run. v1-v173 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/contradictions.py:_plain_number`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### Long numbers crash contradiction comparison with InvalidOperation

`_plain_number` in `src/atomzero/contradictions.py` formats an integral
`Decimal` with `value.quantize(Decimal(1))` and a fractional one with
`format(value.normalize(), "f")`. Both use the default 28-digit Decimal
context, so a 29+ digit number (for example a long account id, or a large
measured value) raises `decimal.InvalidOperation` inside
`compare_sources` / `extract_claims`.

Format the exact `Decimal` without context rounding and trim trailing
fractional zeros; an equal long number must compare without a conflict and a
different one must report `numeric_mismatch`.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
