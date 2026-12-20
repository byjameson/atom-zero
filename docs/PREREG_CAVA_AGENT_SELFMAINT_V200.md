# Pre-registration: Cava Agent self-maintenance gate v200

Frozen 2026-12-20, before the v200 hidden test package is committed and
before any run. v1-v199 tasks are not reused. This is a three-target
single-line gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `b299a5cc` (the prereg commit that adds this
  package).
- Selectors (three complete single-statement regions):
  - `--replace-region src/atomzero/calibrate.py:metrics:lines:153:153`
  - `--replace-region src/atomzero/calibrate.py:threshold_report:lines:195:195`
  - `--replace-region src/atomzero/calibrate.py:recommend_threshold:lines:219:219`
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_calibrate_explicit_falsy_mapping_t1.py` before the
  run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, three region edits, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### calibrate treats explicit falsy mappings as absent

`metrics`, `threshold_report`, and `recommend_threshold` each use
`mapping = mapping or fit_isotonic(scores, labels)`, so explicit `{}` or
falsy non-dict mappings silently fit a default map instead of reaching
`predict()`'s malformed-mapping `ValueError`.

Replace the three statements with `if mapping is None: mapping =
fit_isotonic(scores, labels)` so only omitted/`None` mapping fits a default
map, explicit falsy/malformed mappings raise `ValueError`, and valid
explicit mappings and malformed non-empty mapping rejection remain intact.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
