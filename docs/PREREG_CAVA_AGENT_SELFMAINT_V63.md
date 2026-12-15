# Pre-registration: Cava Agent self-maintenance gate v63

Frozen 2026-12-15, before the v63 hidden test package is committed and before any
run. v1-v57 tasks are not reused. This is a **single-region error-path** gate on
`src/atomzero/weekly_reports.py` `WeeklyReportArchive.repair`: when `_save()` raises, the state change would stay in
memory while the file on disk is unchanged.

Drafting column note: `gate_author --refine` reached `base-fail` on **round 0** (model draft accepted without repair); hidden test was human-expanded with deep-copy before state and success/reload verification.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048`, strict region
  semantics, bounded repair round, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Preserve pre-check: `self.reports, counts, _save` in the old method.
- Hidden tests copied into `tests/test_cava_v63_t1.py` before the run; they
  inject a `_save` failure, compare item state before/after, reload from disk
  and check the success path.
- Model: Qwen2.5-Coder-14B-Instruct over the VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120` in the
  session.
- One plan call, one region edit, up to two repair rounds.
- The run is launched through `research/unattended_loop.py` in a bounded
  multi-gate session.

## Task

### WeeklyReportArchive.repair rolls back on save failure

Repair `WeeklyReportArchive.repair` in `src/atomzero/weekly_reports.py`.

Current defect: `repair` mutates entry metadata in `self.reports` and calls `self._save()` when files changed; if saving raises, the mutated metadata stays in memory while disk is unchanged.

Required behavior:

- On save failure, reload from disk and re-raise; `archive.reports` equals its pre-call value.
- Success path returns the summary/entries and persists repaired metadata (`verify` reports ok after reload).
- Replace only the `self._save()` call in `repair`.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
