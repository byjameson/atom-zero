# Pre-registration: Cava Agent self-maintenance gate v365

Frozen 2026-12-23, before the v365 hidden test package is committed and before
any run. v1-v363 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-51 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `a38a1326`.
- Selector: `--replace-region src/atomzero/reliability.py:_support_ratio:lines:242:242`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_reliability_support_ratio_huge_int_overflow_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### reliability._support_ratio huge-int count OverflowError

_support_ratio converts huge non-negative int counts to float via 0.5*weak and raises OverflowError, crashing summarize/CLI on a valid ledger.

Compute ratio with exact integer numerator/denominator (2*supported + weak) / (2*claims) so every JSON-valid non-negative integer count works without OverflowError, preserving ratio formula and status thresholds.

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
