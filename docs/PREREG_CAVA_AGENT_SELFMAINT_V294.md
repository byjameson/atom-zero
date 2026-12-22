# Pre-registration: Cava Agent self-maintenance gate v294

Frozen 2026-12-22, before the v294 hidden test package is committed and before
any run. v1-v291 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-28 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `73465fce`.
- Selector: `--replace-region src/atomzero/teacher_verification.py:_min_support:lines:106:106`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_teacher_verification_min_support_overflow_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct on Colab T4 via Cloudflare quick tunnel,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### teacher_verification._min_support leaks OverflowError on huge Python ints

`_min_support` guards bool/non-numeric inputs and checks `math.isfinite`, but calls `float(value)` directly; a huge JSON-derived Python int such as `10**400` or `-(10**400)` raises `OverflowError` instead of the documented `ValueError` for a value outside [0, 1], leaking through `verify_answer(..., min_support=...)`.

`_min_support` must catch `OverflowError` from `float(value)` and raise the existing `ValueError("min_support must be a number between 0 and 1")`, preserving all other validation, valid endpoints, verification behavior and empty results.

## Decision bands
| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
