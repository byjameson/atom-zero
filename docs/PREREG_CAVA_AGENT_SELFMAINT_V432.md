# Pre-registration: Cava Agent self-maintenance gate v432

Frozen 2026-12-24, before the v432 hidden test package is committed and before
any run. v1-v431 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-68 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `7993d5ee`.
- Selector: `--replace-region src/atomzero/briefing.py:load_session:lines:1497:1501`.
- Hidden tests (10 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_briefing_load_session_deep_json_recursion_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### briefing.load_session deep JSON recursion

In `src/atomzero/briefing.py`, `load_session()` only catches `(OSError, json.JSONDecodeError)` around `json.loads`, so a deeply nested session JSON document raises `RecursionError` instead of the documented `ValueError('cannot read session: ...')`. `load_session()` must wrap deeply nested JSON recursion errors as `ValueError` mentioning `cannot read session`; valid/BOM sessions, moderately nested dicts, missing paths, non-dict JSON and ordinary malformed JSON stay unchanged.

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
