# Pre-registration: Cava Agent self-maintenance gate v165

Frozen 2026-12-18, before the v165 hidden test package is committed and
before any run. v1-v164 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/drift.py:_count:find:return int(value) if value.is_integer() else value`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### A fractional sample count is shown but never compared

`_count` in `src/atomzero/drift.py` keeps a non-integral float (for example
`n: 200.5`), so the report prints it as the baseline sample size while every
decision (the `n` delta and the `sample_size_dropped` alert) only handles
integers: the count looks known but takes part in nothing.

Replace the selected return statement so a fractional count is treated as
unknown (`None`), the same way a missing or non-numeric count already is.
Integer counts must keep working, including the sample-size drop alert.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
