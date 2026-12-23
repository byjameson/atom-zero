# Pre-registration: Cava Agent self-maintenance gate v435

Frozen 2026-12-24, before the v435 hidden test package is committed and before
any run. v1-v431 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-68 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `7993d5ee`.
- Selector: `--replace-region src/atomzero/weekly_reports.py:WeeklyReportArchive.verify:lines:332:335`.
- Hidden tests (10 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_weekly_reports_verify_nonfinite_size_overflow_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### weekly_reports.verify non-finite size overflow

In `src/atomzero/weekly_reports.py`, `WeeklyReportArchive.verify()` parses stored `size_bytes` with `int(stored_size)` inside `except (TypeError, ValueError)`; a persisted JSON `1e400`/`-1e400` loads as `float('inf')`/`float('-inf')` and `int()` raises `OverflowError`, escaping `verify()` instead of reporting a size mismatch. Non-finite stored sizes must not raise: `verify()` treats them as invalid metadata and reports a `size_mismatch` failure while preserving actual size/hash, missing-file, hash-mismatch, empty index and valid-entry behavior.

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
