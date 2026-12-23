# Pre-registration: Cava Agent self-maintenance gate v376

Frozen 2026-12-23, before the v376 hidden test package is committed and before
any run. v1-v375 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-54 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `27543f01`.
- Selector: `--replace-region src/atomzero/weekly_reports.py:WeeklyReportArchive.compare:lines:509:513`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_weekly_reports_compare_nonfinite_metric_overflow_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### weekly_reports.WeeklyReportArchive.compare non-finite metric overflow

int(entry.get(key, 0) or 0) raises OverflowError for persisted float('inf')/float('-inf') metrics because the except tuple omits OverflowError.

Add `OverflowError` to the `number()` helper's conversion `except` tuple.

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
