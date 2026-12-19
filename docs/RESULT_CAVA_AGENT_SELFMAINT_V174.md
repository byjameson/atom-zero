# RESULT: Cava Agent self-maintenance gate v174 - 0/1

Status 2026-12-19: v174 failed **0/1** in the bounded unattended session on a
fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel (`--protocol
http2`, HF token injected in the server cell). The model's replacement had
no final top-level return (shape check) and kept `.normalize()`; the task is
consumed. No capability claim follows.

- Base commit: `3163c246`; `gate_loop --validate` reported `verdict: ok`
  before the run.
- Selector: `--replace src/atomzero/contradictions.py:_plain_number`.
- Hidden test: 2 tests in `data/cava_selfmaint_v174/hidden/test_t1.py` (a
  30-digit value differs from 12345 and reports `numeric_mismatch`; two equal
  29-digit values compare without conflict).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://floating-losing-added-humanity.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 98.2 s; model calls 3, edit steps 2, `diff_lines: 0`.
- Trace: baseline `2 failed`. The model returned `if/else` branches that each
  return (no final top-level return) and kept `value.normalize()`; both the
  edit and the identical repair were rejected with `ValueError: shape check
  failed: final return/raise removed`, so no change was applied.
- Decision: record **0/1**; do not reuse this task.
- Human-reviewed product fix: the reference fix (`format(value, "f")` with
  trailing fractional-zero trimming, no context rounding) is applied to
  `src/atomzero/contradictions.py` with two regression tests in
  `tests/test_contradictions.py` (8 passed).
- Real-issue tally after v174: **88/152** (v173 88/151, v174 0/1).

Artifacts: `data/cava_selfmaint_v174/results/`.
