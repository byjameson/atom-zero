# RESULT: Cava Agent self-maintenance gate v3 - 3/6

Status 2026-12-14: the constrained plan + per-function rewrite agent with
targeted repair observed **3/6**, the pre-registered **meaningful** band
(`docs/PREREG_CAVA_AGENT_SELFMAINT_V3.md`). This is a clean v3 run: the six
tasks were pre-registered before their tests, the hidden tests passed 15/15
against reference patches, and the agent was frozen before the run. No
capability, benchmark or ASI/RSI claim follows.

## Protocol

- Base commit: `1eaa9d0`; six detached worktrees under `tmp/cava_gate_v3/`.
- Agent: `research/cava_function_agent.py` with targeted repair (repairs only
  targets named in the failure output).
- Model: Qwen2.5-Coder-7B-Instruct, temperature 0, stable pinggy SSH tunnel.
- Hidden tests copied into `tests/test_cava_v3_<task>.py`; read-only.
- Reference validation: all six hidden test files, **15 passed** with
  `data/cava_selfmaint_v3/reference_patch.py`.
- Wall time: **845 s** (14.1 min). No task retries.

## Results

| task | result | calls | time | failure mode |
|---|---|---:|---:|---|
| V3-T1 tool versions | **pass** | 2 | 47 s | 3/3 tests |
| V3-T2 check kinds | **pass** | 3 | 103 s | 3/3 tests |
| V3-T3 pending constraints | fail | 13 | 339 s | `ConversationMemory` method added, `CavaAgent` method missing |
| V3-T4 command duration | fail | 4 | 216 s | no fenced block and no diff; `duration_ms` missing |
| V3-T5 blocked tasks | fail | 4 | 69 s | sorted by numeric value suffix instead of record id |
| V3-T6 claim sentences | **pass** | 2 | 51 s | 2/2 tests |

Aggregate: **3/6** (meaningful band). T1, T2 and T6 passed; T2 needed two
edits and passed first try after both.

## Failure analysis

- T3: the model appended a correct `ConversationMemory.pending_constraints`
  using SQL, but never produced the `CavaAgent.pending_constraints` wrapper.
  The repair returned no block or an unchanged body.
- T4: the model produced no fenced block for `run_command` three times. The
  function is large; the prompt likely diluted the requested change, leaving
  the file untouched. This is a harness/prompt-size failure as much as a model
  failure.
- T5: the function sorted blocked values by a guessed numeric suffix
  (`int(x.split('_')[1])`), not by record id. The repair did not change it.
- The three passes are genuine: the hidden tests and the full task commands
  passed; diffs are in `results/<task>/diff.patch`.

## Comparison

| gate | agent | result |
|---|---|---:|
| v1 | free-form JSON tool loop | 1/6 diagnostic |
| v2 | constrained plan + rewrite | 2/6 minimal |
| v3 | constrained + targeted repair | **3/6 meaningful** |

The trend is positive but still far from a general repo agent. Three tasks
required only additive functions; the two failures with no/incorrect output
show the remaining limits are prompt size and attention to exact identifiers,
not the tool protocol.

## Decision

- Record 3/6 as the v3 result; no capability claim.
- Do not reuse these six tasks for a later claim after changing the agent.
- Next: shrink the per-function prompt (function + its tests, not the whole
  file), add a method-insertion fallback when the model returns a plain
  function for `CavaAgent`, and test a stronger model only with a stable
  endpoint. Do not add more exact-skill domains.
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v3/results/summary.json`
- `data/cava_selfmaint_v3/results/<task>/result.json`, `trace.json`,
  `diff.patch`, `status.txt`
- Hidden tests: `data/cava_selfmaint_v3/hidden/`
- Reference: `data/cava_selfmaint_v3/reference_patch.py`
- Runner: `data/cava_selfmaint_v3/run_gate.py`
