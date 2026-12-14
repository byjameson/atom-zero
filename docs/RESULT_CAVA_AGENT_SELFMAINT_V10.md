# RESULT: Cava Agent self-maintenance gate v10 - 1/1

Status 2026-12-15: the pre-registered v10 real-issue gate observed **1/1**.
The hidden tests failed 2/2 on the base and passed 2/2 with the reference fix;
the existing memory tests passed 23/23. The agent repaired
`ConversationMemory._active_by_key` and added `rowid DESC`. This is a single
real fix, not a capability, benchmark or ASI/RSI claim.

## Protocol

- Base commit: `e5968f98`; one detached worktree under `tmp/cava_gate_v10/`.
- Agent: `research/cava_function_agent.py` with method-focused prompts,
  `--require-new` and the new AST/shape completeness guard.
- Model: Qwen2.5-Coder-7B-Instruct, 4-bit NF4, Kaggle T4 x2, temperature 0,
  fresh pinggy tunnel.
- Preflight: `/health` and a short `/generate` returned `OK`.
- Reference proof: hidden tests **2 failed** on the base; **2 passed** after
  `reference_patch.py`; `tests/test_conversation_memory.py` **23 passed**.
- Wall time: **78.8 s**. Model calls: 4. One run only.

## Result

| task | result | calls | time | notes |
|---|---|---:|---:|---|
| V10-T1 active-by-key tie order | **pass** | 4 | 69.1 s | third edit added `rowid DESC`; 2/2 tests |

Diff:

```diff
-            " AND valid_to IS NULL ORDER BY valid_from DESC LIMIT 1",
+            " AND valid_to IS NULL ORDER BY valid_from DESC, rowid DESC LIMIT 1",
```

The first edit had no fenced block; the second returned the unchanged body;
the third edit passed. The `--require-new` guard would have rejected a body
without the new clause, and the shape guard would have rejected a truncated
method; this short method did not trigger either failure.

## Real-issue tally

Across the non-reused real-fix gates:

| gate | task | result |
|---|---|---|
| v8 | scoreboard `_validate` | fail |
| v8 | memory `records` order | pass |
| v9 | memory `search` fallback | fail |
| v9 | memory `clusters` order | pass |
| v10 | memory `_active_by_key` order | **pass** |

**3/5** real fixes passed. The failures are both long multi-branch methods;
the passes are short, localized methods. The v7 6/6 additive result still does
not transfer to the long-method case. No adjusted or capability claim is made.

## Decision

- Record 1/1 as the v10 result; no capability/ASI claim.
- Do not reuse this task for a later claim after changing the agent.
- Next (v11, new prereg): test the shape guard on a **long** real method with
  a deliberate truncation risk, or split long methods into smaller targeted
  edits. Keep the fresh-tunnel preflight, `--require-new` and shape guard.
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v10/results/summary.json`
- `data/cava_selfmaint_v10/results/t1/result.json`, `trace.json`,
  `diff.patch`, `status.txt`
- Hidden test: `data/cava_selfmaint_v10/hidden/test_t1.py`
- Reference: `data/cava_selfmaint_v10/reference_patch.py`
- Reference validation: `data/cava_selfmaint_v10/REFERENCE_VALIDATION.md`
- Runner: `data/cava_selfmaint_v10/run_gate.py`
