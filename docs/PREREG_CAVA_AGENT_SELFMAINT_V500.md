# Pre-registration: Cava Agent self-maintenance gate v500

Frozen 2026-12-24, before the v500 hidden test package is committed and before
any run. v1-v499 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-85 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `69da7eca`.
- Selector: `--replace-region src/atomzero/curiosity.py:propose_from_gaps:lines:36:39`.
- Hidden tests (12 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_curiosity_propose_from_gaps_nonfinite_count_overflow_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### curiosity.propose_from_gaps nonfinite count OverflowError

gap_count() catches only (TypeError, ValueError) around int(gap.get('count', 1)); float('inf'), float('-inf') and Decimal('Infinity') raise OverflowError out of propose_from_gaps instead of using the fallback count of 1. Nonfinite gap counts must be treated as count 1: visible with min_count=1 and excluded with min_count=2, with no OverflowError. Finite counts and existing TypeError/ValueError fallback unchanged.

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
