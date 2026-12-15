# Pre-registration: Cava Agent self-maintenance gate v62

Frozen 2026-12-15, before the v62 hidden test package is committed and before any
run. v1-v57 tasks are not reused. This is a **single-region error-path** gate on
`src/atomzero/weekly_reports.py` `WeeklyReportArchive.prune`: when `_save()` raises, the state change would stay in
memory while the file on disk is unchanged.

Drafting column note: `gate_author --refine` hit a model read timeout (retried once; same shape as v55 prune). The hidden test for this gate was human-authored and base-fail/reference-pass checked before the pre-registration commit.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048`, strict region
  semantics, bounded repair round, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Preserve pre-check: `self.reports, kept, _save` in the old method.
- Hidden tests copied into `tests/test_cava_v62_t1.py` before the run; they
  inject a `_save` failure, compare item state before/after, reload from disk
  and check the success path.
- Model: Qwen2.5-Coder-14B-Instruct over the VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120` in the
  session.
- One plan call, one region edit, up to two repair rounds.
- The run is launched through `research/unattended_loop.py` in a bounded
  multi-gate session.

## Task

### WeeklyReportArchive.prune rolls back on save failure

Repair `WeeklyReportArchive.prune` in `src/atomzero/weekly_reports.py`.

Current defect: `prune` replaces `self.reports` with the kept entries and calls `self._save()`; if saving raises, the removed entries are lost from memory while disk still has them.

Required behavior:

- On save failure, reload from disk and re-raise; `archive.reports` equals its pre-call value.
- Success path returns the removed count and persists the kept entries.
- Replace only the `self._save()` call in `prune`.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
