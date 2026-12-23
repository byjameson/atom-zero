# Pre-registration: Cava Agent self-maintenance gate v401

Frozen 2026-12-23, before the v401 hidden test package is committed and before
any run. v1-v399 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-60 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `dbc1a90f`.
- Selector: `--replace-region src/atomzero/weekly_reports.py:WeeklyReportArchive._next_id:lines:89:96`.
- Hidden tests (12 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_weekly_reports_next_id_oversized_stored_id_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### weekly_reports._next_id oversized stored report ids

In `src/atomzero/weekly_reports.py`, `WeeklyReportArchive._next_id()` converts stored `w<N>` ids with `int()` without protection. A persisted index entry whose id is `w` plus more than Python's 4300-digit integer-string limit makes `int()` raise `ValueError`, so `record()` cannot allocate an id for a new report path and crashes. `WeeklyReportArchive._next_id()` must ignore numeric ids whose digits overflow/are unusable just like other non-matching ids, so `record()` allocates the next id from valid `w<N>` entries; valid ids keep the existing 4-digit formatting behavior.

## Decision bands
| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

## Endpoint addendum (frozen 2026-12-22, before run)

Colab GPU quota returned a usage-limit block and Kaggle batch GPU sessions were
not schedulable (plus Kaggle AUP excludes hosted LLM endpoints), so gates use a
rented Lium RTX 4090 pod with the identical `kaggle/cava_14b_server.py`
Qwen2.5-14B-Instruct 4-bit nf4 server. Transport: local SSH port-forward
to the same pod server (`http://127.0.0.1:18001/generate` -> pod
`127.0.0.1:8000`); model/prompt/MAX_NEW/timeout/bands unchanged.
