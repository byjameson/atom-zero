# Pre-registration: Cava Agent self-maintenance gate v125

Frozen 2026-12-16, before the v125 hidden test package is committed and
before any run. v1-v124 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/version_diff.py:audit_document_diff:find:"changed": len(diff["changed"]),`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### audit_document_diff overwrites the changed block count

`audit_document_diff` in `src/atomzero/version_diff.py` returns a summary
dict that assigns the key `changed` twice: once as
`"changed": len(diff["changed"])` and again as `"changed": changed`, where
`changed` is a boolean. The second assignment wins, so the documented
integer block count disappears; callers that read `summary["changed"]` as a
count (or compare it to an int) receive `True`/`False` instead. For two
changed blocks the report says `changed: True` and there is no way to read
the count of changed blocks.

Replace the selected `return { ... }` statement so the boolean flag keeps
the `changed` key and the block count is reported under a distinct integer
key (for example `changed_blocks`), with all other summary fields and the
report shape unchanged.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
