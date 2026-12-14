# RESULT: Cava Agent self-maintenance gate v4 - 4/6

Status 2026-12-14: the constrained plan + per-function rewrite agent with
targeted repair observed **4/6**, the pre-registered **meaningful** band
(`docs/PREREG_CAVA_AGENT_SELFMAINT_V4.md`). The six tasks were pre-registered
before their tests, the hidden tests passed 16/16 against the reference patch,
and the agent was frozen before the run. No capability, benchmark or ASI/RSI
claim follows.

## Protocol

- Base commit: `f5e4149a`; six detached worktrees under `tmp/cava_gate_v4/`.
- Agent: `research/cava_function_agent.py` with targeted repair, class-focused
  prompts, unfenced fallback and safe import placement.
- Model: Qwen2.5-Coder-7B-Instruct, 4-bit NF4, Kaggle T4 x2, temperature 0,
  stable pinggy tunnel. The endpoint answered `/health` and generated 96
  tokens in 4.2 s before the run.
- Hidden tests copied into `tests/test_cava_v4_<task>.py`; read-only.
- Reference validation: all six hidden test files, **16 passed** with
  `data/cava_selfmaint_v4/reference_patch.py`.
- Wall time: **525.9 s** (8.8 min). No task retries; one pre-registered run.

## Results

| task | result | calls | time | failure mode |
|---|---|---:|---:|---|
| V4-T1 tool functions | **pass** | 2 | 50.3 s | 3/3 tests; first edit |
| V4-T2 check targets | fail | 4 | 83.6 s | validation bypassed; empty checks did not raise |
| V4-T3 active facts | **pass** | 5 | 90.7 s | 3/3 tests after four edits and two unchanged-body rejections |
| V4-T4 worker env | **pass** | 2 | 53.8 s | 2/2 tests; first edit |
| V4-T5 in-progress tasks | fail | 4 | 87.0 s | wrong sort key and case-insensitive state match |
| V4-T6 shortest claim | **pass** | 4 | 90.9 s | 3/3 tests after one repair |

Aggregate: **4/6** (meaningful band). T1, T3, T4 and T6 passed; T2 and T5
failed. Total model calls: 21.

## Failure analysis

- **T2 (check targets):** the model added a function that checked only that
  `checks` was a list and that each string contained `:`. The hidden tests call
  `check_targets({"checks": []})` and expect `ValueError`; the model returned
  `[]`. Both repair rounds returned the same body, so the harness rejected
  them with `function body unchanged`. The module's own `_check_entry` was
  never used despite the issue saying to validate "like the module does".
- **T5 (in-progress tasks):** the first edit crashed on a record with no state
  (`record.get('state').lower()` -> `AttributeError`). The first repair then
  sorted by a numeric suffix guessed from the value
  (`int(x.split('_')[1])` -> `IndexError` for `third`). The final repair still
  sorted by that key and matched `state.lower() == 'in_progress'`, producing
  `['third', 'first', 'fifth']` instead of `['first', 'third']`. The two
  required semantics - exact `in_progress` and sort by record `id` - were both
  missed.
- **T3 (active facts):** two early edits were rejected as unchanged; the third
  and fourth edits inserted the SQL-backed memory method and the facade. The
  final diff passed 3/3, so the method-insertion path now works where v3's
  wrapper was missing.
- **T6 (shortest claim):** the first edit returned a whole claim dict instead of
  its text; one targeted repair fixed it and passed 3/3.

The two failures are not model-capability failures alone. T2 is a prompt
compliance failure (the exact validator was named but not used). T5 is an
exact-identifier failure (record `id` vs value suffix, case-sensitive state)
compounded by a repair loop that keeps resubmitting an unchanged body.

## Comparison

| gate | agent | result |
|---|---|---:|
| v1 | free-form JSON tool loop | 1/6 diagnostic |
| v2 | constrained plan + rewrite | 2/6 minimal |
| v3 | constrained + targeted repair | 3/6 meaningful |
| v4 | + class focus, method insertion, safe imports | **4/6 meaningful** |

The trend is positive but still not a general repo agent. All four passes are
genuine: the hidden tests and the full task commands passed; diffs are in
`results/<task>/diff.patch`.

## Decision

- Record 4/6 as the v4 result; no capability claim.
- Do not reuse these six tasks for a later claim after changing the agent.
- Next agent work (v5, new prereg): reject edits with no diff before spending a
  repair call; put the exact validator/sort key in the prompt; add a
  "semantics checklist" for state and id fields; keep the 7B endpoint gate.
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v4/results/summary.json`
- `data/cava_selfmaint_v4/results/<task>/result.json`, `trace.json`,
  `diff.patch`, `status.txt`
- Hidden tests: `data/cava_selfmaint_v4/hidden/`
- Reference: `data/cava_selfmaint_v4/reference_patch.py`
- Reference validation: `data/cava_selfmaint_v4/REFERENCE_VALIDATION.md`
- Runner: `data/cava_selfmaint_v4/run_gate.py`
