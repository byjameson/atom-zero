# Pre-registration: Cava Agent self-maintenance gate v139

Frozen 2026-12-16, before the v139 hidden test package is committed and
before any run. v1-v138 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/briefing.py:rename_task_tag:find:task["tags"] = replaced`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### rename_task_tag changes tasks and then reports that the tag is not used

`rename_task_tag` in `src/atomzero/briefing.py` renames the tag on every task
that uses it, and only afterwards converts the task id to count the update.
A task whose `id` is missing or not an integer is renamed anyway but skipped
in the count, so when no task has a valid id the function raises
`ValueError: tag 'work' is not used` even though it just renamed the tag:
the session data is left mutated after a reported failure.

Replace the selected `task["tags"] = replaced` statement so a task without an
integer id is skipped before it is modified. Valid tasks must keep the same
rename result and the returned `task_ids` must stay unchanged.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
