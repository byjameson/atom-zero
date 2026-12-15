# RESULT: Cava Agent self-maintenance gate v14 - 1/1

Status 2026-12-15: the pre-registered v14 real-issue gate observed **1/1**
with the **14B teacher** (`Qwen2.5-Coder-14B-Instruct`, 4-bit NF4) and the
region-edit path. The hidden tests failed 2/2 on the base and passed 2/2 with
the reference fix; the same fix via the region path passed 2/2; related product
tests passed 49/49. No capability, benchmark or ASI/RSI claim follows.

## Protocol

- Base commit: `ba01c465`; one detached worktree under `tmp/cava_gate_v14/`.
- Agent: `research/cava_function_agent.py` with task graph, `--replace-region`
  (`grounded_answer:stmt:1`), region-only system prompt, full-def fallback and
  AST/shape guard.
- Model: Qwen2.5-Coder-14B-Instruct, 4-bit NF4, temperature 0, fresh pinggy
  tunnel; preflight returned `OK`.
- Reference: base **2 failed**; reference **2 passed**; region-path reference
  **2 passed**; product tests (`test_doc_memory`, `test_citation_gate`,
  `test_answerability_gate`, `test_context_budget`) **49 passed**.
- Wall time: **99.3 s**; model calls: 3 (plan + two edits); one run only.

## Result

| task | result | calls | time | notes |
|---|---|---:|---:|---|
| V14-T1 grounded_answer empty hits | **pass** | 3 | 88.9 s | second edit; 2/2 tests |

The first edit was rejected as `function body unchanged`; the second added:

```python
if not hits:
    return {
        "refused": True,
        "reason": "no_hits",
        "sources": [],
        "evidence": [],
        "confidence": retrieval_confidence(query, []),
        "text": "No relevant information found.",
        "gate": {}
    }
```

## Caveat: the selector hit the docstring

`stmt:1` selects the **first AST statement** of `grounded_answer`, which is the
docstring, not `budget = None`. The model replaced that statement with the
early-return block, so the `grounded_answer` docstring was removed. The hidden
tests and product tests pass because the behavior is correct, but the diff is
larger than intended and a documentation regression is not covered by the
preregistered tests. Future region selectors should skip a leading docstring or
target by statement content; this is recorded as a defect in the region
tooling.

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
| v14 | **14B** | grounded_answer empty hits | **pass** |

**5/9** real fixes passed. The two 14B gates pass on short/region tasks; the
long 7B gates still fail. No controlled 7B-vs-14B comparison on the same task
is claimed.

## Decision

- Record 1/1 as the v14 result; no capability/ASI claim.
- Do not reuse this task after changing the agent/model.
- Fix the region selector to skip docstrings (and add a regression test), then
  run a new long-method gate with 14B on a non-consumed issue.
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v14/results/summary.json`
- `data/cava_selfmaint_v14/results/t1/result.json`, `trace.json`,
  `diff.patch`, `status.txt`
- Hidden test: `data/cava_selfmaint_v14/hidden/test_t1.py`
- Reference: `data/cava_selfmaint_v14/reference_patch.py`
- Reference validation: `data/cava_selfmaint_v14/REFERENCE_VALIDATION.md`
- Runner: `data/cava_selfmaint_v14/run_gate.py`
