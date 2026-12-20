# Pre-registration: Cava Agent self-maintenance gate v217

Frozen 2026-12-20, before the v217 hidden test package is committed and
before any run. v1-v216 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `3901b336` (the prereg commit that adds this
  package).
- Selector: `--replace-region
  src/atomzero/answerability.py:_normalize_profile:lines:298:311` (the
  coefficient/intercept float conversion plus calibration x/y conversion and
  ordering checks).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_answerability_profile_finite_values_t1.py` before the
  run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### answerability._normalize_profile accepts non-finite profile values

`_normalize_profile` calls `float(...)` on coefficients, intercept, and
calibration x/y without finite checks, accepting `NaN`/`Infinity` and enabling
the gate with corrupted probabilities.

`_normalize_profile` must reject non-finite coefficients, intercept, and
calibration x/y values with `ValueError` (making `load_profile` raise and
`AnswerabilityGate` report `invalid_profile`), while preserving valid
profiles, calibration ordering/length checks, prevalence/method validation,
and probability math.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
