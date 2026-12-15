# Pre-registration: Cava Agent self-maintenance gate v65

Frozen 2026-12-15, before the v65 hidden test package is committed and before any
run. v1-v64 tasks are not reused. This is a **single-region error-path** gate on
`src/atomzero/research_queue.py` `ResearchQueue.run_approved`: the fetcher-error
handler marks the item `error` and calls the second `self._save()`; if saving
raises, the error status stays in memory while the file on disk still has the
`running` state from the selection save.

Drafting column note: no model draft was used for this package; the hidden test
was human-authored after the `find_nth` selector extension
(commit `74d3a62c`) made the second save site targetable.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048`, strict region
  semantics, bounded repair round, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `find_nth:2:self._save()` (second shortest matching statement in
  `run_approved`; verified to resolve to the fetcher-error save).
- Preserve pre-check: `self.items`, `item`, `results`, `_save` in the old
  method.
- Hidden tests copied into `tests/test_cava_v65_t1.py` before the run; they
  let the selection save succeed, make the fetcher raise, inject a `_save`
  failure on the second call, then compare in-memory state with reloaded disk
  state and check the success/error path.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120` in the
  session.
- One plan call, one region edit, up to two repair rounds.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### ResearchQueue.run_approved fetcher-error save rolls back on save failure

Repair the error-path `self._save()` call in `ResearchQueue.run_approved`.

Current defect: when the fetcher raises, the handler mutates the item to
`status="error"` and calls `self._save()`; if saving raises, the error status
stays in memory while disk still shows `running`.

Required behavior:

- On save failure, reload from disk (`self._reload()`) and re-raise;
  `queue.items` equals the reloaded disk state (`status == "running"`,
  `error == ""`).
- Success path records `status == "error"` and returns the item.
- Replace only the error-path `self._save()` call in `run_approved`.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
