# Region agent helper-context hardening (2026-12-16)

After gate v72 failed 0/1 because Qwen2.5-Coder-14B-Instruct tried to define
a helper function inside a region replacement block, three generic prompt/context
hardening changes were made to `research/cava_function_agent.py`:

1. `region_prompt_context` already shows module imports, the selected region
   and the target function. A new `referenced_module_helpers(text, name, *cues)`
   function also finds top-level helper functions in the same module whose
   names are mentioned in the issue, task contract, selector or region text,
   and includes their source in the prompt helper block. Explicit `--helper`
   sources keep working and duplicates are skipped.
2. `REGION_SYSTEM` now explicitly forbids defining helper functions in the
   replacement block and tells the model to reuse module-level helpers shown
   in the prompt instead of returning a `def`/`class`.
3. When a prior repair was rejected with
   `region block must contain statements, not a full function/class`, the
   prompt now includes a targeted `Repair hint` requiring only replacement
   statements (no `def`, no `class`, no helper definitions).

## Tests

Added to `tests/test_region_edit.py`:

- `test_referenced_module_helpers_includes_helper_named_in_contract`
- `test_region_prompt_adds_repair_hint_for_full_function_error`

Verification: `python -m pytest tests/test_region_edit.py tests/test_guards.py
tests/test_real_issue_regressions.py tests/test_escalation.py -q` ->
**158 passed**.
