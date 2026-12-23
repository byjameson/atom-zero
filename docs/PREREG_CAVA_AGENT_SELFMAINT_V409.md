# Pre-registration: Cava Agent self-maintenance gate v409

Frozen 2026-12-23, before the v409 hidden test package is committed and before
any run. v1-v407 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-62 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `f5163c74`.
- Selector: `--replace-region src/atomzero/copy_tool.py:main:lines:491:491`.
- Hidden tests (10 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_copy_tool_main_text_file_unicode_error_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### copy_tool.main invalid UTF-8 --text-file

In `src/atomzero/copy_tool.py`, `main()` reads `--text-file` inside `except OSError`. A persisted file with invalid UTF-8 bytes raises UnicodeDecodeError as a traceback instead of the existing input-file error message and exit code 2. Invalid UTF-8 in `--text-file` must print `error: could not read input file: ...` and return 2 like OSError; valid files/text, missing files and copy parsing stay unchanged.

## Decision bands
| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

## Endpoint addendum (frozen 2026-12-22, before run)

Colab GPU quota returned a usage-limit block and Kaggle batch GPU sessions were
not schedulable (plus Kaggle AUP excludes hosted LLM endpoints), so gates use a
rented Lium RTX 4090 pod with the identical `kaggle/cava_14b_server.py`
Qwen2.5-Coder-14B-Instruct 4-bit nf4 server. Transport: local SSH port-forward
to the same pod server (`http://127.0.0.1:18001/generate` -> pod
`127.0.0.1:8000`); model/prompt/MAX_NEW/timeout/bands unchanged.
