# Pre-registration: Cava Agent self-maintenance gate v177

Frozen 2026-12-19, before the v177 hidden test package is committed and
before any run. v1-v176 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/calibrate.py:recommend_threshold`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### recommend_threshold misses feasible thresholds by rounding candidate probabilities

`recommend_threshold` in `src/atomzero/calibrate.py` builds its candidate
thresholds from a 0.01 grid and `round(predict(mapping, score), 4)`. Rounding
a predicted probability up (for example `8/9` becomes `0.8889` which is
larger than the true value) makes the candidate exclude that whole
probability level, so the highest-recall threshold meeting the precision
target can be missed. Its docstring promises "Pick the highest-recall
threshold meeting the precision target."

Build candidate thresholds from the exact predicted probabilities and a
threshold just above each one (`math.nextafter(probability, math.inf)` when
`<= 1.0`) in addition to the grid; the highest-recall feasible threshold must
be found while clean separations keep working.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
