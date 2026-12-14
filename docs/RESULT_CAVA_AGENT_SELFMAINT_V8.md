# RESULT: Cava Agent self-maintenance gate v8 - 1/2

Status 2026-12-14: the pre-registered v8 real-issue gate observed **1/2**, the
**partial** band (`docs/PREREG_CAVA_AGENT_SELFMAINT_V8.md`). The hidden tests
failed 4/5 on the base and passed 5/5 with the reference fix; the existing
scoreboard and memory tests passed 57/57 with the reference. The agent fixed
the memory ordering bug but not the scoreboard per-entry validity bug. No
capability, benchmark or ASI/RSI claim follows.

## Protocol

- Base commit: `697114e2`; two detached worktrees under `tmp/cava_gate_v8/`.
- Agent: `research/cava_function_agent.py` with focused test selection,
  method-focused prompts and the required-helper source block.
- Model: Qwen2.5-Coder-7B-Instruct, 4-bit NF4, Kaggle T4 x2, temperature 0,
  fresh pinggy tunnel.
- Preflight: `/health` and a short `/generate` returned `OK`.
- Reference proof: hidden tests **4 failed, 1 passed** on the base;
  **5 passed** after `reference_patch.py`; `tests/test_scoreboard.py` +
  `tests/test_conversation_memory.py` **57 passed**.
- Wall time: **286.8 s** (4.8 min). Total model calls: 8. One run only.

## Results

| task | result | calls | time | failure mode |
|---|---|---:|---:|---|
| V8-T1 scoreboard validation | fail | 4 | 187.6 s | only `return errors, valid` changed; global `if not errors` left |
| V8-T2 memory record order | **pass** | 4 | 78.7 s | added `rowid DESC`; 2/2 tests |

Aggregate: **1/2** (partial).

## Failure analysis

- **T1:** the model repaired the return value but kept
  `if not errors: valid.append(entry)`. After the first invalid entry the
  global `errors` list stays non-empty, so `valid` is empty or truncated.
  `verify_runs(...)[\"entries\"]` returned **1** instead of **2**;
  `_validate` returned **0** valid entries for an invalid-first list. Both
  repair rounds returned the same body and were rejected as
  `function body unchanged`.
- **T2:** the model replaced the existing method, added
  `ORDER BY valid_from DESC, rowid DESC`, and passed both regression tests on
  the first edit.

## Interpretation

This is the first non-reused **real-fix** gate, and the result is more
informative than the 6/6 additive v7 set:

- v7's helper-context and focused tests do not by themselves solve a real
  multi-branch repair.
- The remaining failure is a **partial edit**: the model changes the obvious
  return statement and misses the per-entry state tracking. A repair loop that
  accepted the same body twice did not recover it.
- T2 shows the same agent can repair a compact existing method when the change
  is localized (one SQL clause).

No adjusted score is claimed. The v8 set is consumed and must not be reused.

## Decision

- Record 1/2 as the v8 result; no capability claim.
- Do not reuse these two tasks for a later claim after changing the agent.
- Next (v9, new prereg): real multi-branch fixes; add a diff-completeness
  guard so a repair must change a named region, and include the expected
  per-entry invariant in the issue/prompt. Keep the fresh-tunnel preflight.
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v8/results/summary.json`
- `data/cava_selfmaint_v8/results/<task>/result.json`, `trace.json`,
  `diff.patch`, `status.txt`
- Hidden tests: `data/cava_selfmaint_v8/hidden/`
- Reference: `data/cava_selfmaint_v8/reference_patch.py`
- Reference validation: `data/cava_selfmaint_v8/REFERENCE_VALIDATION.md`
- Runner: `data/cava_selfmaint_v8/run_gate.py`
