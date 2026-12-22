# RESULT: Cava Agent self-maintenance gate v289 - 1/1 PASS

Status 2026-12-22: v289 **passed 1/1** in the bounded unattended session on the
Colab T4 endpoint exposed through a Cloudflare quick tunnel. The model edit
added overflow handling to `_unit_number` and all 10 hidden tests passed on the
first attempt with no repair round. The real reference fix is applied to the
product. No capability claim follows.

- Base commit: `bbaa6a17` (package commit `4889be5e`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 6 failed / 4 passed,
  reference hidden 10 passed, selector resolved `(134, 134)` 1 line, targeted
  escalation tests 73 passed).
- Selector: `--replace-region src/atomzero/escalation.py:_unit_number:lines:134:134`.
  Contract: `_unit_number` must treat any bool/non-numeric input and any value
  outside `[0, 1]` (including Python ints too large to convert to float, e.g.
  `10**400` or `-(10**400)`) as invalid and raise a `ValueError` whose message
  is `"{name} must be a number between 0 and 1"`, never leaking `OverflowError`;
  `decide` task confidence/policy `min_local_confidence` validation and CLI
  behavior stay consistent while valid endpoints/fractions, other invalid
  shapes, routing and valid CLI behavior remain unchanged.
- Hidden tests: 10 collected tests in
  `data/cava_selfmaint_v289/hidden/test_t1.py` (6 defect tests + 4 controls).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://adams-utilization-enjoy-integrate.trycloudflare.com/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 107.6 s; wall 124.6 s; model calls 2, edit steps 1,
  `diff_lines: 19`, errors `[]`.
- Trace: baseline `6 failed, 2 passed`-range `6 failed, 4 passed`; plan; model
  edit wrapped `float(value)` in `try/except (OverflowError, ValueError,
  TypeError)` raising the documented `ValueError` and added a finite/range
  check (leaving duplicate unreachable original check lines after `return
  number`); edit passed and hidden was `10 passed`; no repair needed.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: the reference fix (catch `OverflowError` from `float(value)` and
  raise the existing `ValueError(f"{name} must be a number between 0 and 1")`,
  without duplicate dead code) applied to `src/atomzero/escalation.py`; hidden
  tests placed in NEW separate file
  `tests/test_escalation_unit_number_overflow.py`; targeted
  `tests/test_escalation.py
  tests/test_real_issue_regressions.py::test_summarize_growth_orders_event_timestamps_by_instant
  tests/test_escalation_unit_number_overflow.py` **83 passed** (73 prior +
  10 hidden).
- Real-issue tally after v289: **127/267** (v288 126/266, v289 1/1 pass).

Artifacts: `data/cava_selfmaint_v289/results/`.
