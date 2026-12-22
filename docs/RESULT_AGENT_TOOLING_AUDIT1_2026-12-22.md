# RESULT: Agent tooling audit round 1 integration (2026-12-22)

Main repo: `C:\Users\biris\Desktop\opencode\ai gelistir\atom-zero-clean`
(local-only, no push). Temp audit workspace:
`C:\Users\biris\AppData\Local\Temp\opencode\agent_tooling_audit1`.

## Changes (explicit paths)

- `research/gate_loop.py`: `base_commit()` now reads `run_gate.py` with
  `encoding="utf-8-sig"` like `validate()`, so UTF-8-BOM gate packages no longer
  return `None`/`invalid-package` for an otherwise valid pre-registered gate.
- `research/unattended_loop.py`: `run_session()` only checks
  `consecutive_failures >= max_failures` after a failing gate
  (`if not passed and consecutive_failures >= max_failures:`), so passing
  gates never trigger `too-many-failures` when `--max-failures 0` (or negative)
  and remaining passing gates still run.
- `research/cava_function_agent.py`: repair target filter requires a non-empty
  `class_name` before using `class_name in lowered`, so top-level
  `replace`/`add` edits with empty class name are no longer unconditionally
  selected for every repair round; fallback to all edits when no name is
  mentioned and class-name method matches remain intact.
- `tests/test_agent_tooling_gate_bom.py` (6 tests),
  `tests/test_agent_tooling_unattended_max_failures.py` (6 tests),
  `tests/test_agent_tooling_repair_class_filter.py` (6 tests): 18 hidden
  regression tests copied from temp audit into separate files.

## Verification

- Combined temp integration mirror (`integrate_agent_audit1`, copies of the
  three `research/` files, all three reference patches applied via `--repo`,
  each anchor count 1): py_compile ok.
- Base audit hidden counts -> fixed: gate BOM `2 failed, 4 passed` -> `6 passed`;
  unattended max_failures `3 failed, 3 passed` -> `6 passed`; repair class
  filter `4 failed, 2 passed` -> `6 passed`.
- Main repo after integration: new hidden tests **18 passed**; targeted
  `tests/test_gate_loop.py tests/test_unattended_loop.py` **17 passed**;
  targeted `tests/test_cava_function_agent_selectors.py
  tests/test_cava_function_agent_output.py tests/test_guards.py
  tests/test_region_edit.py tests/test_repair_loop.py tests/test_task_graph.py`
  **55 passed**.
- Temp audit probes captured before/after: BOM runner `base_commit=None,
  invalid-package` -> sha/ok; max_failures=0 two passing gates
  `too-many-failures` -> completed with both gates; repair targets
  `["alpha","beta"]` -> `["beta"]`.
- No gate tally change (agent tooling maintenance, not a Cava gate); no
  capability/ASI claim. No unrelated repo files staged.
