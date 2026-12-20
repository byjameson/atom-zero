# RESULT: Cava Agent self-maintenance gate v210 - 1/1 passed

Status 2026-12-20: v210 **passed 1/1** in the bounded unattended session on a
fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel. On the
first edit the model returned the whole `diverse_hits` function with an early
`if limit <= 0: return []` guard before the selection loop; all hidden tests
passed and no repair was needed. The real reference fix is applied to the
product. No capability claim follows from this single maintenance gate.

- Base commit: `ffabdbe6` (package commit `d189829f`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 3 failed / 4 passed,
  reference hidden 7 passed, targeted `tests/test_doc_memory.py` 64 passed).
- Selector: `--replace src/atomzero/doc_memory.py:diverse_hits` (whole
  25-line top-level function). Contract: `doc_memory.diverse_hits` must
  return `[]` when `limit <= 0` while preserving positive-limit source
  diversity, duplicate-chunk suppression, `per_source` caps, ordering, and
  empty-input behavior.
- Hidden tests: 7 collected tests in
  `data/cava_selfmaint_v210/hidden/test_t1.py` (3 parametrized non-positive
  limit rejection cases `[0, -1, -5]`, plus controls for empty input with
  non-positive limit, positive limit/per_source behavior, duplicate/order
  normalization, and zero per_source).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://thriller-convergence-orchestra-billion.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK` after 31 `URLError` polls.
- Wall time: task 107.4 s; model calls 2, edit steps 1, `diff_lines: 23`,
  `errors: []`.
- Trace: baseline `4 passed, 3 failed`; plan; model returned a complete
  `diverse_hits` function (double-opened fenced python block parsed correctly)
  adding `if limit <= 0: return []` before `selected = []`; edit passed True
  and hidden tests reported `7 passed`; no repair steps.
- Decision: record **1/1**; task consumed.
- Product fix: the reference fix (`if limit <= 0: return []` at the start of
  `diverse_hits`) is applied to `src/atomzero/doc_memory.py`; the 7 hidden
  tests are appended to `tests/test_doc_memory.py` (**71 passed**).
- Real-issue tally after v210: **101/188** (v209 100/187, v210 1/1).

Artifacts: `data/cava_selfmaint_v210/results/`.
