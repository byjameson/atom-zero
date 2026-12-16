# Pre-registration: Cava Agent self-maintenance gate v99

Frozen 2026-12-16, before the v99 hidden test package is committed and before
any run. v1-v98 tasks are not reused. This is a **single-region human-output**
gate on `src/atomzero/version_diff.py` `_render`.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate notes.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client
  (server memory cap applies), strict region semantics, bounded repair rounds,
  600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/version_diff.py:_render:find:Document diff:`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120` in the
  session.
- One plan call, one region edit, bounded repair round(s) per agent budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### version_diff.py `_render` prints the changed-block count

`_render` in `src/atomzero/version_diff.py` formats its human summary with
`~{summary['changed']}`. `audit_document_diff` stores the boolean "any change"
flag under `summary['changed']`, so the line prints `~True` or `~False`
instead of the number of changed blocks. The JSON summary and the changes
lists are already correct.

Required behavior:

- In `_render`, replace only the `lines = [...]` assignment so the `~` field
  uses `len(report["changes"]["changed"])`.
- Keep the header, similarity, added/removed/unchanged counts, labels and JSON
  output unchanged.
- Replace only the `lines = [` assignment statement in `_render`.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
