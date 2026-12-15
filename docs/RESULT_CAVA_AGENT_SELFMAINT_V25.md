# RESULT: Cava Agent self-maintenance gate v25 - 1/1

Status 2026-12-15: the pre-registered v25 real-issue gate observed **1/1**, the
**real fix passes** band (`docs/PREREG_CAVA_AGENT_SELFMAINT_V25.md`). The
hidden tests failed 2/4 on the base and passed 4/4 with the reference fix;
product doc-memory tests passed 34/34. The 14B model produced the exact
reference statement on the first edit, with no repair rounds. No capability,
benchmark or ASI/RSI claim follows.

## Protocol

- Base commit: `81ed17a7`; one detached worktree under `tmp/cava_gate_v25/`.
- Agent: `research/cava_function_agent.py` with task graph, `MAX_NEW=2048`,
  `--replace-region`, shape/preserve guards, task-specific `--contract`,
  `--guard-attr copy`, fixed explicit-target selection and region imports.
- Preserve pre-check before freeze: `rerank_score=True`,
  `embedding_score=True`, `scored=True` in the old target function.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, temperature 0, fresh
  pinggy tunnel; preflight returned `OK`.
- Reference proof: hidden tests **2 failed, 2 passed** on the base;
  **4 passed** after `reference_patch.py`; region edit smoke test
  (`rerank_hits:stmt:2`) passed **4/4**; `tests/test_doc_memory.py`
  **34 passed**.
- Wall time: **64.6 s**; model calls: 2 (plan + one edit); one run only.

## Result

| task | result | calls | time | failure mode |
|---|---|---:|---:|---|
| V25-T1 rerank_hits early-return aliasing | pass | 2 | 53.8 s | none |

The applied edit:

```python
if not terms or not hits:
    return [dict(hit) for hit in hits[:k]]
```

It passed the hidden isolation tests, the region guard, the preserve checks and
`--guard-attr copy` (no `.copy()` call was used). The worktree diff is a
single replaced statement (13 diff lines including context).

## Interpretation

- Region editing on a 59-line function avoided truncation and unrelated edits.
- `--guard-attr copy` plus the contract steered the model to `dict(hit)`
  rather than an unchecked `.copy()`.
- The explicit-target fix and preserve pre-check kept the runner from mixing
  in unrelated functions or rejecting valid edits.

## Human-reviewed product fix

The reference behavior was applied to `src/atomzero/doc_memory.py`
(`return [dict(hit) for hit in hits[:k]]`) with the regression test
`test_rerank_hits_early_return_copies_hits` in
`tests/test_real_issue_regressions.py`. Targeted tests passed **63/63**.

## Decision

- Record 1/1 as the v25 result; real-issue tally is now **8/20**.
- Do not reuse this task after changing the agent/model.
- Next: continue the fresh long-method region-edit loop; keep the preserve
  pre-check, `--guard-attr copy`, contract and purity tests. Look for
  alias/copy and default-fallback defects with exact one-statement regions.
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v25/results/summary.json`
- `data/cava_selfmaint_v25/results/t1/result.json`, `trace.json`,
  `diff.patch`, `status.txt`
- Hidden test: `data/cava_selfmaint_v25/hidden/test_t1.py`
- Reference: `data/cava_selfmaint_v25/reference_patch.py`
- Reference validation: `data/cava_selfmaint_v25/REFERENCE_VALIDATION.md`
- Runner: `data/cava_selfmaint_v25/run_gate.py`
