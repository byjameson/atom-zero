# Dev diagnostic: verifier-guided search on the v11 task

Status 2026-12-15. This is **not** a gate result and does not change the v11
score (0/1). The consumed v11 task was reused only to exercise the new
`research/verified_search.py` branch with a real 7B endpoint.

## Run

- Base worktree: `6ac4e068` (v11 pre-registration), `tmp/cava_dev_search_v11/`.
- Task: V11-T1 `ConversationMemory.context` max-chars cap.
- Model: Qwen2.5-Coder-7B-Instruct 4-bit, fresh pinggy tunnel, 4 attempts with
  temperatures `[0.0, 0.4, 0.7, 0.4]`, max 700 new tokens.
- `search_patches` callbacks: `apply_edit(..., "add_method", ...)` with the
  shape/contract guards; verifier runs `tests/test_cava_v11_t1.py`.

## Findings before the run

1. `shape_problems` counted `return` statements inside nested helper functions
   (`block`) and rejected valid candidates as `return paths decreased (3 -> 2)`.
   Fixed by counting only the method's own returns
   (`_own_return_count`); test added.
2. `prompt_for` did not include the target function signature, so candidates
   changed `self`/parameters or omitted the signature check. Added an AST
   signature line (`Required signature: def context(...)`).

## Final result

`passed=False`, `selected=3` (last applied candidate), `strategy=conservative`.

- Attempt 0: applied; verifier failed (body replaced with a wrong
  `self.get_context(...)` implementation).
- Attempt 1: rejected by shape guard (`return paths decreased (2 -> 1)`).
- Attempt 2: rejected by shape guard (`final return/raise removed`).
- Attempt 3: applied; verifier failed (same wrong implementation).

Artifact: `data/cava_selfmaint_v11/dev/verified_search_dev.json`.

## Interpretation

The search loop, signature prompt and shape guard work mechanically, but the
7B model did not produce a correct long-method candidate in four tries. The
branch needs a stronger teacher or region-level candidates, not just more
samples. No capability claim follows.
