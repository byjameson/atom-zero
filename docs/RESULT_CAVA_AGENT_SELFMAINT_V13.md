# RESULT: Cava Agent self-maintenance gate v13 - 1/1

Status 2026-12-15: the pre-registered v13 real-issue gate observed **1/1**, the
first gate run with the **14B teacher** (`Qwen2.5-Coder-14B-Instruct`, 4-bit
NF4, Kaggle T4 x2). The hidden tests failed 2/3 on the base and passed 3/3
with the reference fix; existing priority tests passed 9/9. The agent fixed
`score_task` on the first edit. No capability, benchmark or ASI/RSI claim
follows.

## Protocol

- Base commit: `4fecd09e`; one detached worktree under `tmp/cava_gate_v13/`.
- Agent: `research/cava_function_agent.py` with task graph, `--replace`,
  contract/shape guards, and the tightened region/fallback path available.
- Model: Qwen2.5-Coder-14B-Instruct, 4-bit NF4, temperature 0, fresh pinggy
  tunnel; preflight `/health` + short `/generate` returned `OK`.
- Reference proof: hidden tests **2 failed, 1 passed** on the base;
  **3 passed** after `reference_patch.py`; `tests/test_priority.py`
  **9 passed**.
- Wall time: **141.3 s**; model calls: 2 (plan + edit); one run only.

## Result

| task | result | calls | time | notes |
|---|---|---:|---:|---|
| V13-T1 `score_task` naive now | **pass** | 2 | 130.5 s | first edit; 3/3 tests |

Diff:

```diff
 def score_task(record: dict, *, now: datetime | None = None) -> dict:
-    now = now or datetime.now(timezone.utc)
+    if now is None:
+        now = datetime.now(timezone.utc)
+    elif now.tzinfo is None:
+        now = now.replace(tzinfo=timezone.utc)
```

## Real-issue tally

| gate | model | task | result |
|---|---|---|---|
| v8 | 7B | scoreboard `_validate` | fail |
| v8 | 7B | memory `records` order | pass |
| v9 | 7B | memory `search` fallback | fail |
| v9 | 7B | memory `clusters` order | pass |
| v10 | 7B | memory `_active_by_key` | pass |
| v11 | 7B | memory `context` cap | fail |
| v12 | 7B | doc-memory legacy kind | fail |
| v13 | **14B** | priority `score_task` naive now | **pass** |

**4/8** real fixes passed. The 14B pass is the first gate with the stronger
teacher, but the task is a compact function and the model changed; it is not a
controlled comparison with the 7B results. The next test should use the 14B
teacher on a long-method task (v12-like) and/or the region path.

## Decision

- Record 1/1 as the v13 result; no capability/ASI claim.
- Do not reuse this task after changing the agent/model.
- Next: 14B on a long real method with the region/fallback path (dev
  diagnostic first), then a new pre-registered v14 gate.
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v13/results/summary.json`
- `data/cava_selfmaint_v13/results/t1/result.json`, `trace.json`,
  `diff.patch`, `status.txt`
- Hidden test: `data/cava_selfmaint_v13/hidden/test_t1.py`
- Reference: `data/cava_selfmaint_v13/reference_patch.py`
- Reference validation: `data/cava_selfmaint_v13/REFERENCE_VALIDATION.md`
- Runner: `data/cava_selfmaint_v13/run_gate.py`
