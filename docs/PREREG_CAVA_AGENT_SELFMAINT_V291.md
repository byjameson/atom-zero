# Pre-registration: Cava Agent self-maintenance gate v291

Frozen 2026-12-22, before the v291 hidden test package is committed and before
any run. v1-v288 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-27 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `bbaa6a17`.
- Selector: `--replace-region src/atomzero/feedback.py:FeedbackStore.stats:lines:135:135`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_feedback_stats_status_total_collision_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct on Colab T4 via Cloudflare quick tunnel,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### feedback.FeedbackStore.stats overwrites total with status named total

`FeedbackStore.stats` returns `{"total": len(items), **counts}`, so a persisted item with status literally `"total"` overwrites the reserved aggregate `total` with that status's count, corrupting total accounting.

`FeedbackStore.stats` must place the reserved `"total": len(items)` after status counts (e.g. `{**counts, "total": len(items)}`), preserving all other status counts, empty stores and reload behavior.

## Decision bands
| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
