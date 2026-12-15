# Pre-registration: Cava Agent self-maintenance gate v66

Frozen 2026-12-15, before the v66 hidden test package is committed and before any
run. v1-v65 tasks are not reused. This is a **single-region error-path** gate on
`src/atomzero/research_queue.py` `ResearchQueue.run_approved`: after a
successful fetch the done path marks the item `done` and calls the final
`self._save()`; if saving raises, the done status/sources stay in memory while
the file on disk still has the `running` state from the selection save.

Drafting column note: no model draft was used for this package; the hidden test
was human-authored after the `find_last` selector extension
(commit `74d3a62c`) made the final save site targetable.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048`, strict region
  semantics, bounded repair round, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `find_last:self._save()` (last shortest matching statement in
  `run_approved`; verified to resolve to the final done-path save).
- Preserve pre-check: `self.items`, `item`, `results`, `_save` in the old
  method.
- Hidden tests copied into `tests/test_cava_v66_t1.py` before the run; they
  let the selection save succeed, use an empty fetcher, inject a `_save`
  failure on the second call, then compare in-memory state with reloaded disk
  state and check the success path.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120` in the
  session.
- One plan call, one region edit, up to two repair rounds.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### ResearchQueue.run_approved done save rolls back on save failure

Repair the final `self._save()` call in `ResearchQueue.run_approved`.

Current defect: after a successful fetch, the done path mutates the item to
`status="done"` and calls `self._save()`; if saving raises, the done state
stays in memory while disk still shows `running`.

Required behavior:

- On save failure, reload from disk (`self._reload()`) and re-raise;
  `queue.items` equals the reloaded disk state (`status == "running"`,
  `error == ""`).
- Success path persists `status == "done"` and returns the item.
- Replace only the final `self._save()` call in `run_approved`.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
