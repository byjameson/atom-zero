# Pre-registration: Cava Agent self-maintenance gate v180

Frozen 2026-12-19, before the v180 hidden test package is committed and
before any run. v1-v179 tasks are not reused. This is a single-region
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

### predict accepts malformed isotonic mappings and leaks IndexError/KeyError

`predict` in `src/atomzero/calibrate.py` indexes `mapping["x_thresholds"]`
and `mapping["y_thresholds"]` without validation. Mismatched lengths or empty
mappings raise `IndexError`, missing keys raise `KeyError`, and unsorted or
non-monotonic thresholds silently interpolate nonsense; `metrics`,
`threshold_report` and `recommend_threshold` all delegate to `predict` and
inherit the behavior.

Validate the mapping shape in `predict`: it must be a dict with numeric
`x_thresholds` and `y_thresholds` of equal length >= 2, finite, sorted x,
non-decreasing y in 0..1; invalid mappings must raise `ValueError` while valid
mappings keep interpolating and clamping scores.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
