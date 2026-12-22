# Pre-registration: Cava Agent self-maintenance gate v296

Frozen 2026-12-22, before the v296 hidden test package is committed and before
any run. v1-v294 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-29 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `16691f8b`.
- Selector: `--replace-region src/atomzero/version_diff.py:main:lines:141:146`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_version_diff_non_utf8_input_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct on Colab T4 via Cloudflare quick tunnel,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### version_diff.main leaks UnicodeDecodeError for non-UTF-8 input files

`version_diff.main` catches only `OSError` around `_read(args.old)`/`_read(args.new)`; files containing invalid UTF-8 bytes or UTF-16 raise `UnicodeDecodeError` out of the CLI with a traceback instead of printing `input error: ...` and returning 2.

`version_diff.main` must widen the input-read handler to `except (OSError, UnicodeDecodeError)`, printing `input error: {exc}` to stderr and returning 2, while preserving missing-file handling and valid UTF-8/BOM text/JSON output.

## Decision bands
| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
