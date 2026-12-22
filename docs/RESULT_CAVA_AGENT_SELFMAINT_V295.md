# RESULT: Cava Agent self-maintenance gate v295 - 0/1 FAIL

Status 2026-12-22: v295 **failed 0/1** in the bounded unattended session on the
Colab T4 endpoint exposed through a Cloudflare quick tunnel. Both model and
repair returned repeated empty fenced blocks, so no edit was applied and hidden
tests stayed at baseline. The real reference fix is applied to the product. No
capability claim follows.

- Base commit: `16691f8b` (package commit `2cd5bc79`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 5 failed / 3 passed,
  reference hidden 8 passed, selector resolved `(72, 72)` 1 line, targeted
  numeric_router tests 23 passed).
- Selector: `--replace-region src/atomzero/numeric_router.py:_amount:lines:72:72`.
  Contract: `_amount` must parse arbitrarily large comma-grouped dollar amount
  strings exactly (e.g. 400-digit integers/decimals) so `route_numeric` /
  `_budget_answer` / `_money` never convert a finite amount to float infinity
  or raise `OverflowError`; existing formatting (`$300`, `$1250.50`),
  comparisons, time routing, non-numeric fallback and invalid-amount
  `ValueError` behavior remain unchanged.
- Hidden tests: 8 collected tests in
  `data/cava_selfmaint_v295/hidden/test_t1.py` (5 defect tests + 3 controls).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://libs-buyers-bizrate-neural.trycloudflare.com/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 332.3 s; wall 360.5 s; model calls 3, edit steps 2,
  `diff_lines: 0`, errors `["ValueError: empty region block",
  "ValueError: empty region block"]`.
- Trace: baseline `5 failed, 3 passed`; plan; model raw repeated empty fence
  markers and yielded no block (`ValueError: empty region block`); repair
  repeated the same pattern and failed identically; final hidden remained
  `5 failed, 3 passed`.
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix (parse `text.replace(",", "")` with
  `decimal.Decimal`, convert `InvalidOperation` into the existing `ValueError`
  shape) applied to `src/atomzero/numeric_router.py`; hidden tests placed in
  NEW separate file `tests/test_numeric_router_large_amount.py`; targeted
  `tests/test_numeric_router.py
  tests/test_real_issue_regressions.py::test_numeric_router_budget_amount_order
  tests/test_numeric_router_large_amount.py` **31 passed** (23 prior + 8 hidden).
- Real-issue tally after v295: **131/273** (v294 131/272, v295 0/1 fail).

Artifacts: `data/cava_selfmaint_v295/results/`.
