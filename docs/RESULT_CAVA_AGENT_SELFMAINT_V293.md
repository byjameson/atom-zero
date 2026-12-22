# RESULT: Cava Agent self-maintenance gate v293 - 1/1 PASS

Status 2026-12-22: v293 **passed 1/1** in the bounded unattended session on the
Colab T4 endpoint exposed through a Cloudflare quick tunnel. The single model
edit added baseline/adapter mapping validation to `_metric_pair`, and all 13
hidden tests passed on the first attempt with no repair round. The real
reference fix is applied to the product. No capability claim follows.

- Base commit: `73465fce` (package commit `6546351f`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 9 failed / 4 passed,
  reference hidden 13 passed, selector resolved `(320, 321)` 2 lines, targeted
  adapter_candidates tests 58 passed).
- Selector: `--replace-region
  src/atomzero/adapter_candidates.py:_metric_pair:lines:320:321`. Contract:
  `_metric_pair` must validate that `baseline` and `adapter` in the
  baseline/adapter comparison branch are mappings, raising `ValueError`
  otherwise; `evaluate_candidate` must return its documented invalid gate
  result (`status="invalid"`, `ok=False`, `promotable=False`, reasons containing
  `invalid_comparison`) for string/list/None/int values instead of leaking
  `AttributeError`, while valid comparisons, models format, pass/fail gating
  and existing invalid shapes stay unchanged.
- Hidden tests: 13 collected tests in
  `data/cava_selfmaint_v293/hidden/test_t1.py` (9 defect tests + 4 controls).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://bean-vic-strip-priest.trycloudflare.com/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 101.3 s; wall 127.3 s; model calls 2, edit steps 1,
  `diff_lines: 13`, errors `[]`.
- Trace: baseline `9 failed, 4 passed`; plan; model edit returned the
  baseline/adapter reads plus `if not isinstance(baseline, dict) or not
  isinstance(adapter, dict): raise ValueError("comparison baseline and adapter
  must be objects")`; edit passed and hidden was `13 passed`; no repair needed.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/adapter_candidates.py`;
  hidden tests placed in NEW separate file
  `tests/test_adapter_candidates_metric_pair_validation.py`; targeted
  `tests/test_adapter_candidates.py
  tests/test_adapter_load_examples_unicode.py
  tests/test_adapter_candidates_metric_pair_validation.py` **71 passed**
  (58 prior + 13 hidden).
- Real-issue tally after v293: **130/271** (v292 129/270, v293 1/1 pass).

Artifacts: `data/cava_selfmaint_v293/results/`.
