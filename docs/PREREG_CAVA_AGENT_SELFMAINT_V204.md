# Pre-registration: Cava Agent self-maintenance gate v204

Frozen 2026-12-20, before the v204 hidden test package is committed and
before any run. v1-v203 tasks are not reused. This is a single-region gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `ae2d377a` (the prereg commit that adds this
  package).
- Selector: `--replace-region
  src/atomzero/calibrate.py:recommend_threshold:lines:219:222` (complete
  score/label/mapping statements; top-level function).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_calibrate_recommend_threshold_bounds_t1.py` before the
  run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### calibrate.recommend_threshold accepts invalid target_precision and min_recall

`recommend_threshold` never validates `target_precision` or `min_recall`
before comparing float precision/recall against them. `None`/strings/lists
crash with opaque `TypeError`; `NaN`/`inf` silently make
`matched_target=False`; out-of-range values (`-0.1`, `1.1`) silently alter
the feasible set and can report `matched_target=True`, including through
`calibrate_file`/CLI.

Validate/convert both parameters (accept numeric or numeric strings, reject
booleans, non-numeric, non-finite and out-of-range values with `ValueError`)
while preserving valid recommendation behavior, mapping validation, and
length/empty-input errors.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
