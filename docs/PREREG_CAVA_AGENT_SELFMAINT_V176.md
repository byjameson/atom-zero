# Pre-registration: Cava Agent self-maintenance gate v176

Frozen 2026-12-19, before the v176 hidden test package is committed and
before any run. v1-v175 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/calibrate.py:fit_isotonic:find:if not scores:`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### fit_isotonic crashes on NumPy array inputs with an ambiguous truth value

`fit_isotonic` in `src/atomzero/calibrate.py` checks emptiness with
`if not scores:` after `len(scores) != len(labels)`. `metrics` and
`threshold_report` materialize their inputs to lists and accept NumPy arrays,
and numpy is declared as a dependency, but for a multi-element NumPy array
`not scores` raises `ValueError: The truth value of an array with more than
one element is ambiguous`, which also reaches `calibrate`.

Use a length check instead of truthiness for the empty guard, so NumPy array
inputs work through `fit_isotonic` and `calibrate`; empty input must still
raise `ValueError`.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
