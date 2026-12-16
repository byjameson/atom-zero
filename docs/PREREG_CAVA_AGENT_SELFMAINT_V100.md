# Pre-registration: Cava Agent self-maintenance gate v100

Frozen 2026-12-16, before the v100 hidden test package is committed and
before any run. v1-v99 tasks are not reused. This is a **single-region numeric
validation** gate on `src/atomzero/self_improve.py` `_metric_number`.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate notes.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client
  (server memory cap applies), strict region semantics, bounded repair rounds,
  600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector:
  `src/atomzero/self_improve.py:_metric_number:find:not isinstance(value, (int, float))`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120` in the
  session.
- One plan call, one region edit, bounded repair round(s) per agent budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### self_improve.py `_metric_number` rejects non-finite metrics

`_metric_number` in `src/atomzero/self_improve.py` documents that it returns
a finite numeric metric, or `None`, but it only rejects booleans and
non-numeric values. `float("inf")`, `float("-inf")` and `float("nan")` pass
through and can be written into JSON evidence as non-standard tokens.

Required behavior:

- In `_metric_number`, replace only the rejection `if` statement so non-finite
  floats return `None`.
- Keep finite ints/floats, booleans and non-numeric values at their current
  behavior.
- Replace only the `if isinstance(value, bool) or not isinstance(...)` statement
  in `_metric_number`.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
