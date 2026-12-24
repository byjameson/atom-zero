# Pre-registration: Cava Agent self-maintenance gate v511

Frozen 2026-12-24, before the v511 hidden test package is committed and before
any run. v1-v507 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-87 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `69024a16`.
- Selector: `--replace-region src/atomzero/priority.py:_age_days:lines:56:68`.
- Hidden tests (12 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_priority_age_days_extreme_timezone_overflow_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### priority._age_days extreme timezone OverflowError

In `src/atomzero/priority.py`, `_age_days()` calls `astimezone(timezone.utc)` inside a try that catches only ValueError; boundary aware dates such as 0001-01-01T00:00:00+23:59 raise OverflowError instead of returning 0.0. Boundary offsets that overflow UTC conversion must return 0.0; normal dates, naive UTC dates, future dates, invalid strings and valid extreme dates keep their existing age calculations.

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
