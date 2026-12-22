# Pre-registration: Cava Agent self-maintenance gate v282

Frozen 2026-12-22, before the v282 hidden test package is committed and before
any run. v1-v279 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-24 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `46d3d91c`.
- Selector: `--replace-region src/atomzero/agent_runtime.py:AgentSession._preview_prune_reports:lines:1030:1031`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_agent_runtime_preview_prune_reports_cap_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct on Colab T4 via Cloudflare quick tunnel,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### agent_runtime.AgentSession._preview_prune_reports truncates destructive prune previews

`_preview_prune_reports` builds its preview from `archive.list(limit=100)`, which clamps to 100 entries, while `WeeklyReportArchive.prune()` removes every missing entry (archive capacity up to 500); a 105/120-entry archive previews `matches: 100` but apply removes 105/120, and mixed existing/missing entries can also mismatch.

`AgentSession._preview_prune_reports` must scan all loaded archive reports with the same missing-file predicate as `prune()`, report the full matches count and full missing-entry preview list (marking `exists: False`), and keep counts matching the subsequent apply even above 100 missing entries or with existing entries mixed in, while preserving small-missing-set preview/apply, the no-missing-entries reply, non-mutation before confirmation, and malformed-archive error replies.

## Decision bands
| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
