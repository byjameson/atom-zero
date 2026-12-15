# RESULT: Cava Agent self-maintenance gate v15 - 0/1

Status 2026-12-15: the pre-registered v15 real-issue gate observed **0/1**, the
**blocker** band (`docs/PREREG_CAVA_AGENT_SELFMAINT_V15.md`). The hidden tests
failed 3/4 on the base and passed 4/4 with the reference fix; product
doc-memory tests passed 34/34. The 14B model produced truncated replacements
that lost the final return and were rejected by the shape guard. No capability,
benchmark or ASI/RSI claim follows.

## Protocol

- Base commit: `6a87f5ea`; one detached worktree under `tmp/cava_gate_v15/`.
- Agent: `research/cava_function_agent.py` with task graph, `--replace`,
  contract/shape guards.
- Model: Qwen2.5-Coder-14B-Instruct, 4-bit NF4, temperature 0, fresh pinggy
  tunnel; preflight returned `OK`.
- Reference proof: hidden tests **3 failed, 1 passed** on the base;
  **4 passed** after `reference_patch.py`; `tests/test_doc_memory.py`
  **34 passed**.
- Wall time: **404.4 s**; model calls: 4; one run only.

## Result

| task | result | calls | time | failure mode |
|---|---|---:|---:|---|
| V15-T1 extractive summary char budget | fail | 4 | 394.5 s | all 3 edits rejected: return paths 2 -> 1; final return missing |

The replacement blocks began by copying the module's import block and then the
long function. With `MAX_NEW = 512` in `research/cava_function_agent.py`, the
reply was cut before the function's final return. The shape guard correctly
rejected it in the first edit and both repair rounds; the worktree diff is
empty. No test was run on a changed source.

## Interpretation

- The shape guard worked as intended: it prevented a truncated body from being
  applied.
- The failure is the output budget/prompt shape for a long function: the model
  duplicated imports and exhausted 512 new tokens before finishing the body.
- Because no edit was accepted, the hidden tests never evaluated the 14B
  function logic. This is a harness blocker, not a logic verdict.
- Real-issue tally is now **5/10**.

## Decision

- Record 0/1 as the v15 result; no capability/ASI claim.
- Do not reuse this task after changing the agent/model.
- Next (v16, new prereg): raise the edit output budget (for example
  `max_new=1280`) and/or strip imports from the requested function block, then
  use a new long-method issue with 14B. Keep the shape guard.
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v15/results/summary.json`
- `data/cava_selfmaint_v15/results/t1/result.json`, `trace.json`,
  `diff.patch`, `status.txt`
- Hidden test: `data/cava_selfmaint_v15/hidden/test_t1.py`
- Reference: `data/cava_selfmaint_v15/reference_patch.py`
- Reference validation: `data/cava_selfmaint_v15/REFERENCE_VALIDATION.md`
- Runner: `data/cava_selfmaint_v15/run_gate.py`
