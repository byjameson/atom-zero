# RESULT: Cava Agent self-maintenance gate v233 - 0/1

Status 2026-12-21: v233 failed **0/1** in the bounded unattended session on
the live fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel.
The first model edit converted bounds with `int(max_chars)`/`int(max_items)`
and rejected only values `<= 0`; bools, floats, and numeric strings were still
accepted, so hidden improved from baseline 4 passed / 10 failed to 8 passed /
6 failed (`diff_lines: 17`). The repair round returned the identical body and
was rejected with `ValueError: edit produced no change`; final hidden stayed
8 passed / 6 failed. The real reference fix is applied to the product. No
capability claim follows.

- Base commit: `2f4f6610` (package commit `0143c3c6`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 10 failed / 4 passed,
  reference hidden 14 passed, selector resolved `(33, 34)` 2 lines, targeted
  `tests/test_context_budget.py` 7 passed before hidden append).
- Selector: `--replace-region
  src/atomzero/context_budget.py:plan_hits:lines:33:34` (max_chars/max_items
  clamp statements). Contract: `plan_hits` must require positive integer
  `max_chars` and `max_items` (rejecting bool, float, string, and non-positive
  values with `ValueError`) while preserving valid budget selection, first-hit
  retention, dropped reasons, and token estimates.
- Hidden tests: 14 collected tests in
  `data/cava_selfmaint_v233/hidden/test_t1.py` (10 parametrized invalid
  max_chars/max_items bounds: 0, -1, True, 1.5, "5", and combinations; 4
  controls for valid bounds/selection/usage, oversized first-hit retention,
  zero-cost/empty input, and positive-one bounds).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://dressed-professional-tuning-summit.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK` (endpoint already warm).
- Wall time: task 97.9 s; model calls 3, edit steps 2, `diff_lines: 17`;
  errors `["ValueError: edit produced no change"]`.
- Trace: baseline `4 passed, 10 failed`; plan; first model raw 188 chars used
  `int(...)` + `if max_chars <= 0 or max_items <= 0: raise ValueError`;
  edit applied -> hidden `8 passed, 6 failed`; repair returned identical body
  rejected no-change; final hidden `8 passed, 6 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (explicit
  `isinstance(..., bool) or not isinstance(..., int) or < 1` checks with
  `ValueError("max_chars/max_items must be a positive integer")`) is applied
  to `src/atomzero/context_budget.py`; the 14 hidden tests are appended to
  `tests/test_context_budget.py` (**21 passed**).
- Real-issue tally after v233: **109/211** (v232 109/210, v233 0/1).

Artifacts: `data/cava_selfmaint_v233/results/`.
