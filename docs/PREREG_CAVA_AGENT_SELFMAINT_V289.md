# Pre-registration: Cava Agent self-maintenance gate v289

Frozen 2026-12-22, before the v289 hidden test package is committed and before
any run. v1-v288 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-27 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `bbaa6a17`.
- Selector: `--replace-region src/atomzero/escalation.py:_unit_number:lines:134:134`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_escalation_unit_number_huge_int_overflow_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct on Colab T4 via Cloudflare quick tunnel,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### escalation._unit_number leaks OverflowError on huge Python ints

`_unit_number` guards bool/non-numeric inputs and checks `math.isfinite`, but calls `float(value)` directly; a huge JSON-derived Python int (e.g. `10**400` or `-(10**400)`) raises `OverflowError` instead of the documented `ValueError` for a value outside `[0, 1]`, leaking through `decide` task confidence/policy `min_local_confidence` and the CLI.

`_unit_number` must catch `OverflowError` from `float(value)` and raise the existing `ValueError(f"{name} must be a number between 0 and 1")`, preserving all other validation, routing and CLI behavior.

## Decision bands
| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
