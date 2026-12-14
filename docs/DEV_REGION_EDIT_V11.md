# Dev diagnostic: region edit on the v11 task

Status 2026-12-15. This is **not** a gate result and does not change the v11
score (0/1). The consumed v11 task was reused only to exercise the new
`--replace-region` path with a real 7B endpoint.

## Run

- Base worktree: `6ac4e068` (v11 pre-registration).
- Target: `src/atomzero/conversation_memory.py:ConversationMemory.context:last_return`.
- Model: Qwen2.5-Coder-7B-Instruct 4-bit, fresh pinggy tunnel, temperature 0.
- Preflight: `/health` and a short `/generate` returned `OK`.

## Result

`passed=False`.

- Baseline: 2 failed, 2 passed (the original max-chars bug).
- The model returned a **complete `def context(...)` function**, not a
  statement block for the selected region.
- The region guard rejected it with
  `region block must contain statements, not a full function/class`; the
  repair did not produce a valid region block.
- Trace: `data/cava_selfmaint_v11/dev/region_edit_dev.json`.

## Interpretation

The region selector and guard work mechanically, but the 7B model ignored the
"return only replacement statements" instruction and emitted a full method.
The next change should make the region prompt stricter (and/or show the exact
selected statement plus a negative example), or let a full-method reply be
routed to the full-method path explicitly. No capability claim follows.
