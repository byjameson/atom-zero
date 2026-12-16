# Pre-registration: Cava Agent self-maintenance gate v133

Frozen 2026-12-16, before the v133 hidden test package is committed and
before any run. v1-v132 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/instruction_check.py:check_reply:find:if len(pieces) == 2 and words(pieces[0]) and words(pieces[1]):`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### list_items undercounts when more than one segment contains "and"

`list_items` in `src/atomzero/instruction_check.py` counts inline items by
splitting on commas/semicolons and then expanding only the **last** segment on
its first `and`. A list such as "apples and pears, plums and figs" therefore
counts 3 items instead of 4, and "a, b and c and d" also counts 3 instead of 4.
A `min_items` rule rejects answers that do contain enough items.

Replace the selected `if len(pieces) == 2 ...:` statement so every segment is
expanded on all of its whole-word "and" groups, keeping the marker preference
and the existing single-group behavior unchanged.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
