# Pre-registration: Cava Agent self-maintenance gate v451

Frozen 2026-12-24, before the v451 hidden test package is committed and before
any run. v1-v447 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-72 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `72466c59`.
- Selector: `--replace-region src/atomzero/self_code_diff.py:_load:lines:151:156`.
- Hidden tests (10 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_self_code_diff_load_deep_json_recursion_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### self_code_diff._load deep JSON recursion

In `src/atomzero/self_code_diff.py`, `_load()` catches only `(OSError, json.JSONDecodeError)` around `json.loads`; deeply nested JSON raises `RecursionError`, escaping `_load()`/`main()` instead of `ValueError('could not read ...')` / exit code 2, and invalid UTF-8 / JSON oversized-int ValueError bypass the wrapper. Deep JSON recursion, invalid UTF-8 and JSON int-limit ValueError must raise `ValueError('could not read ...')` so CLI exits 2; malformed JSON, shallow array-root rejection, valid reports, stdin loading and compare exit codes stay unchanged.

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
