# Pre-registration: Cava Agent self-maintenance gate v479

Frozen 2026-12-24, before the v479 hidden test package is committed and before
any run. v1-v475 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-79 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `d6c853f5`.
- Selector: `--replace-region src/atomzero/briefing.py:_weekly_report_line:lines:1519:1519`.
- Hidden tests (10 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_briefing_weekly_report_line_task_counts_mapping_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### briefing._weekly_report_line task_counts mapping guard

In `src/atomzero/briefing.py`, `_weekly_report_line()` uses `item.get('task_counts', {})` without guarding a present-but-malformed value; `None`, list, int or str then reaches `counts.get('open', 0)` and raises AttributeError, crashing render_weekly_report_index on corrupt archive metadata. Malformed `task_counts` (None/list/int/str) must be treated as empty and render 0 open without raising; valid dict counts (incl. missing open key), missing task_counts, missing/tag/exists markers and weekly report index rendering stay unchanged.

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
