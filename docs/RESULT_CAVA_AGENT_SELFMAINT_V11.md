# RESULT: Cava Agent self-maintenance gate v11 - 0/1

Status 2026-12-15: the pre-registered v11 real-issue gate observed **0/1**, the
**blocker** band (`docs/PREREG_CAVA_AGENT_SELFMAINT_V11.md`). The hidden tests
failed 2/4 on the base and passed 4/4 with the reference fix; the existing
memory tests passed 23/23. The agent replaced the long `context` method but
got the truncation arithmetic wrong. No capability, benchmark or ASI/RSI claim
follows.

## Protocol

- Base commit: `6ac4e068`; one detached worktree under `tmp/cava_gate_v11/`.
- Agent: `research/cava_function_agent.py` with method-focused prompts,
  `--require-new` support and the AST/shape guard.
- Model: Qwen2.5-Coder-7B-Instruct, 4-bit NF4, Kaggle T4 x2, temperature 0,
  fresh pinggy tunnel.
- Preflight: `/health` and a short `/generate` returned `OK`.
- Reference proof: hidden tests **2 failed, 2 passed** on the base;
  **4 passed** after `reference_patch.py`; `tests/test_conversation_memory.py`
  **23 passed**.
- Wall time: **183.2 s**. Model calls: 4. One run only.

## Result

| task | result | calls | time | failure mode |
|---|---|---:|---:|---|
| V11-T1 context max-chars cap | fail | 4 | 173.5 s | marker length/negative slice arithmetic |

The submitted truncation branch was:

```python
truncated_text = text[:max_chars - len("[truncated]")]
...
return f"{truncated_text}\n[truncated]"
```

The marker is `"\n[truncated]"` (12 characters), but the model subtracted the
11-character text `"[truncated]"`. For `max_chars=5` the slice became
`text[:-6]`, returning 116 characters. Both repair rounds returned the same
body and were rejected as `edit produced no change`.

## Guard assessment

- The AST/shape guard was active and would have rejected a truncated method
  (return paths/final return).
- It did **not** catch this failure: the method was structurally complete and
  returned on every path, but the boundary arithmetic was wrong.
- The issue explicitly said limits smaller than the marker must return a
  fitting prefix; the model did not implement that branch.
- The shape guard is necessary but not sufficient for long-method logic.

## Real-issue tally

| gate | task | result |
|---|---|---|
| v8 | scoreboard `_validate` | fail |
| v8 | memory `records` order | pass |
| v9 | memory `search` fallback | fail |
| v9 | memory `clusters` order | pass |
| v10 | memory `_active_by_key` order | pass |
| v11 | memory `context` max-chars | fail |

**3/6** real fixes passed. The three failures are long multi-branch methods;
the three passes are short, localized methods. The v7 6/6 additive result still
does not transfer.

## Decision

- Record 0/1 as the v11 result; no capability/ASI claim.
- Do not reuse this task after changing the agent.
- Next: either (a) add a boundary/contract checker that evaluates the generated
  branch for `max_chars < len(marker)` before applying, or (b) use a stronger
  14B teacher for long methods; or split long methods into smaller edits.
  Keep the fresh-tunnel preflight and shape guard.
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v11/results/summary.json`
- `data/cava_selfmaint_v11/results/t1/result.json`, `trace.json`,
  `diff.patch`, `status.txt`
- Hidden test: `data/cava_selfmaint_v11/hidden/test_t1.py`
- Reference: `data/cava_selfmaint_v11/reference_patch.py`
- Reference validation: `data/cava_selfmaint_v11/REFERENCE_VALIDATION.md`
- Runner: `data/cava_selfmaint_v11/run_gate.py`
