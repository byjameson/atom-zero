# RESULT: Cava Agent self-maintenance gate v175 - 1/1

Status 2026-12-19: v175 passed **1/1** in the bounded unattended session on a
fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel (`--protocol
http2`, HF token injected in the server cell). The real fix passed. No
capability claim follows.

- Base commit: `51860708`; `gate_loop --validate` reported `verdict: ok`
  before the run.
- Selector: `--replace src/atomzero/calibrate.py:predict`.
- Hidden test: 2 tests in `data/cava_selfmaint_v175/hidden/test_t1.py` (NaN,
  +inf and -inf raise ValueError; finite 0.0 and 1.0 still interpolate).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://middle-roots-motivation-pearl.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 73.1 s; model calls 2, edit steps 1, `diff_lines: 15`.
- Trace: baseline `1 failed, 1 passed`. The edit added `_as_score(score)` at
  the top of `predict` before `_interpolate`; the hidden suite reported
  `2 passed`.
- Decision: record **1/1**.
- Product fix: the reference fix (`score` passed through `_as_score` inside
  `predict`) is applied to `src/atomzero/calibrate.py` with two regression
  tests in `tests/test_calibrate.py` (7 passed).
- Real-issue tally after v175: **89/153** (v174 88/152, v175 1/1).

Artifacts: `data/cava_selfmaint_v175/results/`.
