# Pre-registration: Cava Agent self-maintenance gate v115

Frozen 2026-12-16, before the v115 hidden test package is committed and
before any run. v1-v114 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/evaluation.py:verify_archive:find:forbidden = sorted(set(entry) & FORBIDDEN_ARCHIVE_KEYS)`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### verify_archive rejects forbidden content keys only at the top level

`verify_archive` in `src/atomzero/evaluation.py` is the validator used before
gate archive entries are written with `write_archive`; it is supposed to keep
the archive content-free. It computes
`forbidden = sorted(set(entry) & FORBIDDEN_ARCHIVE_KEYS)` on the entry mapping
only, so forbidden content-bearing keys such as `output`, `content`, `text`,
`query` or `answer` are rejected when they appear at the top level but not when
they appear inside nested mappings or lists. An entry whose check object
contains `checks[0]["output"] = "private output"` or
`checks[0]["meta"] = {"content": "secret content"}` passes validation with
`{"ok": True, "errors": []}`, and `write_archive` will accept and serialize it.

Replace the selected assignment statement (base line 218, selector needle
`forbidden = sorted(set(entry) & FORBIDDEN_ARCHIVE_KEYS)`) with a recursive
check over the whole `entry` mapping and any nested mappings/lists, collecting
the paths of every key whose name is in `FORBIDDEN_ARCHIVE_KEYS` into the
existing sorted `forbidden` list. Keep the existing error message and all other
checks unchanged (`entries` list/type validation, `version`, `gate_id`,
`checks`, entry count and error report shape). A valid entry produced by
`archive_report` must still verify as ok, a top-level forbidden key must still
be rejected, and nested forbidden keys such as `checks[0].output` or
`checks[0].meta.content` must also make `ok` false.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
