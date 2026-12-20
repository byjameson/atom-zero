# RESULT: Cava Agent self-maintenance gate v199 - 1/1

Status 2026-12-20: v199 **passed 1/1** in the bounded unattended session on a
fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel. The model
returned a valid region replacement for `threshold_report` threshold
precision on its first edit and all hidden tests passed. Per consumed-gate
protocol the reference fix and hidden tests are applied to the product; no
broader capability claim follows.

- Base commit: `e28ad768` (package commit `6b3f8e12`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 3 failed / 2 passed,
  reference hidden 5 passed, selector span `(204,210)`, targeted
  `tests/test_calibrate.py` 36 passed).
- Selector: `--replace-region
  src/atomzero/calibrate.py:threshold_report:lines:204:210` (complete return
  statement; contract: return exact threshold used for acceptance evaluation
  so any reported threshold including via `recommend_threshold` /
  `calibrate_file` reproduces accepted, true_positive, precision and recall
  when reapplied).
- Hidden tests: 5 tests in `data/cava_selfmaint_v199/hidden/test_t1.py`
  (exact 2/3 report; exact 8/9 mapping-level report; recommended threshold
  reapplies to reported accepted count; simple 0.5 report control; clean
  separation recommendation control).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://repository-keywords-yea-committed.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 72.7 s; model calls 2, edit steps 1, `diff_lines: 13`,
  errors `[]`.
- Trace: baseline `2 passed, 3 failed`; plan; model returned a 7-line return
  block with `"threshold": float(threshold),`; edit passed (`passed: True`)
  and hidden tests 5/5 passed on the first attempt.
- Decision: record **1/1**; task consumed.
- Product fix: the reference fix (return `float(threshold)` instead of
  `round(float(threshold), 4)`) is applied to `src/atomzero/calibrate.py`;
  the hidden tests are added to `tests/test_calibrate.py` (41 passed).
- Real-issue tally after v199: **96/177** (v198 95/176, v199 1/1).

Artifacts: `data/cava_selfmaint_v199/results/`.
