# Pre-registration: Cava Agent self-maintenance gate v122

Frozen 2026-12-16, before the v122 hidden test package is committed and
before any run. v1-v121 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/briefing.py:delete_task_tag:find:for task in tasks:`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### delete_task_tag mutates tasks even when it fails with "tag is not used"

`delete_task_tag` in `src/atomzero/briefing.py` is supposed to remove one tag
from every task that uses it and raise `ValueError("tag '<tag>' is not used")`
when the tag is unused. Its loop, however, writes `task["tags"] = kept` and
`task["tag_removed"] = stamp` before it knows whether any task has an integer
id. If every tagged task has a non-integer/missing `id` (for example imported
or hand-edited session data), `updated` stays empty and the function raises
after it has already removed the tag from those tasks. No `tag_delete_undo`
record is written, so the caller cannot restore the change: a failed call has
mutated the session data.

Replace only the selected mutation loop (base lines 437-461, selector needle
`for task in tasks:`) with a two-phase version: collect the planned tag
removals and all existing counters/snapshot/updated bookkeeping first, raise
`ValueError(f"tag '{tag}' is not used")` before writing anything when `updated`
is empty, and only then apply `task["tags"]` and `task["tag_removed"]`.
Preserve `task_id`, status counting, integer-id detection, tag deduplication,
the undo snapshot, the tag audit record and the successful return shape. On a
successful delete, every task that used the tag must still lose it (including
a tagged task whose id is not an integer), and the undo snapshot must still
contain only integer-id tasks. The selected region is only this loop.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
