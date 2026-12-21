# Pre-registration: Cava Agent self-maintenance gate v256

Frozen 2026-12-21, before the v256 hidden test package is committed and
before any run. v1-v255 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `34302722` (product HEAD before this package).
- Selector: `--replace-region src/atomzero/chat_human.py:ChatHuman.import_memory:lines:259:267`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_chat_human_import_entry_validation_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### ChatHuman.import_memory silently drops non-object entries

`import_memory` filters non-dict rows out instead of rejecting malformed
imports, overwriting existing memory on corrupt payloads.

`ChatHuman.import_memory` must reject non-object entries inside `facts`,
`episodes` or `tasks` with ValueError before replacing `self.data` or writing
the memory file, while preserving valid imports, list/size validation, and
existing memory on failure.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
