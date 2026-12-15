# Gate runner compile check and v72/v73/v75 selector quoting fix

Date: 2026-12-16.

## Problem found

While launching the v72-v77 session, `data/cava_selfmaint_v72/run_gate.py`
failed at interpreter startup:

```
SyntaxError: invalid syntax
  "src/atomzero/escalation.py:summarize_growth:find:if event["at"] > last_at:",
```

The selector string was written with outer double quotes while containing
unescaped double quotes in `event["at"]`, and the same pattern existed in
v73 (`record["at"]`) and v75 (`entry.get("exported_at"`). Earlier
`gate_loop.py --validate` had reported `verdict: ok` because `validate()` only
checked file presence; it never compiled the Python files in a gate package.
The three files also carried a UTF-8 BOM at position 1, which is accepted by the
interpreter when running a file but rejected by `compile()` on a text string.

## Fix

- `research/gate_loop.py` `validate()` now compiles `run_gate.py` and
  `reference_patch.py` with `encoding="utf-8-sig"` before a gate can be
  considered runnable. Syntax errors or unreadable files become validation
  problems (`verdict: not-runnable`).
- Repaired the three selector strings in
  `data/cava_selfmaint_v72/run_gate.py`,
  `data/cava_selfmaint_v73/run_gate.py` and
  `data/cava_selfmaint_v75/run_gate.py` using single-quoted outer literals;
  selectors are byte-for-byte identical to the preregistered selectors. Removed
  the BOM from those same three files while rewriting them.
- Added unit tests in `tests/test_gate_loop.py`:
  `test_validate_reports_runner_syntax_error`,
  `test_validate_reports_reference_syntax_error` and
  `test_validate_accepts_utf8_bom_runner`.

## Verification

- `python -m pytest tests/test_gate_loop.py tests/test_region_edit.py -q`:
  **26 passed**.
- `python research/gate_loop.py --gate cava_selfmaint_v7X --validate --quick`
  reports `problems: []` for all of v72..v77.
- Full `gate_loop.py --validate` for all of v72..v77 was rerun after the
  runner repairs and reported `base_passed: false`, `reference_passed: true`,
  `verdict: ok` for each gate.
- This repair does not change any hidden test, reference patch, base commit,
  preregistered selector or task contract. Gates v72..v77 were still
  unconsumed when repaired.
