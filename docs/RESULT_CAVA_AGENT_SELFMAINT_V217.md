# RESULT: Cava Agent self-maintenance gate v217 - 0/1

Status 2026-12-20: v217 failed **0/1** in the bounded unattended session on
the live fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel.
The first model edit replaced the selected region with a non-raising variant
(`coefficients = [float(value) for value in coefficients if
math.isfinite(value)]` and replacing a non-finite intercept with `0.0` instead
of raising `ValueError`); hidden tests stayed at baseline 3 passed / 8 failed
(`diff_lines: 26`). The repair round produced no changed body rejected with
`ValueError: edit produced no change`; final hidden stayed 3 passed / 8
failed. The real reference fix is applied to the product. No capability claim
follows.

- Base commit: `3901b336` (package commit `42184a43`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 8 failed / 3 passed,
  reference hidden 11 passed, selector resolved `(298, 311)` 14 lines,
  targeted `tests/test_answerability_gate.py` 6 passed before hidden append).
- Selector: `--replace-region
  src/atomzero/answerability.py:_normalize_profile:lines:298:311` (coefficient
  and intercept float conversion plus calibration x/y conversion/ordering).
  Contract: `_normalize_profile` must reject non-finite coefficients,
  intercept, and calibration x/y values with `ValueError` (making
  `load_profile` raise and `AnswerabilityGate` report `invalid_profile`),
  while preserving valid profiles, calibration ordering/length checks,
  prevalence/method validation, and probability math.
- Hidden tests: 11 collected tests in
  `data/cava_selfmaint_v217/hidden/test_t1.py` (8 parametrized non-finite
  values for coeff/intercept/cal_x/cal_y asserting `load_profile` raises
  `ValueError` and gate disabled reason starts `invalid_profile`, plus
  controls for valid profile roundtrip/probability, existing structure
  validation, prevalence/method validation).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://deadline-taught-patrick-efforts.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK` (endpoint already warm).
- Wall time: task 267.3 s; model calls 3, edit steps 2, `diff_lines: 26`;
  errors `["ValueError: edit produced no change"]`.
- Trace: baseline `3 passed, 8 failed`; plan; first model raw 827 chars
  filtered non-finite coefficients and replaced non-finite intercept with 0.0
  (no raise), edit applied but hidden remained 3 passed / 8 failed; repair
  model raw 1,200 chars was prompt-echo/fence noise with no replacement
  statements, rejected as no-change; final hidden `3 passed, 8 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (compute coefficients/intercept, reject any
  non-finite with `ValueError("answerability profile values must be finite")`,
  and reject non-finite calibration x/y with `ValueError("answerability
  calibration values must be finite")`) is applied to
  `src/atomzero/answerability.py`; the 11 hidden tests are appended to
  `tests/test_answerability_gate.py` (**17 passed**).
- Real-issue tally after v217: **104/195** (v216 104/194, v217 0/1).

Artifacts: `data/cava_selfmaint_v217/results/`.
