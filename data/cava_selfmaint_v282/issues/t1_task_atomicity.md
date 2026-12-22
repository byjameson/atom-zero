# agent_runtime.AgentSession._preview_prune_reports truncates destructive prune previews

In `src/atomzero/agent_runtime.py`, `_preview_prune_reports` builds its preview from `archive.list(limit=100)`, which clamps to 100 entries, while `WeeklyReportArchive.prune()` removes every missing entry (archive capacity up to 500); a 105/120-entry archive previews `matches: 100` but apply removes 105/120, and mixed existing/missing entries can also mismatch.

`AgentSession._preview_prune_reports` must scan all loaded archive reports with the same missing-file predicate as `prune()`, report the full matches count and full missing-entry preview list (marking `exists: False`), and keep counts matching the subsequent apply even above 100 missing entries or with existing entries mixed in, while preserving small-missing-set preview/apply, the no-missing-entries reply, non-mutation before confirmation, and malformed-archive error replies.
