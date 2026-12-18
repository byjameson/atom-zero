# RESULT: Cava Agent self-maintenance gate v154 - 1/1

Status 2026-12-18: v154 passed **1/1** in the bounded unattended session on a
Colab T4 endpoint exposed through a Cloudflare quick tunnel. The real fix
passed. No capability claim follows.

- Base commit: `bf540ca7`; `gate_loop --validate` reported `verdict: ok`
  before the run.
- Selector:
  `src/atomzero/citation_gate.py:_normalize_calibration:find:if list(x_values) != sorted(x_values):`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v154/hidden/test_t1.py` (2 tests: non-monotone y is
  rejected, a monotone calibration still loads).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://burke-tiffany-gold-paint.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 71.7 s; model calls 2, edit steps 1, `diff_lines: 15`.
- Trace: baseline `1 failed, 1 passed`. The edit extended the x-sorted check
  to also reject decreasing y thresholds, and the hidden suite reported
  `2 passed`.
- Decision: record **1/1**.
- Product fix: the reference fix is applied to
  `src/atomzero/citation_gate.py` with a regression test in
  `tests/test_citation_gate.py`.
- Real-issue tally after v154: **78/132** (v153 77/131, v154 1/1).

Artifacts: `data/cava_selfmaint_v154/results/`.
