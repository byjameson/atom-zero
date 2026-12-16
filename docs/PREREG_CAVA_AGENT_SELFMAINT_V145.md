# Pre-registration: Cava Agent self-maintenance gate v145

Frozen 2026-12-16, before the v145 hidden test package is committed and
before any run. v1-v144 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/consensus.py:main:find:except (OSError, json.JSONDecodeError) as exc:`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### atomzero-consensus --file prints a traceback for a non-UTF-8 file

`main` in `src/atomzero/consensus.py` reads `--file` with
`read_text(encoding="utf-8-sig")` inside a `try` that converts only `OSError`
and JSON errors into the `input error` message. A file saved in another
encoding (for example UTF-16 on Windows) raises `UnicodeDecodeError`, so the
CLI exits with an internal traceback instead of a clean input error.

Replace the selected `try/except` statement so a decoding failure is reported
as an input error with exit code 2, while a UTF-8 file keeps the existing
behavior (including the `no hits` path for an empty list).

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
