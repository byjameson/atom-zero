# RESULT: Cava Agent self-maintenance gate v176 - 1/1

Status 2026-12-19: v176 passed **1/1** in the bounded unattended session on a
fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel (`--protocol
http2`, HF token injected in the server cell). The real fix passed. No
capability claim follows.

- Base commit: `3fc80282`; `gate_loop --validate` reported `verdict: ok`
  before the run.
- Selector:
  `src/atomzero/calibrate.py:fit_isotonic:find:if not scores:`.
- Hidden test: 2 tests in `data/cava_selfmaint_v176/hidden/test_t1.py` (NumPy
  arrays work through `fit_isotonic` and `calibrate`; empty lists still raise
  `ValueError`).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://supporting-uses-recipients-smooth.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 96.6 s; model calls 2, edit steps 1, `diff_lines: 13`.
- Trace: baseline `1 failed, 1 passed`. The edit replaced `if not scores:`
  with `if len(scores) == 0:`; the hidden suite reported `2 passed`.
- Decision: record **1/1**.
- Product fix: the reference fix is applied to `src/atomzero/calibrate.py`
  with two regression tests in `tests/test_calibrate.py` (9 passed).
- Real-issue tally after v176: **90/154** (v175 89/153, v176 1/1).

Artifacts: `data/cava_selfmaint_v176/results/`.
