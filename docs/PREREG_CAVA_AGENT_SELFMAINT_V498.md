# Pre-registration: Cava Agent self-maintenance gate v498

Frozen 2026-12-24, before the v498 hidden test package is committed and before
any run. v1-v495 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-84 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `eeda0ca6`.
- Selector: `--replace-region src/atomzero/improvement.py:_payload_from_args:lines:1019:1021`.
- Hidden tests (12 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_improvement_payload_from_args_deep_json_stdin_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### improvement._payload_from_args deep JSON stdin

In `src/atomzero/improvement.py`, `_payload_from_args()` calls `json.loads(raw)` for bare stdin JSON without guarding deep nesting; RecursionError escapes and `main([])` crashes with a traceback instead of returning the documented error code. Deeply nested JSON on stdin (bare payload and JSON-typed flags) must convert RecursionError into a ValueError naming the stdin source so `main([])` returns 2 without traceback; malformed JSON messages, non-object payloads, valid stdin JSON and file inputs stay unchanged.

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
