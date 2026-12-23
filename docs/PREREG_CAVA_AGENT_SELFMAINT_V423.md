# Pre-registration: Cava Agent self-maintenance gate v423

Frozen 2026-12-23, before the v423 hidden test package is committed and before
any run. v1-v419 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-65 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `b4d70ce5`.
- Selector: `--replace-region src/atomzero/audit.py:summarize_results:lines:77:77`.
- Hidden tests (11 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_audit_summarize_results_error_ok_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### audit.summarize_results error+ok contradiction

In `src/atomzero/audit.py`, `summarize_results()` counts any result with `ok is True` as passed even when the result also has an `error` key, returning contradictory summaries (`errors: 1, passed: 1, failed: 0, ok: True`). Any result carrying an `error` key must not count as passed and must be counted as failed; normal passed/failed/error counts, empty-input behavior and `ok` derivation stay unchanged.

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
