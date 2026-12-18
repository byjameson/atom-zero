# Pre-registration: Cava Agent self-maintenance gate v158

Frozen 2026-12-18, before the v158 hidden test package is committed and
before any run. v1-v157 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/teacher_provider.py:TeacherProvider.ask:find:content = str(content or "").strip()`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### The teacher provider stringifies whatever content it gets

`TeacherProvider.ask` in `src/atomzero/teacher_provider.py` turns the message
content into text with `str(content or "").strip()`. An OpenAI-compatible
server may return the content as a list of parts (the standard shape) or as a
malformed value: a list becomes the literal repr
`"[{'type': 'text', 'text': 'hi'}]"` and an integer becomes `"123"`, both
returned as a successful teacher answer that is stored downstream as an
unverified note.

Replace the selected `content = str(content or "").strip()` statement so a
list of text parts is joined into its text and any other non-string content
raises `TeacherProviderError`. Plain string content must be unchanged.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
