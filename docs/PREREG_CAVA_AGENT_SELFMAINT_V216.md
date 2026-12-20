# Pre-registration: Cava Agent self-maintenance gate v216

Frozen 2026-12-20, before the v216 hidden test package is committed and
before any run. v1-v215 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `3310897d` (the prereg commit that adds this
  package).
- Selector: `--replace-region
  src/atomzero/teacher_notes.py:add_teacher_note:lines:27:29` (the
  `teacher/model/topic` `str(... or ...)` coercion statements).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_teacher_notes_metadata_type_validation_t1.py` before
  the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### add_teacher_note silently coerces non-string metadata

`add_teacher_note` uses `str(... or ...)` for `teacher`, `model`, `topic`, and
`source_url`, silently coercing non-string metadata values instead of
rejecting them.

`add_teacher_note` must reject non-string `teacher`, `model`, `topic`, and
`source_url` values with `ValueError` (preserving `None`/empty-string
defaults), while preserving valid string metadata, provenance, answer
type/bytes handling, limits, control-character checks, and URL validation.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
