# Pre-registration: Cava Agent self-maintenance gate v229

Frozen 2026-12-21, before the v229 hidden test package is committed and
before any run. v1-v228 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `74c63d23` (the prereg commit that adds this
  package).
- Selector: `--replace-region
  src/atomzero/priority.py:score_task:lines:108:110` (now/UTC naive check
  statements).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_priority_due_bucket_timezone_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### priority.score_task compares due dates in non-UTC local timezone

`score_task` does not convert aware non-UTC `now` to UTC before `_due_bonus`
compares calendar dates, so the same instant gets timezone-dependent
due/overdue scores and reasons.

`score_task` must normalize any aware `now` to UTC before due-date comparisons
so the same instant produces identical score/reasons regardless of timezone
offset, while preserving naive-as-UTC behavior, UTC scoring, priority/state/
age rules, and `rank_tasks` determinism.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
