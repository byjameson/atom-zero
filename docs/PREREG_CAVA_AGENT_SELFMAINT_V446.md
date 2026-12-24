# Pre-registration: Cava Agent self-maintenance gate v446

Frozen 2026-12-24, before the v446 hidden test package is committed and before
any run. v1-v443 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-71 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `adfd662a`.
- Selector: `--replace-region src/atomzero/reliability.py:load_jsonl:lines:357:360`.
- Hidden tests (12 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_reliability_load_jsonl_deep_json_recursion_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### reliability.load_jsonl deep JSON recursion

In `src/atomzero/reliability.py`, `load_jsonl()` catches `(json.JSONDecodeError, ValueError)` around `json.loads`; deeply nested JSON raises RecursionError, escaping load_jsonl/main() instead of ValueError('... invalid JSON ...') / exit code 2. Deeply nested JSON lines must raise ValueError mentioning invalid JSON and the line number (CLI exits 2); malformed JSON, duplicate keys, BOM/valid lines, missing files and non-object entries stay unchanged.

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
