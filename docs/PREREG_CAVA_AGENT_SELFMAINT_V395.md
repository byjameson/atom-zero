# Pre-registration: Cava Agent self-maintenance gate v395

Frozen 2026-12-23, before the v395 hidden test package is committed and before
any run. v1-v391 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-58 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `80600378`.
- Selector: `--replace-region src/atomzero/audit.py:run_audit:lines:105:105`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_audit_run_audit_overflow_error_escape_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### audit.run_audit OverflowError escapes per-spec error handling

In `src/atomzero/audit.py`, the except tuple is `(OSError, ValueError, TypeError, KeyError)`. An `OverflowError` raised while loading or auditing a spec escapes and aborts the whole audit; a mixed good/bad list produces no results at all.

Add `OverflowError` to the per-spec except tuple.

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
