# Pre-registration: Cava Agent self-maintenance gate v175

Frozen 2026-12-19, before the v175 hidden test package is committed and
before any run. v1-v174 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/calibrate.py:predict`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### predict() maps NaN to the maximum probability instead of rejecting it

`predict` in `src/atomzero/calibrate.py` calls `_interpolate` directly on the
raw score. For `NaN` every comparison is false, so the function falls through
to `y_values[-1]` and returns maximum confidence; `+/-inf` are silently
clamped too. The rest of the module validates scores through `_as_score`,
which raises `ValueError("score must be finite: ...")` (used by
`fit_isotonic`, `metrics` and `load_csv`).

Validate the score through `_as_score` in `predict` before interpolating;
finite scores must interpolate exactly as before.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
