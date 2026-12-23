# Pre-registration: Cava Agent self-maintenance gate v438

Frozen 2026-12-24, before the v438 hidden test package is committed and before
any run. v1-v435 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-69 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `5850a22d`.
- Selector: `--replace-region src/atomzero/improvement.py:_gate_fields:lines:815:817`.
- Hidden tests (13 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_improvement_gate_fields_method_type_validation_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### improvement._gate_fields method type validation

In `src/atomzero/improvement.py`, `_gate_fields()` coerces `gate['method']` with `str(...)`, so truthy non-string values (int, bool, list, dict, float) are accepted and written as `gate_method` strings into decision records even though the ledger contract requires a non-empty string method. `_gate_fields()` must require `method` to be a non-empty string after stripping (raise `ValueError('gate.method is required')` for non-strings/missing/blank) and strip/truncate to 80 chars; valid gate recording and existing gate count/approval validations stay unchanged.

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
