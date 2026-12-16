# Pre-registration: Cava Agent self-maintenance gate v143

Frozen 2026-12-16, before the v143 hidden test package is committed and
before any run. v1-v142 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/feedback.py:FeedbackStore._load:find:except (OSError, json.JSONDecodeError) as exc:`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### FeedbackStore crashes with UnicodeDecodeError on a non-UTF-8 file

`FeedbackStore._load` in `src/atomzero/feedback.py` reads the queue file with
`read_text(encoding="utf-8-sig")` and converts only `OSError` and JSON errors
into `FeedbackError`. A queue file saved in another encoding (for example
UTF-16 on Windows) raises `UnicodeDecodeError`, so constructing the store (and
the chat feedback endpoint) fails with an internal traceback instead of the
module's own error.

Replace the selected `try/except` statement so a decoding failure is reported
as `FeedbackError` with the same message, while a valid UTF-8 file keeps
loading unchanged.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
