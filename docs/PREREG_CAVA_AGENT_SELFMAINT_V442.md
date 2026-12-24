# Pre-registration: Cava Agent self-maintenance gate v442

Frozen 2026-12-24, before the v442 hidden test package is committed and before
any run. v1-v439 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-70 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `617d09df`.
- Selector: `--replace-region src/atomzero/escalation.py:_read_json:lines:536:539`.
- Hidden tests (14 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_escalation_read_json_deep_json_recursion_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### escalation._read_json deep JSON recursion

In `src/atomzero/escalation.py`, `_read_json()` catches only `json.JSONDecodeError`; a valid but deeply nested JSON document raises `RecursionError`, escaping `_read_json()` and `main()` (which catches only OSError/ValueError) instead of returning exit code 2. Deeply nested JSON from files or stdin must raise `ValueError('invalid JSON ...')` so CLI returns 2; ordinary malformed JSON, empty input, BOM, valid JSON, stdin-once rule and valid CLI decisions stay unchanged.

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
