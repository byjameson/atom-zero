# Pre-registration: Cava Agent self-maintenance gate v453

Frozen 2026-12-24, before the v453 hidden test package is committed and before
any run. v1-v451 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-73 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `e35e92f3`.
- Selector: `--replace-region src/atomzero/adapter_candidates.py:_number:lines:347:352`.
- Hidden tests (12 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_adapter_candidates_number_huge_metric_overflow_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### adapter_candidates._number huge metric overflow

In `src/atomzero/adapter_candidates.py`, `_number()` passes any `(int, float)` to `float(value)` without guarding OverflowError; a huge integer metric (e.g. `10**400`) raises raw `OverflowError` that escapes `evaluate_candidate()` instead of the documented `ValueError` and `status='invalid'` block. Huge positive/negative integer metrics must raise the documented `ValueError` ('must be finite and non-negative') so `evaluate_candidate()` returns the invalid result with an `invalid_comparison` reason; normal numbers, non-finite/negative/bool/type rejections and valid comparisons stay unchanged.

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
