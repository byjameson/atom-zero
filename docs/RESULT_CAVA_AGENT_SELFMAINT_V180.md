# RESULT: Cava Agent self-maintenance gate v180 - 0/1

Status 2026-12-19: v180 failed **0/1** in the bounded unattended session on a
fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel. The model
edit failed on a missing import; the real reference fix is applied to the
product. No capability claim follows.

- Base commit: `b95caf6f`; `gate_loop --validate` reported `verdict: ok`
  before the run.
- Selector: `src/atomzero/calibrate.py:predict`.
- Hidden tests: 15 cases in `data/cava_selfmaint_v180/hidden/test_t1.py`
  (10 malformed mapping cases in `predict`, 4 malformed mappings propagated
  through `metrics`/`threshold_report`/`recommend_threshold`, and a valid
  mapping interpolation check).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://idol-integration-keyboards-today.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 263.9 s; model calls 3, edit steps 2, `diff_lines: 35`.
- Trace: baseline `1 passed, 14 failed`. The edit added validation in
  `predict` using `np.isfinite`/list checks, but `calibrate.py` has no
  module-level `numpy as np` import, so the hidden suite raised `NameError`
  at line 133 and reported `7 passed, 8 failed`. The repair round returned an
  identical body and was rejected by the no-op guard.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (mapping must be a dict with finite numeric
  `x_thresholds`/`y_thresholds` of equal length >= 2, sorted x, non-decreasing
  y in 0..1; invalid mappings raise `ValueError`) is applied to
  `src/atomzero/calibrate.py`; the hidden tests are added to
  `tests/test_calibrate.py` (26 passed).
- Real-issue tally after v180: **90/158** (v179 90/157, v180 0/1).

Artifacts: `data/cava_selfmaint_v180/results/`.
