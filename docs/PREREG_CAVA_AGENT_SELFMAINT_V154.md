# Pre-registration: Cava Agent self-maintenance gate v154

Frozen 2026-12-18, before the v154 hidden test package is committed and
before any run. v1-v153 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/citation_gate.py:_normalize_calibration:find:if list(x_values) != sorted(x_values):`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### Citation calibration accepts a non-monotone probability map

`_normalize_calibration` in `src/atomzero/citation_gate.py` checks that the x
thresholds are sorted and that both lists are finite, but it never checks that
the y thresholds are non-decreasing. A calibration such as
`x=[0.0, 0.5, 1.0], y=[1.0, 0.0, 1.0]` is accepted and produces an inverted
gate: a hit with score 0.1 gets probability 0.8 while a hit with score 0.6
gets 0.2, so better evidence is rejected first. `atomzero.calibrate` only fits
isotonic maps, so such a file can only come from a hand-edited or corrupted
calibration.

Replace the selected x-sorted check statement so the y thresholds are also
required to be non-decreasing, with a clear `ValueError`. Valid monotone
calibrations must keep loading unchanged.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
