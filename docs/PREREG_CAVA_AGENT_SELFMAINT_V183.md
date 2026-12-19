# Pre-registration: Cava Agent self-maintenance gate v183

Frozen 2026-12-19, before the v183 hidden test package is committed and
before any run. v1-v182 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/calibrate.py:threshold_report`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### threshold_report accepts mismatched/empty inputs and out-of-range thresholds

`threshold_report` in `src/atomzero/calibrate.py` converts scores and labels
but never validates their lengths or emptiness before zipping, so with a
supplied mapping mismatched lists silently truncate or empty inputs return
nonsense. It also accepts thresholds above 1, below 0, NaN/inf, and crashes
with TypeError on non-numeric strings; `recommend_threshold` inherits the
length/empty weakness through `threshold_report`.

Validate equal lengths and non-empty inputs in `threshold_report`, convert
the threshold with `float`, require it to be finite and in 0..1 (raising
`ValueError` otherwise), and keep valid reports unchanged.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
