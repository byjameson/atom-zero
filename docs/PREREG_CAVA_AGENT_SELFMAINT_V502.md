# Pre-registration: Cava Agent self-maintenance gate v502

Frozen 2026-12-24, before the v502 hidden test package is committed and before
any run. v1-v499 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-85 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `69da7eca`.
- Selector: `--replace-region src/atomzero/plan_audit.py:load_session_plan_runs:lines:155:157`.
- Hidden tests (12 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_plan_audit_load_session_plan_runs_deep_json_recursion_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### plan_audit.load_session_plan_runs deep JSON RecursionError

json.loads() on deeply nested valid JSON raises RecursionError; load_session_plan_runs() does not catch it and main() only catches (OSError, ValueError), so malformed session memory crashes with a traceback instead of clean ValueError / CLI exit 2. Deeply nested JSON must raise ValueError from load_session_plan_runs; main(['--session', path, '--json']) must return 2 with an atomzero-plan error and no traceback. Valid and ordinary malformed JSON keep existing behavior.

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
