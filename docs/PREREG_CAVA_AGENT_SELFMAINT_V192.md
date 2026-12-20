# Pre-registration: Cava Agent self-maintenance gate v192

Frozen 2026-12-20, before the v192 hidden test package is committed and
before any run. v1-v191 tasks are not reused. This is a single-function gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict function semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `f7f46dca` (the prereg commit that adds this
  package).
- Selector: `--replace src/atomzero/agent_runtime.py:calculate` (top-level
  function, lines 63-73 on current HEAD).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_agent_runtime_calculate_result_bounds_t1.py` before
  the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one function edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### agent_runtime.calculate bypasses result bounds for literals/unary values and returns complex results

`_eval_math` enforces `abs(value) > 10**12` only in the `ast.BinOp` branch and
exponent limits only for `ast.Pow`. `ast.Constant` and `ast.UnaryOp` return
unbounded values, and `calculate` stringifies the final value without
validation, so `"9"*13`, `"-" + "9"*13`, `"+" + "9"*13`, or parentheses
return oversized integers instead of raising `ValueError("result is too
large")`; `(-1) ** 0.5` leaks a complex result.

Validate the evaluated value in `calculate` before stringifying: reject
non-real/complex results and any result with magnitude above `10**12`
(including bare literals and unary expressions), while preserving valid
arithmetic, equality at the `10**12` boundary, existing `9 ** 9 ** 9`
rejection, and `1 / 0` raising `ZeroDivisionError`.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
