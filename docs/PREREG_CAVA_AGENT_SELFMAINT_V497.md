# Pre-registration: Cava Agent self-maintenance gate v497

Frozen 2026-12-24, before the v497 hidden test package is committed and before
any run. v1-v495 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-84 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `eeda0ca6`.
- Selector: `--replace-region src/atomzero/briefing.py:render_weekly_markdown:lines:1721:1721`.
- Hidden tests (12 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_briefing_render_weekly_markdown_task_counts_mapping_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### briefing.render_weekly_markdown task_counts mapping

In `src/atomzero/briefing.py`, `render_weekly_markdown()` reads `review.get('task_counts', {})` and calls `.get` on it; when `task_counts` is present but not a mapping (None, list, int, str, bool), rendering raises AttributeError. A non-mapping `task_counts` value (None, list, int, str, bool) must be treated as an empty mapping so rendering succeeds without task-count lines; valid dicts (including non-int counts) and missing/None review handling stay unchanged.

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
