# Pre-registration: Cava Agent self-maintenance gate v138

Frozen 2026-12-16, before the v138 hidden test package is committed and
before any run. v1-v137 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/instruction_check.py:list_items:find:last = parts[-1]`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### min_items crashes on a reply without words

`list_items` in `src/atomzero/instruction_check.py` splits the reply on commas
and semicolons and filters out fragments without words. For a reply that has no
words at all (for example `"**"`, `"="` or `";?"`) the filtered list is empty,
and `last = parts[-1]` raises `IndexError: list index out of range`. A
`min_items` rule therefore crashes the checker instead of reporting zero items.

Replace the selected `last = parts[-1]` statement so an empty list returns 0
items, keeping the marker preference and the existing counting for non-empty
replies.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
