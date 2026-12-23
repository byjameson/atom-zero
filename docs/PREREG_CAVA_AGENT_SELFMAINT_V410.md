# Pre-registration: Cava Agent self-maintenance gate v410

Frozen 2026-12-23, before the v410 hidden test package is committed and before
any run. v1-v407 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-62 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `f5163c74`.
- Selector: `--replace-region src/atomzero/freshness.py:main:lines:296:296`.
- Hidden tests (11 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_freshness_main_oversized_int_json_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### freshness.main oversized-int JSON ValueError

In `src/atomzero/freshness.py`, `main()` parses JSON inside `except (OSError, UnicodeError, json.JSONDecodeError)`. A JSON integer literal over Python's 4300-digit limit makes `json.loads` raise plain ValueError, escaping as a traceback instead of `input error: ...` and return code 2. JSON input whose parse raises plain ValueError (oversized integer literal) must print `input error: ...` and return 2; valid/malformed inputs and report output stay unchanged.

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
